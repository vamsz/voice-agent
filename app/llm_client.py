import os
import requests
import logging
import json
import time

logger = logging.getLogger(__name__)

class LLMClient:
    def __init__(self):
        self.groq_key = os.getenv("GROQ_API_KEY")
        self.openrouter_key = os.getenv("OPENROUTER_API_KEY")
        # Default models - can be overridden by env
        self.groq_model = os.getenv("GROQ_MODEL", "llama3-8b-8192") 
        self.openrouter_model = os.getenv("OPENROUTER_MODEL", "google/gemma-2-9b-it:free") 

    def query(self, messages):
        # returns parsed JSON dict or raises error
        
        # Try Groq -> OpenRouter
        if self.groq_key:
            try:
                return self._query_groq(messages)
            except Exception as e:
                logger.warning(f"Groq failed: {e}. Falling back to OpenRouter.")
        
        if self.openrouter_key:
            try:
                return self._query_openrouter(messages)
            except Exception as e:
                logger.error(f"OpenRouter failed: {e}")
                # If both fail, return None so upper layer can handle
                raise e
        
        raise Exception("No available LLM provider keys.")

    def _query_groq(self, messages):
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.groq_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": self.groq_model,
            "messages": messages,
            "temperature": 0.0,
            "response_format": {"type": "json_object"} 
        }
        
        start = time.time()
        response = requests.post(url, headers=headers, json=data, timeout=10)
        latency = time.time() - start
        logger.info(f"Groq Latency: {latency:.2f}s")
        
        response.raise_for_status()
        resp_json = response.json()
        content = resp_json['choices'][0]['message']['content']
        usage = resp_json.get('usage', {})
        
        return {
            "content": json.loads(content),
            "metadata": {
                "provider": "groq",
                "model": self.groq_model,
                "latency": latency,
                "usage": usage
            }
        }

    def _query_openrouter(self, messages):
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openrouter_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8000", 
        }
        data = {
            "model": self.openrouter_model,
            "messages": messages,
            "temperature": 0.0,
            # Force JSON in prompt for OpenRouter models that don't support response_format
        }
        
        start = time.time()
        response = requests.post(url, headers=headers, json=data, timeout=20)
        latency = time.time() - start
        logger.info(f"OpenRouter Latency: {latency:.2f}s")
        
        response.raise_for_status()
        resp_json = response.json()
        content = resp_json['choices'][0]['message']['content']
        usage = resp_json.get('usage', {})
        
        # Strip markdown code blocks if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
             content = content.split("```")[1]
             
        return {
            "content": json.loads(content),
            "metadata": {
                "provider": "openrouter",
                "model": self.openrouter_model,
                "latency": latency,
                "usage": usage
            }
        }
