from fpdf import FPDF
import datetime

def generate_report_pdf(patient_name: str, file_name: str, analysis: dict):
    pdf = FPDF()
    pdf.add_page()
    
    # Title
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "MEDIBRIDGE AI - Document Analysis Report", ln=True, align='C')
    pdf.ln(5)
    
    # Header info
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, f"Patient Name: {patient_name}", ln=True)
    pdf.cell(0, 10, f"Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True)
    pdf.cell(0, 10, f"Source File: {file_name}", ln=True)
    pdf.ln(5)
    
    # Analysis Fields
    fields = [
        ("Document Type", analysis.get("document_type", "N/A")),
        ("Primary Possible Condition", analysis.get("primary_possible_condition", "N/A")),
        ("Severity Level", analysis.get("severity_level", "N/A")),
        ("AI Confidence", str(analysis.get("confidence_score", 0)) + "%"),
        ("Extracted Medical Information", analysis.get("extracted_medical_information", "N/A")),
        ("Important Laboratory Values", analysis.get("important_laboratory_values", "N/A")),
        ("Abnormal Findings", ", ".join(analysis.get("abnormal_findings", [])) if analysis.get("abnormal_findings") else "None"),
        ("Diseases/Conditions Mentioned", ", ".join(analysis.get("diseases_or_conditions_mentioned", [])) if analysis.get("diseases_or_conditions_mentioned") else "None"),
        ("Medicines Mentioned", ", ".join(analysis.get("medicines_mentioned", [])) if analysis.get("medicines_mentioned") else "None"),
        ("Reasoning", analysis.get("reasoning", "N/A")),
        ("Supporting Findings", analysis.get("supporting_findings", "N/A")),
        ("Differential Diagnoses", ", ".join(analysis.get("differential_diagnoses", [])) if analysis.get("differential_diagnoses") else "None"),
        ("Recommended Specialty", analysis.get("recommended_specialty", "N/A")),
        ("Immediate Next Steps", analysis.get("immediate_next_steps", "N/A")),
        ("Home Care Advice", analysis.get("home_care_advice", "N/A")),
        ("Emergency Warning Signs", analysis.get("emergency_warning_signs", "N/A")),
        ("Recommended Laboratory Tests", analysis.get("recommended_laboratory_tests", "N/A")),
        ("Recommended Imaging Tests", analysis.get("recommended_imaging_tests", "N/A")),
        ("Prescription Disclaimer", analysis.get("prescription_disclaimer", "N/A")),
    ]
    
    for title, content in fields:
        if content and content != "N/A" and content != "None":
            pdf.set_font("Arial", 'B', 12)
            pdf.cell(0, 8, title, ln=True)
            pdf.set_font("Arial", '', 11)
            # multi_cell handles line breaks
            # we need to replace special characters if Arial doesn't support them, but standard text is fine.
            clean_content = str(content).encode('latin-1', 'replace').decode('latin-1')
            pdf.multi_cell(0, 6, clean_content)
            pdf.ln(4)
            
    return pdf.output()
