from pydantic import BaseModel, Field
from typing import List
from config.llm import call_gemini_with_fallback

class SymptomAnalysisSchema(BaseModel):
    primary_possible_condition: str = Field(description="Primary probable medical condition.")
    confidence_score: int = Field(description="AI confidence score from 1 to 100.")
    severity_level: str = Field(description="Severity level: Low, Moderate, High, Critical.")
    reasoning: str = Field(description="Why this diagnosis was suggested.")
    supporting_findings: str = Field(description="Supporting symptoms or findings.")
    differential_diagnoses: List[str] = Field(description="Top 3 alternative diagnoses.")
    recommended_specialty: str = Field(description="Recommended Medical Specialty.")
    immediate_next_steps: str = Field(description="Immediate Next Steps.")
    home_care_advice: str = Field(description="Home Care Advice.")
    emergency_warning_signs: str = Field(description="Emergency Warning Signs.")
    recommended_laboratory_tests: str = Field(description="Recommended Laboratory Tests.")
    recommended_imaging_tests: str = Field(description="Recommended Imaging Tests (if applicable).")
    prescription_disclaimer: str = Field(description="Disclaimer stating that only a licensed physician can prescribe medication.")
    doctor_review_required: bool = Field(description="Whether this case requires human doctor review.")

def _fallback_analyze_symptoms(symptoms_text: str):
    """Fallback rule-based logic."""
    symptoms_lower = symptoms_text.lower()
    
    rules = [
        ({"chest pain", "shortness of breath", "dizziness"}, "Cardiovascular Issue", "Critical", "URGENT: Seek emergency medical attention.", 98, True),
        ({"blood sugar", "200", "dizzy", "diabetes"}, "Hyperglycemia", "High", "Consult an Endocrinologist for medication adjustment.", 92, True),
        ({"child", "4-year-old", "rash", "stomach"}, "Pediatric Dermatological Issue", "Moderate", "Consult a Pediatrician to examine the rash.", 88, False),
        ({"fever", "body aches", "cough", "chills", "fatigue", "body ache", "headache", "body pain"}, "Viral Infection", "Moderate", "Rest, stay hydrated, and consult a General Physician.", 94, False),
        ({"rash", "itch", "redness", "skin"}, "Dermatological Condition", "Low", "Apply topical cream and consult a Dermatologist if it persists.", 85, False),
        ({"headache", "migraine", "vision", "numbness"}, "Neurological Issue", "Moderate", "Rest in a dark room. If persistent, consult a Neurologist.", 89, False),
        ({"stomach pain", "nausea", "vomiting", "diarrhea"}, "Gastrointestinal Infection", "Moderate", "Stay hydrated. Consult a General Physician.", 90, False)
    ]
    
    for keywords, condition, severity, action, conf, doc_review in rules:
        if sum([1 for keyword in keywords if keyword in symptoms_lower]) >= 1: 
            return {
                "primary_possible_condition": condition,
                "confidence_score": conf,
                "severity_level": severity,
                "reasoning": f"Rule matched for keywords: {keywords}",
                "supporting_findings": symptoms_text,
                "differential_diagnoses": ["Unknown Alternative 1", "Unknown Alternative 2"],
                "recommended_specialty": "General Physician",
                "immediate_next_steps": action,
                "home_care_advice": "Rest and monitor symptoms.",
                "emergency_warning_signs": "If symptoms worsen, seek immediate care.",
                "recommended_laboratory_tests": "None",
                "recommended_imaging_tests": "None",
                "prescription_disclaimer": "DISCLAIMER: Only a licensed physician can prescribe medication.",
                "doctor_review_required": doc_review
            }
                
    return {
        "primary_possible_condition": "Unknown Condition",
        "confidence_score": 50,
        "severity_level": "Low",
        "reasoning": "No matching rules.",
        "supporting_findings": symptoms_text,
        "differential_diagnoses": [],
        "recommended_specialty": "General Physician",
        "immediate_next_steps": "Please consult a General Physician for a thorough checkup.",
        "home_care_advice": "Rest and observe.",
        "emergency_warning_signs": "Seek emergency care if you have chest pain or severe shortness of breath.",
        "recommended_laboratory_tests": "N/A",
        "recommended_imaging_tests": "N/A",
        "prescription_disclaimer": "DISCLAIMER: Only a licensed physician can prescribe medication.",
        "doctor_review_required": False
    }

def analyze_symptoms(symptoms_text: str):
    """
    Analyzes symptoms using Gemini with a fallback to dictionary matching.
    Returns a dictionary matching SymptomAnalysisSchema.
    """
    prompt = f"""
    You are an expert clinical decision support AI. Analyze the following patient symptoms and provide a comprehensive structured clinical report.
    Patient Symptoms: "{symptoms_text}"
    """
    
    result = call_gemini_with_fallback(
        prompt=prompt,
        schema=SymptomAnalysisSchema,
        fallback_func=_fallback_analyze_symptoms,
        symptoms_text=symptoms_text
    )
    
    if isinstance(result, tuple):
        # We handle backwards compatibility if the tuple was somehow returned
        return _fallback_analyze_symptoms(symptoms_text)
        
    return result
