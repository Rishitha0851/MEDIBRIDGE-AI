import sys
import os
import time
from datetime import datetime
from pydantic import BaseModel, Field
from config.llm import call_gemini_with_fallback

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from mcp_server import server

class MedicalReportSchema(BaseModel):
    patient_summary: str = Field(description="Brief professional summary of the patient's presentation.")
    symptoms: str = Field(description="Formatted list of reported symptoms.")
    possible_conditions: str = Field(description="List of possible conditions based on symptoms.")
    risk_level: str = Field(description="The determined medical risk level.")
    recommended_doctor: str = Field(description="The recommended specialist for consultation.")
    recommended_tests: str = Field(description="Suggested medical tests (e.g., Blood test, ECG).")
    suggested_follow_up: str = Field(description="Advice on when and how to follow up.")
    medical_disclaimer: str = Field(description="A standard medical disclaimer stating this is AI-generated and not definitive medical advice.")

def _fallback_summarize(patient_name, symptoms, condition, severity, recommended_specialist):
    """Fallback rule-based summarization."""
    patient_summary = f"{patient_name} presented with '{symptoms}'. Diagnosed preliminarily as {condition}."
    return {
        "patient_summary": patient_summary,
        "symptoms": symptoms,
        "possible_conditions": condition,
        "risk_level": severity,
        "recommended_doctor": recommended_specialist,
        "recommended_tests": "Standard vitals and physical examination.",
        "suggested_follow_up": "Follow up with the recommended specialist as soon as possible.",
        "medical_disclaimer": "DISCLAIMER: This is an AI-generated triage report and does not constitute a definitive medical diagnosis."
    }

def summarize_and_save(patient_name, symptoms, condition, severity, recommended_specialist="General Physician"):
    """
    Generates a professional medical consultation report using Gemini and saves the record.
    Returns (report_dict, record_id, timestamp)
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_recorded = datetime.now().strftime("%Y-%m-%d")
    record_id = f"HR-{int(time.time())}"
    
    prompt = f"""
    You are an expert medical scribe AI. Generate a professional Medical Consultation Report for the following patient:
    Patient Name: {patient_name}
    Symptoms: {symptoms}
    Preliminary Condition: {condition}
    Severity/Risk Level: {severity}
    Recommended Specialist: {recommended_specialist}
    """
    
    report_data = call_gemini_with_fallback(
        prompt=prompt,
        schema=MedicalReportSchema,
        fallback_func=_fallback_summarize,
        patient_name=patient_name,
        symptoms=symptoms,
        condition=condition,
        severity=severity,
        recommended_specialist=recommended_specialist
    )
    
    # Save to database via MCP tool
    server.save_health_record(patient_name, symptoms, condition, severity, date_recorded)
    
    return report_data, record_id, timestamp

def get_my_records(patient_name):
    """
    Fetches patient's historical records.
    """
    return server.get_health_records(patient_name)
