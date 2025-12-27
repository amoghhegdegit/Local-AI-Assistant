import ollama
import threading

class AIEngine:
    def __init__(self, model="llama3"):
        self.model = model
        self.history = []
        self.system_prompt = (
            "You are a helpful meeting assistant. "
            "You will receive context from screen OCR and audio transcripts. "
            "Your goal is to help the user answer questions or summarize content in real-time. "
            "Keep answers concise and direct."
        )

    def check_connection(self):
        try:
            ollama.list()
            return True
        except Exception as e:
            print(f"Ollama connection failed: {e}")
            return False

    def generate_response(self, prompt, context_text=""):
        """
        Generates a response based on the prompt and optional context (OCR/Audio).
        """
        full_prompt = f"Context:\n{context_text}\n\nUser Question/Prompt: {prompt}"
        
        try:
            response = ollama.chat(model=self.model, messages=[
                {'role': 'system', 'content': self.system_prompt},
                {'role': 'user', 'content': full_prompt},
            ])
            return response['message']['content']
        except Exception as e:
            return f"Error generating response: {str(e)}"

    def stream_response(self, prompt, context_text="", callback=None):
        """
        Streams the response to a callback function.
        """
        full_prompt = f"Context:\n{context_text}\n\nUser Question/Prompt: {prompt}"
        
        def run():
            try:
                stream = ollama.chat(
                    model=self.model,
                    messages=[
                        {'role': 'system', 'content': self.system_prompt},
                        {'role': 'user', 'content': full_prompt},
                    ],
                    stream=True
                )
                for chunk in stream:
                    if callback:
                        callback(chunk['message']['content'])
            except Exception as e:
                if callback:
                    callback(f"Error: {str(e)}")

        threading.Thread(target=run, daemon=True).start()
