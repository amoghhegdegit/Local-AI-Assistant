import customtkinter as ctk
import threading
import time
import ctypes
from ctypes import windll, wintypes
from modules.ai_engine import AIEngine
from modules.screen_scanner import ScreenScanner
from modules.audio_transcriber import AudioTranscriber

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# Windows API Constants for Stealth Mode
WDA_NONE = 0x00000000
WDA_MONITOR = 0x00000001
WDA_EXCLUDEFROMCAPTURE = 0x00000011

class MeetingCopilotApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Meeting Copilot AI")
        self.geometry("900x700")
        self.attributes("-topmost", True)
        
        # Initialize Modules
        self.ai = AIEngine(model="llama3")
        self.scanner = ScreenScanner()
        self.transcriber = AudioTranscriber(model_size="base")

        self.is_monitoring = False

        self._init_ui()

    def _init_ui(self):
        # Grid Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1) # Adjusted for new status label

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Copilot AI", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # Audio Source Selection
        self.audio_source_label = ctk.CTkLabel(self.sidebar_frame, text="Audio Device:", anchor="w")
        self.audio_source_label.grid(row=1, column=0, padx=20, pady=(10, 0))
        
        # Get Devices
        self.audio_devices = self.transcriber.get_devices()
        self.audio_device_names = [d["name"] for d in self.audio_devices]
        if not self.audio_device_names:
            self.audio_device_names = ["No Input Devices Found"]
            
        self.audio_source_var = ctk.StringVar(value=self.audio_device_names[0])
        self.audio_source_menu = ctk.CTkOptionMenu(self.sidebar_frame, values=self.audio_device_names, variable=self.audio_source_var)
        self.audio_source_menu.grid(row=2, column=0, padx=20, pady=(0, 10))

        # Start/Stop Button
        self.start_button = ctk.CTkButton(self.sidebar_frame, text="Start Monitoring", command=self.toggle_monitoring)
        self.start_button.grid(row=3, column=0, padx=20, pady=10)

        # Generate Answer Button
        self.generate_btn = ctk.CTkButton(self.sidebar_frame, text="Ask AI (Manual)", fg_color="green", command=self.generate_manual_response)
        self.generate_btn.grid(row=4, column=0, padx=20, pady=10)
        
        # Stealth Mode Switch
        self.stealth_var = ctk.BooleanVar(value=False)
        self.stealth_switch = ctk.CTkSwitch(self.sidebar_frame, text="Stealth Mode", command=self.toggle_stealth, variable=self.stealth_var)
        self.stealth_switch.grid(row=5, column=0, padx=20, pady=10)

        # Ollama Model
        self.model_label = ctk.CTkLabel(self.sidebar_frame, text="Ollama Model:", anchor="w")
        self.model_label.grid(row=6, column=0, padx=20, pady=(10, 0))
        self.model_entry = ctk.CTkEntry(self.sidebar_frame)
        self.model_entry.insert(0, "llama3")
        self.model_entry.grid(row=7, column=0, padx=20, pady=(0, 20), sticky="n")

        # Status Label
        self.status_label = ctk.CTkLabel(self.sidebar_frame, text="Ready", text_color="gray")
        self.status_label.grid(row=8, column=0, padx=20, pady=10, sticky="s")

        # --- Main Content ---
        self.main_frame = ctk.CTkTabview(self, corner_radius=0, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        
        # Tabs
        self.tab_monitor = self.main_frame.add("Live Monitor")
        self.tab_preview = self.main_frame.add("Screen Preview")
        
        # Tab 1: Live Monitor (Original Layout)
        self.tab_monitor.grid_columnconfigure(0, weight=1)
        self.tab_monitor.grid_rowconfigure(1, weight=1) # Transcript
        self.tab_monitor.grid_rowconfigure(3, weight=1) # Screen Text
        self.tab_monitor.grid_rowconfigure(5, weight=2) # AI

        # 1. Transcript Section
        self.transcript_label = ctk.CTkLabel(self.tab_monitor, text="Live Transcript (Audio)", anchor="w", font=ctk.CTkFont(weight="bold"))
        self.transcript_label.grid(row=0, column=0, sticky="w")
        self.transcript_box = ctk.CTkTextbox(self.tab_monitor, height=100)
        self.transcript_box.grid(row=1, column=0, sticky="nsew", pady=(0, 10))

        # 2. Screen Context Section
        self.screen_label = ctk.CTkLabel(self.tab_monitor, text="Screen Context (OCR)", anchor="w", font=ctk.CTkFont(weight="bold"))
        self.screen_label.grid(row=2, column=0, sticky="w")
        self.screen_box = ctk.CTkTextbox(self.tab_monitor, height=80)
        self.screen_box.grid(row=3, column=0, sticky="nsew", pady=(0, 10))

        # 3. AI Assistant Section
        self.ai_label = ctk.CTkLabel(self.tab_monitor, text="AI Assistant / Notes", anchor="w", font=ctk.CTkFont(weight="bold"))
        self.ai_label.grid(row=4, column=0, sticky="w")
        self.ai_box = ctk.CTkTextbox(self.tab_monitor, height=200, fg_color="#2b2b2b")
        self.ai_box.grid(row=5, column=0, sticky="nsew")
        
        # Tab 2: Screen Preview
        self.tab_preview.grid_columnconfigure(0, weight=1)
        self.tab_preview.grid_rowconfigure(0, weight=1)
        
        self.preview_label = ctk.CTkLabel(self.tab_preview, text="Screen Preview (Updates every 3s)")
        self.preview_label.grid(row=0, column=0)
        self.preview_image_label = ctk.CTkLabel(self.tab_preview, text="")
        self.preview_image_label.grid(row=1, column=0, sticky="nsew")

    def toggle_monitoring(self):
        if not self.is_monitoring:
            # Start
            self.is_monitoring = True
            self.start_button.configure(text="Stop Monitoring", fg_color="red")
            self.status_label.configure(text="Monitoring...", text_color="green")
            
            # Update AI model
            self.ai.model = self.model_entry.get()
            
            # Check Ollama Connection
            if not self.ai.check_connection():
                self.ai_box.insert("end", "\n[Error] Could not connect to Ollama. Make sure 'ollama serve' is running.\n")
            
            # Start Transcriber
            selected_name = self.audio_source_var.get()
            device_id = None
            is_loopback = False
            
            for d in self.audio_devices:
                if d["name"] == selected_name:
                    device_id = d["id"]
                    is_loopback = d["loopback"]
                    break
            
            if device_id is not None:
                self.transcriber.start(device_id=device_id, is_loopback=is_loopback)
            else:
                self.transcript_box.insert("end", "[Error] Invalid Audio Device Selected\n")
            
            # Start Screen Scan
            self.scanner.start_continuous_scan(interval=3.0, callback=self.update_screen_text)
            
            # Start UI Update Loop
            self.after(1000, self.update_loops)
        else:
            # Stop
            self.is_monitoring = False
            self.start_button.configure(text="Start Monitoring", fg_color=["#3B8ED0", "#1F6AA5"])
            self.status_label.configure(text="Stopped", text_color="gray")
            
            self.transcriber.stop()
            self.scanner.stop_scan()

    def update_screen_text(self, text):
        pass # Handled in update_loops via get_latest_text

    def update_loops(self):
        if not self.is_monitoring:
            return

        # Update Transcript
        new_text = self.transcriber.get_latest_text()
        if new_text:
            self.transcript_box.insert("end", new_text + "\n")
            self.transcript_box.see("end")

        # Update Screen Text (Poll)
        screen_text = self.scanner.get_latest_text()
        if screen_text:
            current_display = self.screen_box.get("1.0", "end").strip()
            if screen_text[:50] != current_display[:50]: 
                self.screen_box.delete("1.0", "end")
                self.screen_box.insert("1.0", screen_text)
        
        # Update Screen Preview (Occasionally)
        # We don't want to capture too often for UI to avoid lag, but maybe every few seconds
        # We can use the scanner's one-off capture
        try:
            # Check if we are on the preview tab to save resources
            if self.main_frame.get() == "Screen Preview":
                img = self.scanner.capture_screenshot()
                if img:
                    # Resize for display
                    img.thumbnail((400, 300))
                    ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
                    self.preview_image_label.configure(image=ctk_img)
                    self.preview_image_label.image = ctk_img # Keep ref
                    self.preview_label.configure(text=f"Screen Preview (Last update: {time.strftime('%H:%M:%S')})")
        except Exception as e:
            print(f"Preview Error: {e}")

        self.after(1000, self.update_loops)

    def generate_manual_response(self):
        prompt = "Based on the transcript and screen context, what is the best answer or summary?"
        transcript = self.transcriber.get_full_transcript()
        screen_text = self.scanner.get_latest_text()
        
        context = f"--- Transcript ---\n{transcript}\n\n--- Screen Text ---\n{screen_text}"
        
        self.ai_box.insert("end", "\n\nAI: Generating response...\n")
        self.ai_box.see("end")
        
        # Thread this so UI doesn't freeze
        def run_ai():
            response = self.ai.generate_response(prompt, context_text=context)
            self.ai_box.insert("end", f"\nAI Response:\n{response}\n" + "-"*30 + "\n")
            self.ai_box.see("end")
            
        threading.Thread(target=run_ai, daemon=True).start()

    def toggle_stealth(self):
        try:
            hwnd = self.winfo_id()
            # SetWindowDisplayAffinity signature: BOOL SetWindowDisplayAffinity(HWND hWnd, DWORD dwAffinity);
            SetWindowDisplayAffinity = windll.user32.SetWindowDisplayAffinity
            SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
            SetWindowDisplayAffinity.restype = wintypes.BOOL

            if self.stealth_var.get():
                # Enable Stealth (Hide from capture)
                # Try WDA_EXCLUDEFROMCAPTURE first (0x11), if fails or old windows, maybe fallback?
                # But 0x11 is the standard for "visible to user, invisible to capture"
                success = SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
                if not success:
                    print("Failed to set stealth mode (WDA_EXCLUDEFROMCAPTURE). Trying WDA_MONITOR.")
                    # Fallback to WDA_MONITOR (0x01) - black box in capture
                    success = SetWindowDisplayAffinity(hwnd, WDA_MONITOR)
                
                if success:
                    print("Stealth Mode Enabled")
                else:
                    print("Failed to enable Stealth Mode")
            else:
                # Disable Stealth (Show in capture)
                success = SetWindowDisplayAffinity(hwnd, WDA_NONE)
                if success:
                    print("Stealth Mode Disabled")
                else:
                    print("Failed to disable Stealth Mode")
        except Exception as e:
            print(f"Stealth Mode Error: {e}")

if __name__ == "__main__":
    app = MeetingCopilotApp()
    app.mainloop()
