import mss
import pytesseract
from PIL import Image
import os
import threading
import time

# Set default tesseract path if not in PATH
# Users might need to adjust this
possible_paths = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
]
for path in possible_paths:
    if os.path.exists(path):
        pytesseract.pytesseract.tesseract_cmd = path
        break

class ScreenScanner:
    def __init__(self):
        self.sct = mss.mss()
        self.running = False
        self.latest_text = ""
        self.lock = threading.Lock()

    def capture_region(self, monitor_idx=1, bbox=None):
        """
        Captures a screenshot.
        bbox: {'top': int, 'left': int, 'width': int, 'height': int}
        """
        try:
            if bbox:
                # mss requires bbox to be a dict with top, left, width, height
                screenshot = self.sct.grab(bbox)
            else:
                screenshot = self.sct.grab(self.sct.monitors[monitor_idx])
            
            img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
            return img
        except Exception as e:
            print(f"Screen capture error: {e}")
            return None

    def capture_screenshot(self, bbox=None):
        """
        One-off capture for preview, using a local mss instance
        """
        try:
            with mss.mss() as sct:
                if bbox:
                    screenshot = sct.grab(bbox)
                else:
                    screenshot = sct.grab(sct.monitors[1])
                img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
                return img
        except Exception as e:
            print(f"Preview capture error: {e}")
            return None

    def extract_text(self, image):
        if image is None:
            return ""
        try:
            text = pytesseract.image_to_string(image)
            return text.strip()
        except Exception as e:
            print(f"OCR Error: {e}")
            return ""

    def start_continuous_scan(self, interval=2.0, callback=None, bbox=None):
        self.running = True
        
        def scan_loop():
            # Create a new mss instance for this thread
            with mss.mss() as sct:
                while self.running:
                    try:
                        if bbox:
                            # mss requires bbox to be a dict with top, left, width, height
                            screenshot = sct.grab(bbox)
                        else:
                            # Monitor 1
                            screenshot = sct.grab(sct.monitors[1])
                        
                        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
                        
                        # Extract Text
                        text = self.extract_text(img)
                        if text:
                            with self.lock:
                                self.latest_text = text
                            if callback:
                                callback(text)
                                
                    except Exception as e:
                        print(f"Screen capture error: {e}")
                        
                    time.sleep(interval)

        threading.Thread(target=scan_loop, daemon=True).start()

    def stop_scan(self):
        self.running = False

    def get_latest_text(self):
        with self.lock:
            return self.latest_text
