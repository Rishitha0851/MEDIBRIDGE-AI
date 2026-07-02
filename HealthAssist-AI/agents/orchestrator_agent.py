import time
from agents import symptom_agent, doctor_agent, appointment_agent, records_agent
from agents import security_agent, emergency_agent, evaluation_agent
from config.settings import ENABLE_HITL
from mcp_server import server

def process_health_query(patient_name, age, gender, symptoms_text):
    """
    Orchestrates the multi-agent workflow and yields state updates for the UI.
    """
    start_time = time.time()
    
    # --- Step 0: Security & Emergency Checks ---
    yield {"type": "status", "agent": "Security Agent", "status": "RUNNING"}
    sec_check = security_agent.check_compliance(symptoms_text)
    
    # Update UI with security status
    yield {"type": "security_status", "data": sec_check}
    
    if not sec_check["is_safe"]:
        yield {"type": "final", "message": "Input blocked due to malicious prompt injection or policy violation.", "total_time": f"{time.time() - start_time:.2f}s"}
        return
        
    # Use sanitized text for the rest of the pipeline
    safe_symptoms = sec_check["sanitized_text"]

    yield {"type": "status", "agent": "Emergency Agent", "status": "RUNNING"}
    em_check = emergency_agent.evaluate_emergency(safe_symptoms)
    is_emergency = em_check["is_emergency"]
    
    if is_emergency:
        yield {"type": "agent_execution", "agent": "Emergency Agent", "status": "COMPLETED", "tool": "Keyword Check", "input": safe_symptoms, "output": "Emergency Detected", "reasoning": "Life-threatening keywords found.", "time": "0.1s"}

    # --- Step 1: Symptom Analysis ---
    step_start = time.time()
    yield {"type": "status", "agent": "Symptom Analysis Agent", "status": "RUNNING"}
    
    # Replace rule-based logic with Gemini LLM call
    symptom_analysis = symptom_agent.analyze_symptoms(safe_symptoms)
    time.sleep(0.5)
    step_time = time.time() - step_start
    
    yield {
        "type": "agent_execution",
        "agent": "Symptom Analysis Agent",
        "status": "COMPLETED",
        "reasoning": symptom_analysis.get('reasoning', ''),
        "tool": "Diagnostic Reasoning",
        "input": safe_symptoms,
        "output": f"Condition: {symptom_analysis.get('primary_possible_condition', 'N/A')} | Severity: {symptom_analysis.get('severity_level', 'Unknown')}",
        "time": f"{step_time:.2f}s"
    }
    
    # Push updated schema to active case
    data_to_push = {
        "condition": symptom_analysis.get('primary_possible_condition', ''),
        "confidence_score": symptom_analysis.get('confidence_score', 0),
        "urgency_level": symptom_analysis.get('severity_level', ''), # map severity -> urgency for old agents
        "action": symptom_analysis.get('immediate_next_steps', ''),
        "symptoms": safe_symptoms,
        "reasoning": symptom_analysis.get('reasoning', ''),
        "doctor_review_required": symptom_analysis.get('doctor_review_required', False)
    }
    # Add new CDSS fields
    data_to_push.update(symptom_analysis)
    
    yield {"type": "data_update", "key": "symptom", "data": data_to_push}
    
    import datetime
    server.save_analytics_log(
        activity_type="Symptom Analysis",
        patient_name=patient_name,
        age=age,
        gender=gender,
        input_data=safe_symptoms,
        primary_diagnosis=symptom_analysis.get('primary_possible_condition', 'Unknown'),
        confidence=symptom_analysis.get('confidence_score', 0),
        severity=symptom_analysis.get('severity_level', 'Unknown'),
        specialist=symptom_analysis.get('recommended_specialty', 'General Physician'),
        emergency_flag=1 if is_emergency else 0,
        timestamp=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    
    probable_conditions = symptom_analysis.get('primary_possible_condition', 'Unknown Condition')
    urgency_level = symptom_analysis.get('severity_level', 'Unknown')
    confidence_score = symptom_analysis.get('confidence_score', 0)
    reasoning = symptom_analysis.get('reasoning', 'No reasoning provided')
    doctor_review_required = symptom_analysis.get('doctor_review_required', False)
    

    # --- Step 2: Doctor Recommendation ---
    step_start = time.time()
    yield {"type": "status", "agent": "Doctor Recommendation Agent", "status": "RUNNING"}
    
    # TODO: Gemini integration to map condition to specialty
    yield {"type": "mcp", "tool": f"query_mcp_database('doctors', match_condition='{probable_conditions}')"}
    recommended_specialist, doc_reason, priority, doctor_urgency, consultation_advice, doctor_data = doctor_agent.recommend_doctor(safe_symptoms, probable_conditions)
    time.sleep(0.6)
    
    doc_id = doctor_data.get('id', 1)
    doc_name = doctor_data.get('name', 'Unknown Doctor')
    step_time = time.time() - step_start
    
    yield {
        "type": "agent_execution",
        "agent": "Doctor Recommendation Agent",
        "status": "COMPLETED",
        "reasoning": doc_reason,
        "tool": "Specialist Matching Engine",
        "input": f"Conditions: {probable_conditions}",
        "output": f"Specialist: {recommended_specialist}",
        "time": f"{step_time:.2f}s"
    }
    
    yield {"type": "data_update", "key": "doctor", "data": {
        "recommended_specialist": recommended_specialist, "reason": doc_reason, "priority": priority, 
        "doctor_urgency": doctor_urgency, "consultation_advice": consultation_advice,
        "doc_name": doc_name, "doc_id": doc_id
    }}

    # --- Step 3: Appointment Planning ---
    step_start = time.time()
    yield {"type": "status", "agent": "Appointment Planning Agent", "status": "RUNNING"}
    
    # TODO: Integration with calendar MCP
    yield {"type": "mcp", "tool": f"fetch_availability(doc_id={doc_id})"}
    hospital, available_slots, appt_date, appt_time, booking_status = appointment_agent.check_availability(doc_id)
    time.sleep(0.4)
    
    step_time = time.time() - step_start
    
    yield {
        "type": "agent_execution",
        "agent": "Appointment Planning Agent",
        "status": "COMPLETED",
        "reasoning": "Checked EHR calendar for earliest free slot.",
        "tool": "EHR Scheduler API",
        "input": f"Doc ID: {doc_id}",
        "output": f"Slot: {appt_date} at {appt_time} ({booking_status})",
        "time": f"{step_time:.2f}s"
    }
    
    yield {"type": "data_update", "key": "appointment", "data": {
        "hospital": hospital, "availability": available_slots, "date": appt_date, 
        "time": appt_time, "booking_status": booking_status
    }}

    # --- Step 4: Health Records ---
    step_start = time.time()
    yield {"type": "status", "agent": "Medical Records Agent", "status": "RUNNING"}
    
    yield {"type": "mcp", "tool": f"secure_write_record(patient_name='{patient_name}')"}
    report_data, record_id, record_timestamp = records_agent.summarize_and_save(patient_name, safe_symptoms, probable_conditions, urgency_level, recommended_specialist)
    time.sleep(0.5)
    
    step_time = time.time() - step_start
    
    yield {
        "type": "agent_execution",
        "agent": "Medical Records Agent",
        "status": "COMPLETED",
        "reasoning": "Generated structured medical report and stored securely.",
        "tool": "Secure Records Writer",
        "input": f"Patient: {patient_name}, Diagnosis: {probable_conditions}",
        "output": f"Record ID: {record_id} saved.",
        "time": f"{step_time:.2f}s"
    }
    
    report_data["record_id"] = record_id
    report_data["timestamp"] = record_timestamp
    yield {"type": "data_update", "key": "records", "data": report_data}
    
    # --- Step 5: HITL Check & Final response ---
    total_time = time.time() - start_time
    urgent_prefix = "🚨 **URGENT MEDICAL ADVICE:** " if urgency_level.lower() in ["high", "critical", "emergency"] else ""
    final_response = f"{urgent_prefix}Based on your symptoms, the system predicts **{probable_conditions}** (Confidence: {confidence_score}%).\n\nI recommend consulting **{recommended_specialist}**. I have found availability at **{hospital}** and suggest booking for **{appt_date} at {appt_time}**.\n\nYour consultation has been securely saved to Health Records as `{record_id}`."
    
    # AI Confidence payload
    ai_confidence_payload = {
        "score": confidence_score,
        "reasoning": reasoning,
        "risk_level": urgency_level
    }
    yield {"type": "ai_confidence", "data": ai_confidence_payload}
    
    # Evaluate final response (placeholder metric)
    eval_score = evaluation_agent.evaluate_response_confidence(final_response)
    evaluation_agent.log_metric("Orchestrator", "End-to-End Confidence", eval_score)
    
    # Human-in-the-Loop Check
    requires_hitl = False
    hitl_reasons = []
    
    if confidence_score < 80:
        requires_hitl = True
        hitl_reasons.append("AI confidence < 80%")
    if doctor_review_required:
        requires_hitl = True
        hitl_reasons.append("AI determined doctor review is required")
    if urgency_level.lower() in ["high", "critical", "emergency"]:
        requires_hitl = True
        hitl_reasons.append(f"Medical urgency is {urgency_level.upper()}")
    if is_emergency:
        requires_hitl = True
        hitl_reasons.append("Emergency detected")
        
    if requires_hitl and ENABLE_HITL:
        yield {
            "type": "hitl_required", 
            "message": "Doctor Approval Required", 
            "reasons": hitl_reasons,
            "case_data": {
                "patient_name": patient_name,
                "symptoms": safe_symptoms,
                "condition": probable_conditions,
                "risk_level": urgency_level,
                "confidence_score": confidence_score,
                "proposed_response": final_response,
                "timestamp": record_timestamp,
                "doc_name": doc_name,
                "recommended_specialist": recommended_specialist,
                "hospital": hospital,
                "appt_date": appt_date,
                "appt_time": appt_time,
                "consultation_advice": consultation_advice
            },
            "total_time": f"{total_time:.2f}s"
        }
    else:
        yield {"type": "final", "message": final_response, "total_time": f"{total_time:.2f}s"}
