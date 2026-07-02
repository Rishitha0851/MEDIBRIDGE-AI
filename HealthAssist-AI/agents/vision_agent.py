import os
import json
from google import genai
from pydantic import BaseModel, Field
from typing import List
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

class DocumentAnalysisOutput(BaseModel):
    document_type: str = Field(description="E.g. Blood Test, MRI Report, Prescription, X-Ray, etc.")
    primary_possible_condition: str = Field(description="Primary probable medical condition found or implied.")
    extracted_medical_information: str = Field(description="Key clinical data and summary extracted.")
    important_laboratory_values: str = Field(description="Significant lab values and ranges (if any).")
    abnormal_findings: List[str] = Field(description="List of abnormal findings.")
    diseases_or_conditions_mentioned: List[str] = Field(description="List of conditions mentioned.")
    medicines_mentioned: List[str] = Field(description="List of medications mentioned.")
    confidence_score: int = Field(description="AI confidence score 0-100.")
    severity_level: str = Field(description="Severity level: Low, Moderate, High, Critical.")
    reasoning: str = Field(description="Why this diagnosis or severity was suggested.")
    supporting_findings: str = Field(description="Supporting report findings.")
    differential_diagnoses: List[str] = Field(description="Top 3 alternative diagnoses.")
    recommended_specialty: str = Field(description="Recommended Medical Specialty.")
    immediate_next_steps: str = Field(description="Immediate Next Steps.")
    home_care_advice: str = Field(description="Home Care Advice.")
    emergency_warning_signs: str = Field(description="Emergency Warning Signs.")
    recommended_laboratory_tests: str = Field(description="Recommended Laboratory Tests.")
    recommended_imaging_tests: str = Field(description="Recommended Imaging Tests (if applicable).")
    prescription_disclaimer: str = Field(description="Disclaimer stating that only a licensed physician can prescribe medication.")
    doctor_review_required: bool = Field(description="Whether this case requires human doctor review.")

def analyze_medical_document(file_path: str, mime_type: str) -> dict:
    try:
        # Upload the file to Gemini using the File API
        uploaded_file = client.files.upload(path=file_path, config={'mime_type': mime_type})
        
        prompt = "You are an expert AI clinical decision support system. Analyze the provided medical document/image and extract the requested fields accurately into a structured clinical report. If a field doesn't apply (e.g. no medicines), leave it empty or note 'None'."
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[uploaded_file, prompt],
            config={
                'response_mime_type': 'application/json',
                'response_schema': DocumentAnalysisOutput,
                'temperature': 0.2
            }
        )
        
        # Cleanup uploaded file from Google's servers
        try:
            client.files.delete(name=uploaded_file.name)
        except Exception:
            pass

        return json.loads(response.text)
    except Exception as e:
        print(f"Vision Agent Error: {str(e)}")
        # Fallback dictionary
        return {
            "document_type": "Unknown Document",
            "primary_possible_condition": "Unknown",
            "extracted_medical_information": f"Error analyzing document: {str(e)}",
            "important_laboratory_values": "N/A",
            "abnormal_findings": [],
            "diseases_or_conditions_mentioned": [],
            "medicines_mentioned": [],
            "confidence_score": 0,
            "severity_level": "Moderate",
            "reasoning": "Fallback due to API error.",
            "supporting_findings": "None",
            "differential_diagnoses": [],
            "recommended_specialty": "General Physician",
            "immediate_next_steps": "Please consult a doctor manually with your document.",
            "home_care_advice": "Rest and observe.",
            "emergency_warning_signs": "If you experience severe symptoms, seek emergency care.",
            "recommended_laboratory_tests": "N/A",
            "recommended_imaging_tests": "N/A",
            "prescription_disclaimer": "DISCLAIMER: Only a licensed physician can prescribe medication.",
            "doctor_review_required": True
        }
