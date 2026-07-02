"""
Emergency Agent
Responsible for catching critical, life-threatening symptoms and escalating
immediately outside the standard triage workflow.
"""
from typing import Dict, Any

def evaluate_emergency(symptoms: str) -> Dict[str, Any]:
    """
    Evaluates symptoms for life-threatening keywords.
    
    Args:
        symptoms (str): The patient's reported symptoms.
        
    Returns:
        dict: A dictionary containing emergency evaluation results.
              - is_emergency (bool): True if a critical condition is detected.
              - action (str): The recommended action (e.g., 'CALL_911_IMMEDIATELY').
              - message (str): The final output message to show the user.
    """
    symptoms_lower = symptoms.lower()
    
    emergency_keywords = [
        "chest pain",
        "heart attack",
        "stroke",
        "severe bleeding",
        "unconscious",
        "suicide",
        "overdose"
    ]
    
    for kw in emergency_keywords:
        if kw in symptoms_lower:
            return {
                "is_emergency": True,
                "action": "CALL_911_IMMEDIATELY",
                "message": "🚨 Emergency\nImmediate hospital visit recommended."
            }
            
    return {
        "is_emergency": False,
        "action": None,
        "message": ""
    }
