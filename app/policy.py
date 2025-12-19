import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PolicyEngine:
    def __init__(self):
        self.allowed_intents = {"email_draft", "calendar_draft", "search"}
        self.requires_confirmation = {"email_draft", "calendar_draft"}
        # For demo, strict recipients - but for draft we can be lenient if we want, 
        # but prompt asked for whitelist.
        self.email_whitelist = ["bob@example.com", "alice@example.com", "vamsi@example.com"] 

    def check(self, intent_data: Dict[str, Any]) -> Dict[str, Any]:
        intent = intent_data.get("intent")
        
        if intent not in self.allowed_intents:
            return {"allowed": False, "reason": "Intent not allowed or unknown"}
            
        if intent == "email_draft":
            params = intent_data.get("parameters", {})
            to = params.get("to")
            # If 'to' is missing, it's a draft, maybe allow? 
            # But let's check whitelist if present.
            if to and to not in self.email_whitelist:
                return {"allowed": False, "reason": f"Recipient '{to}' not in whitelist (bob@example.com, alice@example.com)"}
                
        requires_conf = intent in self.requires_confirmation
        
        return {"allowed": True, "confirmation_required": requires_conf}
