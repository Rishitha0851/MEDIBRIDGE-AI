import streamlit as st

def init_session_state():
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'mcp_logs' not in st.session_state:
        st.session_state.mcp_logs = []
    if 'patient_name' not in st.session_state:
        st.session_state.patient_name = 'Demo User'
    if 'patient_age' not in st.session_state:
        st.session_state.patient_age = "30"
    if 'patient_gender' not in st.session_state:
        st.session_state.patient_gender = "Not Specified"
    if 'review_queue' not in st.session_state:
        st.session_state.review_queue = []
    if 'latest_security_status' not in st.session_state:
        st.session_state.latest_security_status = None
    if 'latest_ai_confidence' not in st.session_state:
        st.session_state.latest_ai_confidence = None

    if 'active_case' not in st.session_state:
        st.session_state.active_case = {
            'symptoms': '',
            'condition': '',
            'risk_score': 0,
            'confidence_score': 0,
            'urgency_level': '',
            'action': '',
            'reasoning': '',
            'doctor_review_required': False,
            'recommended_specialist': '',
            'reason': '',
            'priority': '',
            'doctor_urgency': '',
            'consultation_advice': '',
            'doc_name': '',
            'doc_id': '',
            'hospital': '',
            'availability': '',
            'date': '',
            'time': '',
            'booking_status': '',
            'patient_summary': '',
            'case_history': '',
            'medical_notes': '',
            'possible_conditions': '',
            'risk_level': '',
            'recommended_doctor': '',
            'recommended_tests': '',
            'suggested_follow_up': '',
            'medical_disclaimer': '',
            'primary_possible_condition': '',
            'severity_level': '',
            'supporting_findings': '',
            'differential_diagnoses': [],
            'recommended_specialty': '',
            'immediate_next_steps': '',
            'home_care_advice': '',
            'emergency_warning_signs': '',
            'recommended_laboratory_tests': '',
            'recommended_imaging_tests': '',
            'prescription_disclaimer': 'DISCLAIMER: Only a licensed physician can prescribe medication or make a final diagnosis.',
            'record_id': '',
            'timestamp': ''
        }

def update_active_case(key, data):
    for k, v in data.items():
        st.session_state.active_case[k] = v

def get_risk_badge(urgency):
    urgency = str(urgency).lower()
    if urgency in ["high", "critical", "emergency"]: return "🚨 High Risk"
    if urgency == "medium": return "⚠️ Medium Risk"
    if urgency == "low": return "✅ Low Risk"
    return ""

def get_severity_badge(severity):
    severity = str(severity).lower()
    if severity == "critical": return "🔴 Critical"
    if severity == "high": return "🟠 High"
    if severity == "moderate": return "🟡 Moderate"
    if severity == "low": return "🟢 Low"
    return ""

def render_timeline_status(step):
    st.markdown(f"""
    <div class='timeline-item' style='opacity: 0.7;'>
        <span class='badge badge-info'>{step['agent']}</span> <span class='badge badge-warning'>RUNNING <span class='status-dot status-running' style='margin:0 0 0 5px;'></span></span>
    </div>
    """, unsafe_allow_html=True)

def render_agent_exec(m):
    st.markdown(f"""
    <div class='timeline-item'>
        <div style='margin-bottom: 10px;'>
            <span class='badge badge-info'>{m['agent']}</span> 
            <span class='badge badge-success'>COMPLETED</span>
            <span style='float: right; font-family: monospace; font-size: 12px; color: #94A3B8;'>{m['time']}</span>
        </div>
        <div class='metric-row'><div class='metric-label'>Tool Used</div><div class='metric-value'>{m['tool']}</div></div>
        <div class='metric-row'><div class='metric-label'>Reasoning</div><div class='metric-value' style='color: #38BDF8;'>{m['reasoning']}</div></div>
        <div class='metric-row'><div class='metric-label'>Input</div><div class='metric-value'>{m['input']}</div></div>
        <div class='metric-row'><div class='metric-label'>Output</div><div class='metric-value' style='color: #4ADE80;'>{m['output']}</div></div>
    </div>
    """, unsafe_allow_html=True)
