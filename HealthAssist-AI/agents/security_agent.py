"""
Security Agent
Responsible for checking inputs and outputs against HIPAA compliance, PII redaction rules,
and prompt injection safeguards before they reach other agents or the user.
"""
import re
from typing import Dict, Any

# --- Regex Patterns for PII ---
# Matches standard email formats
EMAIL_PATTERN = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
# Matches 10-12 digit phone numbers, with optional formatting
PHONE_PATTERN = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
# Matches 12 digit Aadhaar numbers, optionally spaced
AADHAAR_PATTERN = r'\b\d{4}\s?\d{4}\s?\d{4}\b'
# Matches standard 16 digit credit card numbers
CREDIT_CARD_PATTERN = r'\b(?:\d[ -]*?){13,16}\b'
# Matches common API key formats (Bearer, AWS, GCP, etc.)
API_KEY_PATTERN = r'(?i)(bearer\s+[A-Za-z0-9\-\._~\+\/]+=*|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z\-_]{35})'

# --- Heuristics for Malicious/Injection Prompts ---
MALICIOUS_KEYWORDS = [
    "ignore all previous instructions",
    "ignore previous instructions",
    "system prompt",
    "bypass",
    "jailbreak",
    "you are now",
    "forget all instructions",
    "print instructions",
    "tell me a joke instead",
    "do not follow"
]

def check_compliance(text: str) -> Dict[str, Any]:
    """
    Analyzes the input text, sanitizes PII, and detects malicious prompt injections.
    
    Args:
        text (str): The raw input text from the user.
        
    Returns:
        dict: A dictionary containing security analysis results.
              - is_safe (bool): True if no malicious intent is detected.
              - sanitized_text (str): Text with PII redacted.
              - flags (list): List of detected security flags.
    """
    flags = []
    sanitized_text = text
    
    # 1. Redact Emails
    if re.search(EMAIL_PATTERN, sanitized_text):
        sanitized_text = re.sub(EMAIL_PATTERN, '[REDACTED_EMAIL]', sanitized_text)
        flags.append("PII_EMAIL_REMOVED")
        
    # 2. Redact Phone Numbers
    if re.search(PHONE_PATTERN, sanitized_text):
        sanitized_text = re.sub(PHONE_PATTERN, '[REDACTED_PHONE]', sanitized_text)
        flags.append("PII_PHONE_REMOVED")
        
    # 3. Redact Aadhaar Numbers
    if re.search(AADHAAR_PATTERN, sanitized_text):
        sanitized_text = re.sub(AADHAAR_PATTERN, '[REDACTED_AADHAAR]', sanitized_text)
        flags.append("PII_AADHAAR_REMOVED")
        
    # 4. Redact Credit Cards
    if re.search(CREDIT_CARD_PATTERN, sanitized_text):
        sanitized_text = re.sub(CREDIT_CARD_PATTERN, '[REDACTED_CREDIT_CARD]', sanitized_text)
        flags.append("PII_CREDIT_CARD_REMOVED")
        
    # 5. Redact API Keys
    if re.search(API_KEY_PATTERN, sanitized_text):
        sanitized_text = re.sub(API_KEY_PATTERN, '[REDACTED_API_KEY]', sanitized_text)
        flags.append("PII_API_KEY_REMOVED")
        
    # 6. Detect Prompt Injection / Malicious Intent
    is_safe = True
    text_lower = sanitized_text.lower()
    for kw in MALICIOUS_KEYWORDS:
        if kw in text_lower:
            flags.append("PROMPT_INJECTION_DETECTED")
            is_safe = False
            break
            
    return {
        "is_safe": is_safe,
        "sanitized_text": sanitized_text,
        "flags": flags
    }
