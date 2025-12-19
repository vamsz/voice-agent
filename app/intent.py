from app.llm_client import LLMClient
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are a smart voice assistant. You extract intents and parameters from user speech.
You should output a valid JSON object matching the following schema.
Do not output anything else.

Available Tools:
1. email_draft(to: str, subject: str, body: str)
2. calendar_draft(title: str, datetime: str, duration: str, attendees: list[str])
3. search(query: str)

Schema:
{
  "intent": "email_draft" | "calendar_draft" | "search" | "unknown",
  "parameters": { ... },
  "confidence": float (0.0-1.0)
}

If parameters are missing, leave them as null or empty string.
For 'datetime', try to normalize to ISO format if possible, otherwise keep original text.
Today is: {{current_time}}
"""

class IntentExtractor:
    def __init__(self):
        self.llm = LLMClient()

    def extract(self, text: str):
        prompt = SYSTEM_PROMPT.replace("{{current_time}}", datetime.now().isoformat())
        messages = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": text}
        ]
        
        try:
            result = self.llm.query(messages)
            # result is {content: {...}, metadata: {...}}
            return result
        except Exception as e:
            logger.error(f"Intent extraction failed: {e}")
            return {"content": {"intent": "unknown", "error": str(e)}, "metadata": {}}
