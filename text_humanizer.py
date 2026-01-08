import logging
import time
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import torch

logger = logging.getLogger(__name__)

class AIHumanizer:
    def __init__(self, model_name="google/flan-t5-base"):
        self.model_name = model_name
        self.tokenizer = None
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
    def load_model(self):
        """Lazy loads the T5 model."""
        if self.model is not None:
            return True
            
        try:
            logger.info(f"🧠 Loading Humanizer Model ({self.model_name}) on {self.device}...")
            start_time = time.time()
            
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name).to(self.device)
            
            logger.info(f"✅ Humanizer Model loaded in {time.time() - start_time:.2f}s")
            return sorted
        except Exception as e:
            logger.error(f"❌ Failed to load Humanizer Model: {e}")
            return False

    def humanize_text(self, text, style="more natural and engaging"):
        """Rewrites text to sound more human-like."""
        if not self.model:
            self.load_model()
            
        if not text:
            return ""
            
        try:
            # Construct a prompt for T5
            prompt = f"Rewrite the following text to make it {style}: {text}"
            
            input_ids = self.tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True).input_ids.to(self.device)
            
            outputs = self.model.generate(
                input_ids,
                max_length=512,
                num_beams=5,
                early_stopping=True,
                temperature=0.7
            )
            
            result = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return result
        except Exception as e:
            logger.error(f"❌ Humanization failed: {e}")
            return text  # Fallback to original

# Singleton instance
humanizer = AIHumanizer()
