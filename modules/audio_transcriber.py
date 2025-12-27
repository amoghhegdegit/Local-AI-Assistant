import sounddevice as sd
import numpy as np
import threading
import queue
import time
from faster_whisper import WhisperModel

class AudioTranscriber:
    def __init__(self, model_size="base", device="cpu"):
        self.model_size = model_size
        self.device = device
        self.running = False
        self.audio_queue = queue.Queue()
        self.transcript_queue = queue.Queue()
        self.latest_transcript = ""
        self.full_transcript = []
        self.model = None
        self.model_loading = False
        
        # Load model in background
        threading.Thread(target=self._load_model, daemon=True).start()

    def _load_model(self):
        self.model_loading = True
        print(f"Loading Whisper model ({self.model_size})...")
        try:
            self.model = WhisperModel(self.model_size, device=self.device, compute_type="int8")
            print("Whisper model loaded.")
        except Exception as e:
            print(f"Error loading Whisper: {e}")
            self.model = None
        self.model_loading = False

    def get_devices(self):
        """Returns a list of input devices (and loopback devices)"""
        devices = []
        try:
            host_apis = sd.query_hostapis()
            # Find WASAPI index
            wasapi_index = None
            for i, api in enumerate(host_apis):
                if 'WASAPI' in api['name']:
                    wasapi_index = i
                    break
            
            for i, dev in enumerate(sd.query_devices()):
                # Add if it's an input device (>0 input channels)
                if dev['max_input_channels'] > 0:
                    devices.append({"id": i, "name": f"Mic: {dev['name']}", "loopback": False})
                
                # Add if it's an output device on WASAPI (for loopback)
                if wasapi_index is not None and dev['hostapi'] == wasapi_index and dev['max_output_channels'] > 0:
                     devices.append({"id": i, "name": f"System (Loopback): {dev['name']}", "loopback": True})
                     
        except Exception as e:
            print(f"Error listing devices: {e}")
            
        return devices

    def record_loop(self, device_index, is_loopback):
        print(f"Starting recording on device {device_index} (Loopback: {is_loopback})...")
        
        def callback(indata, frames, time, status):
            if status:
                print(f"Stream status: {status}")
            self.audio_queue.put(indata.copy().squeeze())

        try:
            with sd.InputStream(device=device_index,
                              channels=1, 
                              callback=callback, 
                              loopback=is_loopback):
                while self.running:
                    time.sleep(0.1)
                    
        except Exception as e:
            print(f"Recording error: {e}")
            self.transcript_queue.put(f"[Error: {str(e)}]")

    def transcribe_loop(self):
        print("Starting transcription loop...")
        while self.running:
            try:
                if self.model_loading:
                    time.sleep(1)
                    continue
                    
                if not self.model:
                    time.sleep(1)
                    continue

                # Get audio chunk
                try:
                    # Get all available audio from queue to process in chunks
                    # Whisper needs ~30s max, but we process shorter chunks for realtime
                    # Wait for at least some audio
                    audio_data = self.audio_queue.get(timeout=1)
                except queue.Empty:
                    continue

                # Accumulate a bit more if available
                while not self.audio_queue.empty():
                    chunk = self.audio_queue.get()
                    audio_data = np.concatenate((audio_data, chunk))

                # Normalize float32
                if audio_data.dtype != np.float32:
                    audio_data = audio_data.astype(np.float32)

                segments, _ = self.model.transcribe(audio_data, beam_size=5, language="en")
                
                text_segments = []
                for segment in segments:
                    text_segments.append(segment.text)
                
                text = " ".join(text_segments).strip()
                
                if text:
                    print(f"Transcribed: {text}")
                    self.latest_transcript = text
                    self.full_transcript.append(text)
                    self.transcript_queue.put(text)
                        
            except Exception as e:
                print(f"Transcription error: {e}")
                time.sleep(1)

    def start(self, device_id=None, is_loopback=False):
        if self.running:
            return
            
        self.running = True
        
        # Start recording thread
        # If no device specified, try default
        if device_id is None:
             device_id = sd.default.device[0]
             
        self.record_thread = threading.Thread(
            target=self.record_loop, 
            args=(device_id, is_loopback), 
            daemon=True
        )
        self.record_thread.start()
        
        # Start transcription thread
        self.transcribe_thread = threading.Thread(
            target=self.transcribe_loop, 
            daemon=True
        )
        self.transcribe_thread.start()

    def stop(self):
        self.running = False

    def get_latest_text(self):
        try:
            return self.transcript_queue.get_nowait()
        except queue.Empty:
            return None

    def get_full_transcript(self):
        return "\n".join(self.full_transcript)
