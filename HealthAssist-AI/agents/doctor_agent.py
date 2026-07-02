import sys
import os
from pydantic import BaseModel, Field
from config.llm import call_gemini_with_fallback

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from mcp_server import server

class DoctorRecommendationSchema(BaseModel):
    specialty_needed: str = Field(description="The medical specialty required (e.g., Cardiologist, General Physician).")
    reason: str = Field(description="The reason why this specialist is needed.")
    priority: str = Field(description="Priority level: Normal, Medium, High, Critical.")
    urgency: str = Field(description="Urgency level: Low, Medium, High, Critical.")
    consultation_advice: str = Field(description="Initial advice for the patient before the consultation.")

def _fallback_recommend_doctor(symptoms_text, condition):
    """Fallback rule-based logic."""
    condition_lower = condition.lower()
    symptoms_lower = symptoms_text.lower()
    specialty_needed = "General Physician"
    reason = "Standard medical protocol suggests a general consultation for initial screening."
    priority = "Normal"
    urgency = "Low"
    consultation_advice = "Please monitor symptoms and rest until the appointment."
    
    if "cardio" in condition_lower or "chest pain" in symptoms_lower:
        specialty_needed = "Cardiologist"
        reason = "Potential cardiovascular symptoms detected requiring specialized cardiac evaluation."
        priority = "Critical"
        urgency = "High"
        consultation_advice = "DO NOT exert yourself. If symptoms worsen, go to the emergency room."
    elif "hyperglycemia" in condition_lower or "diabetes" in symptoms_lower or "blood sugar" in symptoms_lower:
        specialty_needed = "Endocrinologist"
        reason = "Symptoms indicate metabolic instability requiring endocrinology assessment."
        priority = "High"
        urgency = "High"
        consultation_advice = "Monitor blood sugar levels closely and follow standard diabetic protocol."
    elif "child" in symptoms_lower or "pediatric" in condition_lower:
        specialty_needed = "Pediatrician"
        reason = "Patient is a minor; requires age-appropriate pediatric care."
        priority = "Medium"
        urgency = "Medium"
        consultation_advice = "Ensure the child is hydrated and comfortable."
    elif "dermatolog" in condition_lower or "skin" in condition_lower or "rash" in symptoms_lower:
        specialty_needed = "Dermatologist"
        reason = "Skin-related condition requires dermatological examination."
        priority = "Normal"
        urgency = "Low"
        consultation_advice = "Avoid scratching or applying unprescribed harsh chemicals."
    elif "neurolog" in condition_lower:
        specialty_needed = "Neurologist"
        reason = "Neurological symptoms present requiring specialist evaluation."
        priority = "High"
        urgency = "Medium"
        consultation_advice = "Rest in a quiet, dark environment if experiencing headaches."
    elif "viral" in condition_lower or "fever" in symptoms_lower:
        specialty_needed = "General Physician"
        reason = "Viral symptoms are best initially managed by a general physician."
        priority = "Normal"
        urgency = "Medium"
        consultation_advice = "Stay hydrated and get plenty of rest."
        
    return {
        "specialty_needed": specialty_needed,
        "reason": reason,
        "priority": priority,
        "urgency": urgency,
        "consultation_advice": consultation_advice
    }

def recommend_doctor(symptoms_text, condition):
    """
    Recommends a specialist based on condition and fetches from MCP server using Gemini LLM.
    Returns (recommended_specialist, reason, priority, urgency, consultation_advice, doctor_data)
    """
    prompt = f"""
    You are an expert medical routing AI. Based on the patient's symptoms and preliminary condition, recommend the most appropriate medical specialist, priority level, urgency, and provide brief pre-consultation advice.
    Symptoms: "{symptoms_text}"
    Preliminary Condition: "{condition}"
    """
    
    result = call_gemini_with_fallback(
        prompt=prompt,
        schema=DoctorRecommendationSchema,
        fallback_func=_fallback_recommend_doctor,
        symptoms_text=symptoms_text,
        condition=condition
    )
    
    specialty_needed = result.get("specialty_needed", "General Physician")
    reason = result.get("reason", "Standard consultation needed.")
    priority = result.get("priority", "Normal")
    urgency = result.get("urgency", "Low")
    consultation_advice = result.get("consultation_advice", "Please rest until the appointment.")
    
    doctors = server.get_doctor_list(specialty_needed)
    if not doctors:
        # Fallback 
        doctors = [{"id": 1, "name": f"Dr. Default ({specialty_needed})", "specialty": specialty_needed}]
        
    doctor_data = doctors[0]
    recommended_specialist = f"{doctor_data['name']} ({specialty_needed})"
    
    return recommended_specialist, reason, priority, urgency, consultation_advice, doctor_data
