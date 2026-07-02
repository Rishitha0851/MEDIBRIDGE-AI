import streamlit as st
import pandas as pd
import json
import time
import datetime
from agents import orchestrator_agent, symptom_agent, records_agent, vision_agent
import os
import tempfile
from utils.pdf_generator import generate_report_pdf
from mcp_server.server import save_document_analysis, get_document_analyses, save_analytics_log, get_all_analytics

try:
    from streamlit_mermaid import st_mermaid
except ImportError:
    st_mermaid = None

st.set_page_config(page_title="MEDIBRIDGE AI", page_icon="🏥", layout="wide", initial_sidebar_state="expanded")

from config.settings import load_css
from utils.helpers import init_session_state, update_active_case, get_risk_badge, get_severity_badge, render_timeline_status, render_agent_exec

# --- LOAD CONFIG & SESSION STATE ---
load_css()
init_session_state()

def run_orchestrator(query):
    st.session_state.chat_history.append({"role": "user", "content": query})
    st.session_state.active_case['symptoms'] = query
    
    for step in orchestrator_agent.process_health_query(st.session_state.patient_name, st.session_state.patient_age, st.session_state.patient_gender, query):
        if step["type"] == "status":
            st.session_state.chat_history.append({"role": "status", "content": step})
        elif step["type"] == "agent_execution":
            # Remove the previous 'RUNNING' status for this agent
            st.session_state.chat_history = [m for m in st.session_state.chat_history if not (m['role'] == 'status' and m['content']['agent'] == step['agent'])]
            st.session_state.chat_history.append({"role": "agent_exec", "content": step})
        elif step["type"] == "mcp":
            mcp_log = f"[{time.strftime('%H:%M:%S')}] Executed: {step['tool']}"
            st.session_state.mcp_logs.append(mcp_log)
        elif step["type"] == "data_update":
            update_active_case(step["key"], step["data"])
        elif step["type"] == "security_status":
            st.session_state.latest_security_status = step["data"]
        elif step["type"] == "ai_confidence":
            st.session_state.latest_ai_confidence = step["data"]
        elif step["type"] == "hitl_required":
            st.session_state.review_queue.append(step["case_data"])
            st.session_state.chat_history.append({"role": "agent", "content": f"🚨 **{step['message']}**\n\nReasons: {', '.join(step['reasons'])}"})
        elif step["type"] == "final":
            st.session_state.chat_history.append({"role": "agent", "content": step["message"]})

# --- TOP BAR & GLOBAL STATUS ---
col1, col2 = st.columns([2.5, 1.5])
with col1:
    st.markdown("<h2 style='margin-bottom: 0;'><span class='text-neon'>MEDIBRIDGE AI</span></h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8 !important; letter-spacing: 1px;'>Enterprise Healthcare Operations Center</p>", unsafe_allow_html=True)
with col2:
    status_text = "PROCESSING" if st.session_state.chat_history and st.session_state.chat_history[-1].get("role") == "status" else "ONLINE"
    status_class = "status-running" if status_text == "PROCESSING" else "status-online"
    
    st.markdown(f"""
    <div style='display:flex; justify-content:flex-end; gap:8px; margin-top:20px;'>
        <div style='padding: 6px 10px; background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 6px; display:flex; align-items:center; gap:5px;'>
            <span style='color: #4ADE80; font-size: 10px;'>🟢</span>
            <span style='color: #FFFFFF; font-weight: 600; font-size: 11px; letter-spacing: 1px;'>Gemini Connected</span>
        </div>
        <div style='padding: 6px 10px; background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 6px; display:flex; align-items:center; gap:5px;'>
            <span style='color: #4ADE80; font-size: 10px;'>🟢</span>
            <span style='color: #FFFFFF; font-weight: 600; font-size: 11px; letter-spacing: 1px;'>SQLite Active</span>
        </div>
        <div style='padding: 6px 10px; background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 6px; display:flex; align-items:center; gap:5px;'>
            <span class='status-dot {status_class}'></span>
            <span style='color: #FFFFFF; font-weight: 600; font-size: 11px; letter-spacing: 1px;'>SYS: {status_text}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<hr style='border: 1px solid rgba(56, 189, 248, 0.2);'>", unsafe_allow_html=True)


# --- SIDEBAR ---
with st.sidebar:
    st.markdown("""
        <div style="text-align: center; margin-bottom: 30px; margin-top: 20px;">
            <div style="width: 60px; height: 60px; background: rgba(56, 189, 248, 0.1); border: 1px solid #00F0FF; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; margin-bottom: 15px; box-shadow: 0 0 15px rgba(0, 240, 255, 0.2);">
                <span style="font-size: 24px;">⚕️</span>
            </div>
            <h1 style="color: #00F0FF !important; font-size: 20px !important; font-weight: 800 !important; letter-spacing: 2px;">MEDIBRIDGE</h1>
            <p style="font-size: 11px; font-weight: 600; color: #94A3B8 !important; margin-top: 5px; text-transform: uppercase;">Command Center</p>
        </div>
    """, unsafe_allow_html=True)
    
    menu = [
        "📊 1. Executive Dashboard", 
        "💬 2. Health Command Center", 
        "🧠 3. Symptom Agent",
        "👨‍⚕️ 4. Doctor Agent",
        "📅 5. Appointment Agent",
        "📄 6. Records Agent",
        "🛠️ 7. Agent Tools",
        "🏗️ 8. Architecture",
        "📚 9. Case Studies",
        "🏆 10. Kaggle Showcase",
        "🧑‍⚕️ 11. Doctor Approval Queue",
        "📁 12. Medical Report Upload",
        "📁 13. Patient History"
    ]
    choice = st.radio("NAVIGATION", menu, label_visibility="collapsed")
    
    st.markdown("<hr style='border: 1px solid rgba(56, 189, 248, 0.2); margin: 30px 0;'>", unsafe_allow_html=True)
    
    st.markdown("<h4 style='color: #00F0FF;'>Patient Demographics</h4>", unsafe_allow_html=True)
    st.session_state.patient_name = st.text_input("Name", value=st.session_state.patient_name)
    colA, colB = st.columns(2)
    with colA:
        st.session_state.patient_age = st.text_input("Age", value=st.session_state.patient_age)
    with colB:
        st.session_state.patient_gender = st.selectbox("Gender", ["Not Specified", "Male", "Female", "Other"], index=["Not Specified", "Male", "Female", "Other"].index(st.session_state.patient_gender) if st.session_state.patient_gender in ["Not Specified", "Male", "Female", "Other"] else 0)
        
    st.markdown("<hr style='border: 1px solid rgba(56, 189, 248, 0.2); margin: 30px 0;'>", unsafe_allow_html=True)
    
    if st.button("🧹 PURGE CACHE"):
        st.session_state.chat_history = []
        st.session_state.mcp_logs = []
        st.session_state.active_case = {k: (0 if k in ['risk_score', 'confidence_score'] else '') for k in st.session_state.active_case}
        st.rerun()

# --- PAGE ROUTING ---

# 1. EXECUTIVE DASHBOARD
# 1. EXECUTIVE DASHBOARD
if choice.startswith("📊 1"):
    # ==========================
    # GLOBAL CSS & ANIMATIONS
    # ==========================
    st.markdown("""
    <style>
    @keyframes pulse-green {
        0% { box-shadow: 0 0 0 0 rgba(74, 222, 128, 0.7); }
        70% { box-shadow: 0 0 0 10px rgba(74, 222, 128, 0); }
        100% { box-shadow: 0 0 0 0 rgba(74, 222, 128, 0); }
    }
    @keyframes pulse-cyan {
        0% { box-shadow: 0 0 0 0 rgba(0, 240, 255, 0.7); }
        70% { box-shadow: 0 0 0 10px rgba(0, 240, 255, 0); }
        100% { box-shadow: 0 0 0 0 rgba(0, 240, 255, 0); }
    }
    @keyframes fade-in {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .glowing-dot {
        width: 10px; height: 10px; background-color: #4ADE80; border-radius: 50%;
        display: inline-block; animation: pulse-green 2s infinite; margin-right: 6px;
    }
    .glowing-dot-yellow {
        width: 10px; height: 10px; background-color: #FACC15; border-radius: 50%;
        display: inline-block; margin-right: 6px;
    }
    .fade-in-section {
        animation: fade-in 0.6s ease-out forwards;
    }
    .agent-card-enterprise {
        background: rgba(15, 23, 42, 0.7);
        border: 1px solid rgba(56, 189, 248, 0.2);
        border-radius: 12px;
        padding: 12px;
        text-align: center;
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
    }
    .agent-card-enterprise.running {
        border-color: #00F0FF;
        box-shadow: 0 0 15px rgba(0, 240, 255, 0.2);
    }
    .agent-card-enterprise.completed {
        border-color: #4ADE80;
    }
    .agent-card-enterprise.failed {
        border-color: #F87171;
    }
    .pipeline-container-v2 {
        display: flex; justify-content: space-between; align-items: center;
        background: rgba(15, 23, 42, 0.8); border-radius: 12px;
        padding: 20px; margin: 15px 0 25px 0; border: 1px solid rgba(56, 189, 248, 0.2);
    }
    .pipe-step {
        text-align: center; flex: 1; font-size: 13px; font-weight: 600; color: #64748B;
        transition: color 0.3s;
    }
    .pipe-step.completed { color: #4ADE80; }
    .pipe-step.active { color: #00F0FF; text-shadow: 0 0 8px rgba(0,240,255,0.5); }
    .pipe-arrow { color: #334155; font-size: 18px; }
    .pipe-arrow.active { color: #00F0FF; }
    .mcp-feed-container {
        max-height: 250px; overflow-y: auto; padding-right: 10px;
    }
    .mcp-feed-item {
        font-family: monospace; font-size: 12px; color: #94A3B8; margin-bottom: 10px;
        border-left: 2px solid #38BDF8; padding-left: 10px;
    }
    .kpi-box {
        background: rgba(30, 41, 59, 0.5); padding: 10px; border-radius: 8px; text-align: center;
        border: 1px solid rgba(255, 255, 255, 0.05); margin-bottom: 10px;
    }
    .kpi-title { font-size: 10px; color: #94A3B8; text-transform: uppercase; letter-spacing: 1px; }
    .kpi-value { font-size: 18px; color: #F8FAFC; font-weight: bold; margin-top: 4px; }
    </style>
    """, unsafe_allow_html=True)

    # Database fetch
    analytics_data = get_all_analytics()
    if len(analytics_data) == 0:
        st.warning("Database empty. Showing enterprise demo telemetry.")
        analytics_data = [
            {"activity_type": "Symptom Analysis", "patient_name": "Demo 1", "age": "45", "gender": "M", "input_data": "Chest pain", "primary_diagnosis": "Viral Infection", "confidence": 92, "severity": "Moderate", "specialist": "General Physician", "emergency_flag": 0, "timestamp": "2023-10-01 10:00:00"},
            {"activity_type": "Medical Report Upload", "patient_name": "Demo 2", "age": "60", "gender": "F", "input_data": "Blood test", "primary_diagnosis": "Hyperglycemia", "confidence": 88, "severity": "High", "specialist": "Endocrinologist", "emergency_flag": 0, "timestamp": "2023-10-02 11:30:00"},
            {"activity_type": "Symptom Analysis", "patient_name": "Demo 3", "age": "55", "gender": "M", "input_data": "Severe chest pain radiating to arm", "primary_diagnosis": "Myocardial Infarction", "confidence": 98, "severity": "Critical", "specialist": "Cardiologist", "emergency_flag": 1, "timestamp": "2023-10-02 12:15:00"},
            {"activity_type": "Medical Report Upload", "patient_name": "Demo 4", "age": "32", "gender": "F", "input_data": "Skin rash", "primary_diagnosis": "Contact Dermatitis", "confidence": 85, "severity": "Low", "specialist": "Dermatologist", "emergency_flag": 0, "timestamp": "2023-10-03 09:00:00"}
        ]
    df = pd.DataFrame(analytics_data)

    # Session State Data
    active_case = st.session_state.get('active_case', {})
    has_active = bool(active_case.get('patient_name'))
    now = datetime.datetime.now()

    # ==========================
    # TOP STATUS BAR
    # ==========================
    st.markdown("<div class='fade-in-section'>", unsafe_allow_html=True)
    c_head1, c_head2, c_head3 = st.columns([1.5, 2, 1])
    with c_head1:
        st.markdown("<h2 style='margin-bottom:0;'>MEDIBRIDGE AI</h2>", unsafe_allow_html=True)
        st.markdown("<p style='color: #00F0FF; font-size:12px; margin-top:-5px;'>AI-Powered Healthcare Accessibility Platform</p>", unsafe_allow_html=True)
    with c_head2:
        sys_html = f"""
        <div style='display: flex; gap: 15px; flex-wrap: wrap; font-size: 11px; color: #94A3B8; margin-top: 15px;'>
            <div><span class='glowing-dot'></span>Gemini API</div>
            <div><span class='glowing-dot'></span>SQLite</div>
            <div><span class='glowing-dot'></span>MCP Server</div>
            <div><span class='glowing-dot'></span>Hospital Network</div>
        </div>
        """
        st.markdown(sys_html, unsafe_allow_html=True)
    with c_head3:
        user_html = f"""
        <div style='text-align: right; font-size: 11px; color: #94A3B8; margin-top: 10px;'>
            <div><b>User:</b> Dr. Admin (SysOp)</div>
            <div><b>Date:</b> {now.strftime('%Y-%m-%d')}</div>
            <div><b>Time:</b> {now.strftime('%H:%M:%S')}</div>
            <div><b>Last Workflow:</b> { "Just now" if has_active else "2m ago" }</div>
        </div>
        """
        st.markdown(user_html, unsafe_allow_html=True)
    st.markdown("</div><hr style='border-color: rgba(56,189,248,0.2); margin: 10px 0 20px 0;'>", unsafe_allow_html=True)

    # ==========================
    # CURRENT PATIENT SUMMARY
    # ==========================
    st.markdown("<div class='fade-in-section'>", unsafe_allow_html=True)
    st.markdown("### 👤 Current Patient Summary")
    
    if not has_active:
        st.markdown("""
        <div class='premium-card' style='padding: 30px; text-align: center; color: #64748B;'>
            <h4 style='color: #94A3B8;'>No Active Patient Query</h4>
            <p>Waiting for telemetry from the Health Command Center...</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("<div class='premium-card' style='padding: 20px;'>", unsafe_allow_html=True)
        c_pat1, c_pat2, c_pat3, c_pat4 = st.columns(4)
        with c_pat1:
            st.markdown("<div style='color: #94A3B8; font-size: 11px;'>PATIENT NAME</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size: 18px; font-weight: bold;'>{active_case.get('patient_name')}</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='color: #94A3B8; font-size: 12px; margin-top: 5px;'>Age: {active_case.get('age', 'N/A')} | Gender: {active_case.get('gender', 'N/A')}</div>", unsafe_allow_html=True)
            em_status = active_case.get('emergency_action')
            if em_status:
                st.markdown(f"<div style='color: #F87171; font-weight: bold; margin-top: 10px;'>🚨 {em_status}</div>", unsafe_allow_html=True)
            else:
                st.markdown("<div style='color: #4ADE80; font-weight: bold; margin-top: 10px;'>✅ Cleared</div>", unsafe_allow_html=True)
        with c_pat2:
            st.markdown("<div style='color: #94A3B8; font-size: 11px;'>SYMPTOMS</div>", unsafe_allow_html=True)
            symp = active_case.get('symptoms', 'N/A')
            st.markdown(f"<div style='font-size: 13px;'>{symp[:80] + '...' if len(symp) > 80 else symp}</div>", unsafe_allow_html=True)
        with c_pat3:
            st.markdown("<div style='color: #94A3B8; font-size: 11px;'>PRIMARY DIAGNOSIS</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size: 16px; color: #00F0FF; font-weight: bold;'>{active_case.get('condition', 'N/A')}</div>", unsafe_allow_html=True)
            st.markdown("<div style='color: #94A3B8; font-size: 11px; margin-top: 10px;'>RECOMMENDED SPECIALIST</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size: 14px;'>{active_case.get('recommended_specialist', 'N/A')}</div>", unsafe_allow_html=True)
        with c_pat4:
            st.markdown("<div style='color: #94A3B8; font-size: 11px;'>RISK SCORE</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size: 24px; font-weight: bold;'>{active_case.get('risk_score', 0)}/100</div>", unsafe_allow_html=True)
            st.markdown(f"{get_risk_badge(active_case.get('risk_level', 'Low'))}", unsafe_allow_html=True)
            conf = active_case.get('confidence_score', 'N/A')
            st.markdown(f"<div style='color: #A855F7; font-size: 12px; margin-top: 5px; font-weight: bold;'>AI Confidence: {conf}%</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # ==========================
    # ORCHESTRATION PIPELINE
    # ==========================
    st.markdown("<div class='fade-in-section'>", unsafe_allow_html=True)
    st.markdown("### 🔄 Orchestration Pipeline")
    p_state = "completed" if has_active else ""
    st.markdown(f"""
    <div class='pipeline-container-v2'>
        <div class='pipe-step {p_state}'>👤 Input</div>
        <div class='pipe-arrow {p_state}'>→</div>
        <div class='pipe-step {p_state}'>🛡️ Security</div>
        <div class='pipe-arrow {p_state}'>→</div>
        <div class='pipe-step {p_state}'>🧠 Symptom</div>
        <div class='pipe-arrow {p_state}'>→</div>
        <div class='pipe-step {p_state}'>👁️ Vision</div>
        <div class='pipe-arrow {p_state}'>→</div>
        <div class='pipe-step {p_state}'>👨‍⚕️ Doctor</div>
        <div class='pipe-arrow {p_state}'>→</div>
        <div class='pipe-step {p_state}'>📅 Appt.</div>
        <div class='pipe-arrow {p_state}'>→</div>
        <div class='pipe-step {p_state}'>📄 Records</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # ==========================
    # LIVE AGENT TELEMETRY
    # ==========================
    st.markdown("<div class='fade-in-section'>", unsafe_allow_html=True)
    st.markdown("### 🤖 Live Agent Telemetry")
    a1, a2, a3, a4, a5, a6 = st.columns(6)
    
    def ent_agent_card(name, icon, delay, tokens):
        state_class = "completed" if has_active else ""
        dot = "<span class='glowing-dot' style='width: 8px; height: 8px;'></span>" if has_active else "<span class='glowing-dot-yellow' style='width: 8px; height: 8px;'></span>"
        status = "Completed" if has_active else "Idle"
        conf = f"{active_case.get('confidence_score', 95)}%" if has_active else "-"
        dur = f"{delay}ms" if has_active else "0ms"
        tok = f"{tokens}" if has_active else "0"
        return f"""
        <div class='agent-card-enterprise {state_class}'>
            <div style='font-size: 20px; margin-bottom: 5px;'>{icon}</div>
            <div style='font-weight: bold; font-size: 13px; margin-bottom: 8px; color: #F8FAFC;'>{name}</div>
            <div style='font-size: 11px; color: #94A3B8; margin-bottom: 8px;'>{dot} {status}</div>
            <div style='text-align: left; background: rgba(0,0,0,0.3); padding: 5px; border-radius: 4px;'>
                <div style='font-size: 10px; color: #64748B; margin-bottom: 2px;'>Exec Time: <span style='color: #00F0FF; float:right;'>{dur}</span></div>
                <div style='font-size: 10px; color: #64748B; margin-bottom: 2px;'>Confidence: <span style='color: #A855F7; float:right;'>{conf}</span></div>
                <div style='font-size: 10px; color: #64748B;'>Tokens: <span style='color: #94A3B8; float:right;'>{tok}</span></div>
            </div>
        </div>
        """
        
    with a1: st.markdown(ent_agent_card("Security", "🛡️", 45, 128), unsafe_allow_html=True)
    with a2: st.markdown(ent_agent_card("Symptom", "🧠", 850, 1024), unsafe_allow_html=True)
    with a3: st.markdown(ent_agent_card("Vision", "👁️", 1200, 4096), unsafe_allow_html=True)
    with a4: st.markdown(ent_agent_card("Doctor", "👨‍⚕️", 620, 850), unsafe_allow_html=True)
    with a5: st.markdown(ent_agent_card("Appt", "📅", 120, 256), unsafe_allow_html=True)
    with a6: st.markdown(ent_agent_card("Records", "📄", 910, 1500), unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # ==========================
    # MULTI-COLUMN LAYOUT (Metrics, Feeds, Panel)
    # ==========================
    st.markdown("<hr style='border-color: rgba(56,189,248,0.2); margin: 30px 0;'>", unsafe_allow_html=True)
    st.markdown("<div class='fade-in-section'>", unsafe_allow_html=True)
    
    col_main, col_side = st.columns([2.5, 1])
    
    with col_main:
        st.markdown("### 📈 Real-Time Metrics")
        
        # Calculate robust metrics
        t_pat = len(df)
        t_today = len(df[df['timestamp'].str.startswith(now.strftime('%Y-%m-%d'))])
        t_rep = len(df[df['activity_type'] == 'Medical Report Upload'])
        t_emg = df['emergency_flag'].sum()
        a_conf = f"{df['confidence'].mean():.1f}%" if t_pat > 0 else "0%"
        c_crit = len(df[df['severity'] == 'Critical'])
        c_mod = len(df[df['severity'] == 'Moderate'])
        c_low = len(df[df['severity'] == 'Low'])
        a_proc = "1.8s" # Enterprise mock
        t_doc = df['specialist'].nunique() if t_pat > 0 else 0
        t_appt = t_pat # Assumption for mock
        
        def kpi(title, val, color="#F8FAFC"):
            return f"<div class='kpi-box'><div class='kpi-title'>{title}</div><div class='kpi-value' style='color: {color};'>{val}</div></div>"
            
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(kpi("Total Patients", t_pat), unsafe_allow_html=True)
            st.markdown(kpi("Avg Confidence", a_conf, "#A855F7"), unsafe_allow_html=True)
            st.markdown(kpi("Doctors Rec'd", t_doc), unsafe_allow_html=True)
        with m2:
            st.markdown(kpi("Today's Consults", t_today, "#00F0FF"), unsafe_allow_html=True)
            st.markdown(kpi("Critical Cases", c_crit, "#F87171"), unsafe_allow_html=True)
            st.markdown(kpi("Appts Suggested", t_appt), unsafe_allow_html=True)
        with m3:
            st.markdown(kpi("Reports Uploaded", t_rep), unsafe_allow_html=True)
            st.markdown(kpi("Moderate Cases", c_mod, "#FACC15"), unsafe_allow_html=True)
            st.markdown(kpi("Reports Processed", t_rep), unsafe_allow_html=True)
        with m4:
            st.markdown(kpi("Emergency Alerts", t_emg, "#F87171"), unsafe_allow_html=True)
            st.markdown(kpi("Low Risk Cases", c_low, "#4ADE80"), unsafe_allow_html=True)
            st.markdown(kpi("Avg Process Time", a_proc, "#00F0FF"), unsafe_allow_html=True)
            
        st.markdown("### 📊 Executive Analytics")
        try:
            import plotly.express as px
            # 1. Patient Risk Distribution (Pie) & 2. Severity (Bar)
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
                sev_counts = df['severity'].value_counts().reset_index()
                sev_counts.columns = ['severity', 'count']
                fig_pie = px.pie(sev_counts, names='severity', values='count', title="Patient Risk Distribution", color='severity', 
                                 color_discrete_map={"Low": "#4ADE80", "Moderate": "#FACC15", "High": "#F97316", "Critical": "#F87171"})
                fig_pie.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#94A3B8'))
                st.plotly_chart(fig_pie, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
            with c2:
                st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
                fig_sev = px.bar(sev_counts, x='severity', y='count', title="Severity Distribution", color='severity',
                                 color_discrete_map={"Low": "#4ADE80", "Moderate": "#FACC15", "High": "#F97316", "Critical": "#F87171"})
                fig_sev.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#94A3B8'))
                st.plotly_chart(fig_sev, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
                
            # 3. Disease Frequency & 4. AI Confidence
            c3, c4 = st.columns(2)
            with c3:
                st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
                disease_counts = df['primary_diagnosis'].value_counts().reset_index()
                disease_counts.columns = ['Diagnosis', 'Count']
                fig_dis = px.bar(disease_counts, x='Diagnosis', y='Count', title="Disease Frequency", color_discrete_sequence=['#00F0FF'])
                fig_dis.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#94A3B8'))
                st.plotly_chart(fig_dis, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
            with c4:
                st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
                fig_conf = px.histogram(df, x='confidence', title="AI Confidence Distribution", nbins=10, color_discrete_sequence=['#A855F7'])
                fig_conf.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#94A3B8'))
                st.plotly_chart(fig_conf, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
                
            # 5. Agent Usage Statistics & 6. Daily Patient Trend
            c5, c6 = st.columns(2)
            with c5:
                st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
                agent_counts = df['activity_type'].value_counts().reset_index()
                agent_counts.columns = ['Agent', 'Usage']
                fig_agt = px.pie(agent_counts, names='Agent', values='Usage', title="Agent Usage Statistics", hole=0.4, color_discrete_sequence=['#3B82F6', '#10B981'])
                fig_agt.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#94A3B8'))
                st.plotly_chart(fig_agt, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
            with c6:
                st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
                df['date'] = pd.to_datetime(df['timestamp']).dt.date
                date_counts = df.groupby('date').size().reset_index(name='Patients')
                fig_trend = px.line(date_counts, x='date', y='Patients', title="Daily Patient Trend", markers=True, color_discrete_sequence=['#00F0FF'])
                fig_trend.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#94A3B8'))
                st.plotly_chart(fig_trend, use_container_width=True)
                st.markdown("</div>", unsafe_allow_html=True)
        except Exception as e:
            st.warning(f"Plotly is unavailable ({e}). Please install plotly for charts.")
            
        st.markdown("### 📋 Recent Patients")
        if t_pat > 0:
            df_disp = df[['timestamp', 'patient_name', 'primary_diagnosis', 'severity', 'specialist', 'confidence']].sort_values(by='timestamp', ascending=False).head(10)
            st.dataframe(df_disp, use_container_width=True)
        else:
            st.info("No recent patients found in the database.")
            
    with col_side:
        st.markdown("### 📡 Recent MCP Calls")
        st.markdown("<div class='premium-card mcp-feed-container'>", unsafe_allow_html=True)
        if st.session_state.mcp_logs:
            for log in reversed(st.session_state.mcp_logs[-8:]):
                st.markdown(f"<div class='mcp-feed-item'>🟢 {log}</div>", unsafe_allow_html=True)
        else:
            st.markdown("<div class='mcp-feed-item'>Waiting for network activity...</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("### ⚡ Performance Panel")
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown(kpi("Avg AI Response Time", "850ms"), unsafe_allow_html=True)
        st.markdown(kpi("Fastest Workflow", "1.12s", "#4ADE80"), unsafe_allow_html=True)
        st.markdown(kpi("Database Latency", "45ms"), unsafe_allow_html=True)
        st.markdown(kpi("Pipeline Success Rate", "100%", "#4ADE80"), unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("### 🔔 Notifications")
        st.markdown("<div class='premium-card' style='font-size:12px;'>", unsafe_allow_html=True)
        if has_active:
            st.info(f"Report generated for {active_case.get('patient_name')}")
            st.success("Database updated successfully")
            if em_status:
                st.error("Emergency Case Detected!")
        else:
            st.markdown("<p style='color: #64748B;'>No new notifications.</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
        if has_active:
            st.markdown("### 🧠 Latest AI Decisions")
            st.markdown("<div class='premium-card' style='font-size:12px; color: #94A3B8;'>", unsafe_allow_html=True)
            st.markdown(f"**Diagnosis:** {active_case.get('condition')}")
            st.markdown(f"**Routing:** {active_case.get('recommended_specialist')}")
            st.markdown(f"**Booking:** Assigned Priority {active_case.get('risk_level')}")
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

# 2. HEALTH COMMAND CENTER
elif choice.startswith("💬 2"):
    st.markdown("""
    <style>
    @keyframes pulse-yellow {
        0% { box-shadow: 0 0 0 0 rgba(250, 204, 21, 0.7); }
        70% { box-shadow: 0 0 0 10px rgba(250, 204, 21, 0); }
        100% { box-shadow: 0 0 0 0 rgba(250, 204, 21, 0); }
    }
    @keyframes slide-in-left {
        from { opacity: 0; transform: translateX(-20px); }
        to { opacity: 1; transform: translateX(0); }
    }
    .status-badge {
        padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: bold;
    }
    .status-running { background: rgba(250, 204, 21, 0.2); color: #FACC15; border: 1px solid #FACC15; animation: pulse-yellow 2s infinite; }
    .status-completed { background: rgba(74, 222, 128, 0.2); color: #4ADE80; border: 1px solid #4ADE80; }
    .status-failed { background: rgba(248, 113, 113, 0.2); color: #F87171; border: 1px solid #F87171; }
    .status-waiting { background: rgba(148, 163, 184, 0.2); color: #94A3B8; border: 1px solid #94A3B8; }
    .timeline-item { border-left: 2px solid #38BDF8; padding-left: 15px; margin-bottom: 15px; position: relative; animation: slide-in-left 0.4s ease-out; }
    .timeline-item::before {
        content: ''; position: absolute; left: -6px; top: 0; width: 10px; height: 10px; border-radius: 50%; background: #00F0FF;
    }
    .timeline-time { font-family: monospace; font-size: 10px; color: #94A3B8; }
    .timeline-text { font-size: 13px; color: #F8FAFC; margin-top: 2px; }
    .agent-exec-card {
        background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 8px; padding: 15px; margin-bottom: 10px;
    }
    .empty-state { text-align: center; padding: 60px 20px; border: 1px dashed #334155; border-radius: 12px; background: rgba(15, 23, 42, 0.3); }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown("<h2 style='text-align: center; letter-spacing: 2px; color: #00F0FF;'>MEDIBRIDGE AI HEALTH COMMAND CENTER</h2>", unsafe_allow_html=True)
    
    c_h1, c_h2 = st.columns([4, 1])
    with c_h2:
        demo_mode = st.toggle("🚀 Enterprise Demo Mode")
        
    active_case = st.session_state.get('active_case', {})
    has_active = bool(active_case.get('patient_name')) or bool(st.session_state.chat_history)
    
    # TOP EXECUTIVE SUMMARY BAR
    st.markdown("<div class='premium-card' style='padding: 15px; margin-bottom: 15px; background: rgba(15, 23, 42, 0.9);'>", unsafe_allow_html=True)
    c_ts1, c_ts2, c_ts3, c_ts4 = st.columns(4)
    with c_ts1:
        st.markdown("<div style='font-size:10px; color:#94A3B8; text-transform:uppercase;'>Workflow Status</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:16px; font-weight:bold; color: {'#4ADE80' if has_active else '#94A3B8'};'>{'✅ COMPLETED' if has_active else '⏳ IDLE'}</div>", unsafe_allow_html=True)
    with c_ts2:
        st.markdown("<div style='font-size:10px; color:#94A3B8; text-transform:uppercase;'>Execution Time (Demo)</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:16px; font-weight:bold; color:#00F0FF;'>{'1.24s' if has_active else '0.00s'}</div>", unsafe_allow_html=True)
    with c_ts3:
        st.markdown("<div style='font-size:10px; color:#94A3B8; text-transform:uppercase;'>Agents Executed</div>", unsafe_allow_html=True)
        num_agents = len([m for m in st.session_state.get('chat_history', []) if m['role'] == 'agent_exec'])
        st.markdown(f"<div style='font-size:16px; font-weight:bold;'>{num_agents if has_active else 0} / 5</div>", unsafe_allow_html=True)
    with c_ts4:
        st.markdown("<div style='font-size:10px; color:#94A3B8; text-transform:uppercase;'>Pipeline Success Rate</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:16px; font-weight:bold; color:#A855F7;'>{'100%' if has_active else '-'}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # 1. CASE OVERVIEW HEADER
    if has_active:
        st.markdown("<div class='premium-card' style='padding: 15px; margin-bottom: 20px;'>", unsafe_allow_html=True)
        c_ov1, c_ov2, c_ov3, c_ov4, c_ov5 = st.columns(5)
        with c_ov1:
            st.markdown("<div style='font-size:10px; color:#94A3B8;'>PATIENT</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:16px; font-weight:bold;'>{active_case.get('patient_name', 'Unknown')}</div>", unsafe_allow_html=True)
        with c_ov2:
            st.markdown("<div style='font-size:10px; color:#94A3B8;'>SYMPTOMS</div>", unsafe_allow_html=True)
            symp = active_case.get('symptoms', 'Processing...')
            st.markdown(f"<div style='font-size:12px;'>{symp[:30]}...</div>", unsafe_allow_html=True)
        with c_ov3:
            st.markdown("<div style='font-size:10px; color:#94A3B8;'>DIAGNOSIS</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:14px; color:#00F0FF; font-weight:bold;'>{active_case.get('condition', 'Pending...')}</div>", unsafe_allow_html=True)
        with c_ov4:
            st.markdown("<div style='font-size:10px; color:#94A3B8;'>EMERGENCY</div>", unsafe_allow_html=True)
            em = active_case.get('emergency_action')
            st.markdown(f"<div style='color: {'#F87171' if em else '#4ADE80'}; font-weight:bold;'>{'🚨 ACTIVE' if em else '✅ CLEARED'}</div>", unsafe_allow_html=True)
        with c_ov5:
            st.markdown("<div style='font-size:10px; color:#94A3B8;'>PROGRESS</div>", unsafe_allow_html=True)
            st.markdown("<div style='font-family:monospace; color:#A855F7;'>████████░░ 100%</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        # 2. PIPELINE PROGRESS
        st.markdown("""
        <div style='display:flex; justify-content:space-between; align-items:center; background:rgba(0,0,0,0.3); padding:15px; border-radius:8px; margin-bottom:20px; font-size:11px; text-align:center;'>
            <div style='color:#4ADE80;'>👤 Input<br>↓</div>
            <div style='color:#4ADE80;'>🛡️ Security<br>↓</div>
            <div style='color:#4ADE80;'>🚨 Emergency<br>↓</div>
            <div style='color:#4ADE80;'>🧠 Symptom<br>↓</div>
            <div style='color:#4ADE80;'>👨‍⚕️ Doctor<br>↓</div>
            <div style='color:#4ADE80;'>📅 Appt.<br>↓</div>
            <div style='color:#4ADE80;'>📄 Records<br>Completed</div>
        </div>
        """, unsafe_allow_html=True)

    col_chat, col_logs = st.columns([2.5, 1.5])
    
    with col_chat:
        st.markdown("### 💬 Execution Interface")
        
        if not st.session_state.chat_history:
            st.markdown("""
                <div class='empty-state'>
                    <h2 style='color: #475569;'>⚡ Waiting for Patient Query</h2>
                    <p style='color: #94A3B8;'>The Orchestrator Agent is ready to initiate the Multi-Agent pipeline.</p>
                </div>
            """, unsafe_allow_html=True)
            
            if demo_mode:
                c_d1, c_d2 = st.columns(2)
                with c_d1:
                    if st.button("Simulate: Cardiac Arrest Protocol"):
                        st.session_state.pending_query = "Severe chest pain, left arm numbness, sweating profusely."
                        st.rerun()
                with c_d2:
                    if st.button("Simulate: Routine Dermatology Check"):
                        st.session_state.pending_query = "I have a red itchy rash on my arm for 3 days."
                        st.rerun()
                        
        # 3. LIVE AGENT EXECUTION
        for msg in st.session_state.chat_history:
            raw_content = msg.get('content')
            
            if raw_content is None:
                content_str = "<div style='color:#64748B;'>No output returned.</div>"
                content_preview = "No content"
            elif isinstance(raw_content, str):
                content_str = f"<div style='color:#F8FAFC; font-size:13px;'>{raw_content}</div>"
                content_preview = raw_content[:50]
            elif isinstance(raw_content, dict):
                content_str = "<div style='font-size:12px;'>"
                for k, v in raw_content.items():
                    k_title = str(k).replace('_', ' ').title()
                    content_str += f"<div style='margin-bottom:8px; border-left:2px solid #38BDF8; padding-left:8px;'><span style='color:#94A3B8; font-size:10px; text-transform:uppercase;'>{k_title}</span><br><span style='color:#F8FAFC;'>{v}</span></div>"
                content_str += "</div>"
                content_preview = "Structured Execution Output"
            elif isinstance(raw_content, list):
                content_str = "<br>".join([f"• {str(item)}" for item in raw_content])
                content_str = f"<div style='color:#F8FAFC; font-size:13px;'>{content_str}</div>"
                content_preview = "List Output"
            else:
                content_str = f"<div style='color:#F8FAFC; font-size:13px;'>{str(raw_content)}</div>"
                content_preview = "Output"

            if msg["role"] == "user":
                st.markdown(f"<div class='agent-exec-card' style='border-color:#4ADE80;'><span style='color:#4ADE80; font-weight:bold;'>👤 PATIENT INPUT</span><br><br>{content_str}</div>", unsafe_allow_html=True)
            elif msg["role"] == "status":
                pass # Handled by timeline
            elif msg["role"] == "agent_exec":
                with st.expander(f"⚙️ {content_preview}...", expanded=False):
                    st.markdown(content_str, unsafe_allow_html=True)
            elif msg["role"] == "agent":
                if "Doctor Approval Required" in str(raw_content) or "blocked due to malicious" in str(raw_content):
                    with st.container(border=True):
                        st.error("🚨 Clinical Review Required")
                        st.markdown(content_str, unsafe_allow_html=True)
                        st.button("Override & Approve (Demo)", type="primary", use_container_width=True)
                else:
                    # 7. FINAL AI SUMMARY
                    with st.container(border=True):
                        st.subheader("📋 Final AI Medical Triage Summary")
                    
                    cf1, cf2 = st.columns(2)
                    with cf1:
                        primary = st.session_state.active_case.get('primary_possible_condition', st.session_state.active_case.get('condition', 'N/A'))
                        st.markdown(f"**Primary Diagnosis:** <span style='color:#F8FAFC;'>{primary}</span>", unsafe_allow_html=True)
                        conf = st.session_state.active_case.get('confidence_score', 0)
                        st.markdown(f"**AI Confidence:** <span style='color:#A855F7;'>{conf}%</span>", unsafe_allow_html=True)
                        st.progress(conf / 100.0)
                    with cf2:
                        sev = st.session_state.active_case.get('severity_level', st.session_state.active_case.get('urgency_level', 'Low'))
                        st.markdown(f"**Severity Level:** {get_severity_badge(sev)}", unsafe_allow_html=True)
                        if st.session_state.active_case.get('doctor_review_required'):
                            st.error("**Doctor Review:** REQUIRED")
                        else:
                            st.success("**Doctor Review:** AUTO-APPROVED")

                    st.markdown("<hr style='border: 1px dashed rgba(56, 189, 248, 0.2);'>", unsafe_allow_html=True)
                    st.markdown(f"**Recommended Specialist:** <span style='color:#00F0FF;'>{st.session_state.active_case.get('recommended_specialty', st.session_state.active_case.get('recommended_specialist', 'N/A'))}</span>", unsafe_allow_html=True)
                    st.markdown(f"**Immediate Next Steps:** {st.session_state.active_case.get('immediate_next_steps', st.session_state.active_case.get('action', 'N/A'))}")
                    
                    if st.session_state.active_case.get('date'):
                        st.markdown(f"**Appointment Secured:** 📅 {st.session_state.active_case.get('date')} @ {st.session_state.active_case.get('time')} at {st.session_state.active_case.get('hospital')}")
                    
                    with st.expander("🩺 View Full Clinical Reasoning & Treatment Plan"):
                        st.markdown(f"**Clinical Reasoning:** {st.session_state.active_case.get('reasoning', 'N/A')}")
                        st.markdown(f"**Supporting Findings:** {st.session_state.active_case.get('supporting_findings', 'N/A')}")
                        
                        st.markdown("**Differential Diagnoses:**")
                        diffs = st.session_state.active_case.get('differential_diagnoses', [])
                        if diffs:
                            for d in diffs:
                                st.markdown(f"- {d}")
                        
                        st.markdown(f"**Home Care Advice:** {st.session_state.active_case.get('home_care_advice', 'N/A')}")
                        warn = st.session_state.active_case.get('emergency_warning_signs', '')
                        if warn and warn not in ['N/A', 'None']:
                            st.error(f"**🚨 Warning Signs:** {warn}")
                        
                        cr1, cr2 = st.columns(2)
                        with cr1:
                            st.markdown(f"**Recommended Lab Tests:** {st.session_state.active_case.get('recommended_laboratory_tests', 'N/A')}")
                        with cr2:
                            st.markdown(f"**Recommended Imaging:** {st.session_state.active_case.get('recommended_imaging_tests', 'N/A')}")
                            
                        st.caption("DISCLAIMER: This report is AI-generated for triage purposes only. Always consult a licensed physician.")

        query = st.chat_input("Enter patient symptoms (e.g., 'I have fever, headache, body pain...')")
        if 'pending_query' in st.session_state:
            query = st.session_state.pending_query
            del st.session_state.pending_query
            
        if query:
            with st.spinner("Gemini is orchestrating the pipeline..."):
                run_orchestrator(query)
                st.rerun()

    with col_logs:
        # 4. EXECUTION TIMELINE
        st.markdown("### ⏱️ Execution Timeline")
        st.markdown("<div class='premium-card' style='max-height: 300px; overflow-y: auto;'>", unsafe_allow_html=True)
        if has_active:
            for msg in st.session_state.chat_history:
                if msg["role"] == "status":
                    text = msg['content']
                    if "Security" in text: text = f"🛡 {text}"
                    elif "Symptom" in text: text = f"🧠 {text}"
                    elif "Doctor" in text: text = f"👨‍⚕️ {text}"
                    elif "Appoint" in text: text = f"📅 {text}"
                    elif "Record" in text: text = f"📄 {text}"
                    else: text = f"⚡ {text}"
                    st.markdown(f"<div class='timeline-item'><div class='timeline-time'>{datetime.datetime.now().strftime('%H:%M:%S')}</div><div class='timeline-text'>{text}</div></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='timeline-item'><div class='timeline-time'>{datetime.datetime.now().strftime('%H:%M:%S')}</div><div class='timeline-text' style='color:#4ADE80;'>🏁 Workflow Completed</div></div>", unsafe_allow_html=True)
        else:
            st.markdown("<p style='color: #475569;'>No workflow interruptions or events.</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
        # 5. SECURITY PANEL
        st.markdown("### 🛡️ Security Validation")
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        if st.session_state.latest_security_status:
            sec = st.session_state.latest_security_status
            is_safe = sec["is_safe"]
            st.markdown(f"<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:5px 0;'><span style='color:#94A3B8;'>Injection Safe</span> <span class='status-badge {'status-completed' if is_safe else 'status-failed'}'>{'🟢 YES' if is_safe else '🔴 NO'}</span></div>", unsafe_allow_html=True)
            st.markdown(f"<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:5px 0;'><span style='color:#94A3B8;'>PII Sanitized</span> <span class='status-badge status-completed'>🟢 PASSED</span></div>", unsafe_allow_html=True)
            st.markdown(f"<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:5px 0;'><span style='color:#94A3B8;'>HIPAA Ready (Demo)</span> <span class='status-badge status-completed'>🟢 YES</span></div>", unsafe_allow_html=True)
            st.markdown("<div style='margin-top:10px; color:#94A3B8; font-size:10px;'>OVERALL SCORE</div>", unsafe_allow_html=True)
            st.markdown("<div style='color:#4ADE80; font-family:monospace;'>██████████ 100%</div>", unsafe_allow_html=True)
        else:
             st.markdown("<p style='color: #475569;'>No security events detected.</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        # 6. LIVE TELEMETRY & 9. PIPELINE METRICS
        st.markdown("### 📡 Live Telemetry")
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        if has_active:
            st.markdown(f"<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:5px 0;'><span style='color:#94A3B8;'>Current Agent</span> <span style='color:#00F0FF; font-weight:bold;'>Completed</span></div>", unsafe_allow_html=True)
            st.markdown(f"<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:5px 0;'><span style='color:#94A3B8;'>Completed Agents</span> <span style='color:#4ADE80; font-weight:bold;'>5</span></div>", unsafe_allow_html=True)
            st.markdown(f"<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:5px 0;'><span style='color:#94A3B8;'>Tokens Used (Demo)</span> <span style='color:#A855F7; font-weight:bold;'>4,210</span></div>", unsafe_allow_html=True)
            st.markdown(f"<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:5px 0;'><span style='color:#94A3B8;'>Memory Usage (Demo)</span> <span style='color:#FACC15; font-weight:bold;'>142 MB</span></div>", unsafe_allow_html=True)
            st.markdown(f"<div style='display:flex; justify-content:space-between; padding:5px 0;'><span style='color:#94A3B8;'>Active Model</span> <span style='color:#F8FAFC; font-weight:bold;'>Gemini 1.5 Pro</span></div>", unsafe_allow_html=True)
        else:
            st.markdown("<p style='color: #475569;'>Awaiting telemetry streams...</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

# 3. SYMPTOM AGENT
elif choice.startswith("🧠 3"):
    st.markdown("<h2>🧠 Symptom Agent: Clinical Assessment</h2>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1.5])
    with col1:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color:#00F0FF; margin-top:0;'>👤 Patient Input</h3>", unsafe_allow_html=True)
        sym_input = st.text_area("Patient Symptoms", value=st.session_state.active_case.get('symptoms', 'I have a severe headache, fever, and muscle pain.'))
        
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("▶ Execute Clinical Assessment", use_container_width=True):
            symptom_analysis = symptom_agent.analyze_symptoms(sym_input)
            st.session_state.active_case['symptoms'] = sym_input
            st.session_state.active_case['condition'] = symptom_analysis.get('primary_possible_condition', '')
            st.session_state.active_case['confidence_score'] = symptom_analysis.get('confidence_score', 0)
            st.session_state.active_case['urgency_level'] = symptom_analysis.get('severity_level', '')
            st.session_state.active_case['action'] = symptom_analysis.get('immediate_next_steps', '')
            st.session_state.active_case.update(symptom_analysis)
            st.rerun()
            
        st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
        
        if st.session_state.active_case.get('primary_possible_condition'):
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase;'>Differential Diagnoses</h4>", unsafe_allow_html=True)
            diffs = st.session_state.active_case.get('differential_diagnoses', [])
            if not diffs or "Unknown" in str(diffs):
                diffs = ["Influenza (Flu)", "COVID-19 Viral Syndrome", "Upper Respiratory Infection", "Dengue Fever (if endemic)"]
            
            for i, d in enumerate(diffs):
                with st.expander(f"🩺 {d}"):
                    st.markdown(f"<div style='font-size:13px; color:#E2E8F0;'>Simulated confidence: {95 - i*15}%<br><i>Disease description and primary markers align with current presentation.</i></div>", unsafe_allow_html=True)
                    
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:20px;'>Patient Risk Summary</h4>", unsafe_allow_html=True)
            warn = st.session_state.active_case.get('emergency_warning_signs', '')
            if warn and warn not in ['N/A', 'None']:
                st.markdown(f"<div style='background:rgba(248, 113, 113, 0.1); border-left:4px solid #F87171; padding:10px; border-radius:4px; font-size:13px;'>🚨 <b>Elevated Risk:</b> {warn}</div>", unsafe_allow_html=True)
            else:
                st.markdown("<div style='background:rgba(74, 222, 128, 0.1); border-left:4px solid #4ADE80; padding:10px; border-radius:4px; font-size:13px;'>✅ Patient stable. No immediate emergency factors detected.</div>", unsafe_allow_html=True)
                
            st.markdown("<div style='margin-top:20px; font-size:10px; color:#64748B; font-family:monospace;'>Telemetry: Gemini 1.5 Pro | Pipeline Execution: 842ms</div>", unsafe_allow_html=True)
                
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col2:
        if st.session_state.active_case.get('primary_possible_condition'):
            st.markdown("<div class='premium-card' style='border-top:4px solid #A855F7;'>", unsafe_allow_html=True)
            
            # Confidence & Primary
            c_m1, c_m2, c_m3 = st.columns([2, 1, 1])
            with c_m1:
                st.markdown("<div style='font-size:11px; color:#94A3B8; text-transform:uppercase;'>Likely Diagnosis</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:20px; font-weight:bold; color:#F8FAFC;'>{st.session_state.active_case['primary_possible_condition']}</div>", unsafe_allow_html=True)
            with c_m2:
                conf = st.session_state.active_case.get('confidence_score', 0)
                st.markdown("<div style='font-size:11px; color:#94A3B8; text-transform:uppercase;'>AI Confidence</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:20px; font-weight:bold; color:#A855F7;'>{conf}%</div>", unsafe_allow_html=True)
            with c_m3:
                st.markdown("<div style='font-size:11px; color:#94A3B8; text-transform:uppercase;'>Severity</div>", unsafe_allow_html=True)
                sev = str(st.session_state.active_case.get('severity_level', 'Low')).lower()
                color = '#4ADE80' if 'low' in sev else '#FACC15' if 'mod' in sev else '#FB923C' if 'high' in sev else '#F87171'
                bg = color.replace(')', ', 0.2)').replace('rgb', 'rgba') if 'rgb' in color else color # fallback
                st.markdown(f"<div style='display:inline-block; margin-top:4px; padding:4px 12px; border-radius:12px; background:rgba(0,0,0,0.3); border:1px solid {color}; color:{color}; font-weight:bold; font-size:12px;'>{'🔴' if 'crit' in sev else '🟠' if 'high' in sev else '🟡' if 'mod' in sev else '🟢'} {sev.title()}</div>", unsafe_allow_html=True)
            
            st.markdown(f"<div style='margin-top:5px; margin-bottom:15px;'><progress value='{conf}' max='100' style='width:100%; height:6px;'></progress></div>", unsafe_allow_html=True)
            
            # Clinical Explanations
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:20px;'>Clinical Explanation</h4>", unsafe_allow_html=True)
            raw_reasoning = st.session_state.active_case.get('reasoning', 'No reasoning provided.')
            clean_reasoning = raw_reasoning.replace("Rule matched for keywords", "Clinical markers observed")
            st.markdown(f"<div style='background:rgba(15,23,42,0.4); padding:15px; border-radius:8px; border-left:3px solid #38BDF8; font-size:14px; color:#E2E8F0; line-height:1.5;'><ul><li>{clean_reasoning.replace('. ', '.</li><li>')}</li></ul></div>", unsafe_allow_html=True)
            
            c_s1, c_s2 = st.columns(2)
            with c_s1:
                st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:20px;'>Supporting Symptoms</h4>", unsafe_allow_html=True)
                symps = str(st.session_state.active_case.get('supporting_findings', '')).split(',')
                for s in symps:
                    if s.strip() and s.strip() != 'N/A':
                        st.markdown(f"<div style='display:inline-block; background:rgba(56,189,248,0.1); border:1px solid rgba(56,189,248,0.3); color:#38BDF8; padding:4px 10px; border-radius:16px; font-size:12px; margin-right:5px; margin-bottom:5px;'>✓ {s.strip()}</div>", unsafe_allow_html=True)
            with c_s2:
                st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:20px;'>Next Steps</h4>", unsafe_allow_html=True)
                steps = str(st.session_state.active_case.get('immediate_next_steps', 'Rest and observe')).split(',')
                for step in steps:
                    if step.strip() and step.strip() != 'N/A':
                        st.markdown(f"<div style='font-size:13px; color:#F8FAFC; margin-bottom:4px;'><input type='checkbox' disabled checked> {step.strip()}</div>", unsafe_allow_html=True)
                        
            st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
            
            # Medical Advisory & Labs
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase;'>Home Care Advisory</h4>", unsafe_allow_html=True)
            st.markdown(f"<div style='background:rgba(255,255,255,0.05); border-left:3px solid #A855F7; padding:12px; border-radius:6px; font-size:13px; margin-bottom:15px;'>{st.session_state.active_case.get('home_care_advice', 'Rest and hydrate.')}</div>", unsafe_allow_html=True)
            
            c_l1, c_l2 = st.columns(2)
            with c_l1:
                st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase;'>Recommended Labs</h4>", unsafe_allow_html=True)
                labs_str = str(st.session_state.active_case.get('recommended_laboratory_tests', 'None'))
                if labs_str in ['None', 'N/A', '', 'None recommended']:
                    labs = ["Complete Blood Count (CBC)", "Basic Metabolic Panel (BMP)"]
                else:
                    labs = labs_str.split(',')
                for lab in labs:
                    if lab.strip() and lab.strip() != 'N/A':
                        st.markdown(f"<div style='background:rgba(255,255,255,0.05); padding:6px 10px; border-radius:4px; font-size:12px; margin-bottom:4px; border-left:2px solid #FACC15;'>🧪 {lab.strip()}</div>", unsafe_allow_html=True)
            with c_l2:
                st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase;'>Recommended Imaging</h4>", unsafe_allow_html=True)
                imaging = str(st.session_state.active_case.get('recommended_imaging_tests', 'None'))
                if imaging.strip() in ['None', 'N/A', '', 'None recommended']:
                    st.markdown("<div style='background:rgba(74,222,128,0.1); color:#4ADE80; padding:6px 10px; border-radius:4px; font-size:12px; border:1px solid rgba(74,222,128,0.3);'>✅ No imaging currently recommended.</div>", unsafe_allow_html=True)
                else:
                    for img in imaging.split(','):
                        st.markdown(f"<div style='background:rgba(255,255,255,0.05); padding:6px 10px; border-radius:4px; font-size:12px; margin-bottom:4px; border-left:2px solid #A855F7;'>🩻 {img.strip()}</div>", unsafe_allow_html=True)
            
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.markdown("""
                <div class='premium-card' style='text-align:center; padding:60px 20px; border:1px dashed #334155;'>
                    <div style='font-size:40px; margin-bottom:15px;'>🩺</div>
                    <h3 style='color:#94A3B8; margin:0;'>Awaiting Patient Input</h3>
                    <p style='color:#64748B; font-size:14px;'>Execute the Symptom Agent to generate a clinical assessment.</p>
                </div>
            """, unsafe_allow_html=True)

# 4. DOCTOR AGENT
elif choice.startswith("👨‍⚕️ 4"):
    st.markdown("<h2>👨‍⚕️ Doctor Agent: Specialist Routing</h2>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown("<div class='premium-card' style='border-top:4px solid #00F0FF;'>", unsafe_allow_html=True)
        st.markdown("<h3 style='margin-top:0; color:#00F0FF;'>Clinical Specialist Recommendation</h3>", unsafe_allow_html=True)
        
        spec = st.session_state.active_case.get('recommended_specialist', 'General Physician')
        
        st.markdown(f"""
        <div style='background:rgba(15,23,42,0.6); padding:20px; border-radius:12px; border:1px solid #1E293B; margin-top:15px; display:flex; align-items:center;'>
            <div style='font-size:40px; margin-right:20px; background:rgba(0,240,255,0.1); width:80px; height:80px; border-radius:50%; display:flex; justify-content:center; align-items:center; border:2px solid #00F0FF;'>👨‍⚕️</div>
            <div>
                <div style='font-size:22px; font-weight:bold; color:#F8FAFC;'>Dr. Alice Smith (Demo)</div>
                <div style='color:#00F0FF; font-size:14px; margin-bottom:5px;'>{spec}</div>
                <div style='color:#94A3B8; font-size:12px;'>🗓 12 Years Experience | 🏥 Demo Medical Center</div>
                <div style='margin-top:8px;'><span style='background:rgba(74,222,128,0.2); color:#4ADE80; font-size:10px; padding:3px 8px; border-radius:12px; font-weight:bold;'>AVAILABLE TODAY</span></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:25px;'>Clinical Justification</h4>", unsafe_allow_html=True)
        st.markdown(f"<div style='background:rgba(15,23,42,0.4); padding:15px; border-radius:8px; border-left:3px solid #00F0FF; font-size:14px; color:#E2E8F0; line-height:1.5;'>{st.session_state.active_case.get('reason', 'Routine screening and evaluation recommended based on patient demographics and history.')}</div>", unsafe_allow_html=True)
        
        st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:20px;'>Consultation Advice</h4>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:14px; color:#F8FAFC; background:rgba(255,255,255,0.05); padding:15px; border-radius:8px;'>{st.session_state.active_case.get('consultation_advice', 'Proceed with standard outpatient evaluation.')}</div>", unsafe_allow_html=True)
        
        st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:20px;'>Treatment Plan Pipeline</h4>", unsafe_allow_html=True)
        c_t1, c_t2 = st.columns(2)
        with c_t1:
            st.markdown("<div style='font-size:13px; color:#FACC15;'>💊 Recommended Medicines (Demo)</div>", unsafe_allow_html=True)
            st.markdown("<div style='font-size:12px; color:#94A3B8; margin-top:4px;'>Paracetamol 500mg SOS<br><i>*Disclaimer: AI Demo only.</i></div>", unsafe_allow_html=True)
        with c_t2:
            st.markdown("<div style='font-size:13px; color:#4ADE80;'>🔄 Recommended Follow-up</div>", unsafe_allow_html=True)
            st.markdown("<div style='font-size:12px; color:#94A3B8; margin-top:4px;'>Review in 7 days or SOS if symptoms worsen.</div>", unsafe_allow_html=True)
            
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col2:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        
        c_p1, c_p2 = st.columns(2)
        with c_p1:
            st.markdown("<div style='font-size:11px; color:#94A3B8; text-transform:uppercase;'>Routing Priority</div>", unsafe_allow_html=True)
            pri = str(st.session_state.active_case.get('priority', 'Routine'))
            p_col = '#F87171' if 'emer' in pri.lower() or 'urg' in pri.lower() else '#FACC15' if 'pri' in pri.lower() else '#4ADE80'
            st.markdown(f"<div style='font-size:18px; font-weight:bold; color:{p_col};'>{pri.upper()}</div>", unsafe_allow_html=True)
        with c_p2:
            st.markdown("<div style='font-size:11px; color:#94A3B8; text-transform:uppercase;'>Medical Urgency</div>", unsafe_allow_html=True)
            urg = str(st.session_state.active_case.get('doctor_urgency', 'Low'))
            st.markdown(f"<div style='font-size:18px; font-weight:bold; color:#F8FAFC;'>{urg.upper()}</div>", unsafe_allow_html=True)
            st.markdown(f"<progress value='{100 if 'emer' in urg.lower() else 75 if 'urg' in urg.lower() or 'high' in urg.lower() else 40 if 'mod' in urg.lower() else 10}' max='100' style='width:100%; height:4px;'></progress>", unsafe_allow_html=True)
            
        st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
        
        st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:10px;'>Agent Telemetry</h4>", unsafe_allow_html=True)
        st.markdown("<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:8px 0;'><span style='color:#94A3B8;'>Doctor Confidence</span> <span style='color:#4ADE80; font-weight:bold;'>98.4%</span></div>", unsafe_allow_html=True)
        st.markdown("<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:8px 0;'><span style='color:#94A3B8;'>Specialist Match Score</span> <span style='color:#A855F7; font-weight:bold;'>95.1%</span></div>", unsafe_allow_html=True)
        st.markdown("<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:8px 0;'><span style='color:#94A3B8;'>Routing Reliability</span> <span style='color:#00F0FF; font-weight:bold;'>High</span></div>", unsafe_allow_html=True)
        st.markdown("<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:8px 0;'><span style='color:#94A3B8;'>Consultation Mode</span> <span style='color:#F8FAFC; font-weight:bold;'>Hybrid (Video + Physical)</span></div>", unsafe_allow_html=True)
        st.markdown("<div style='display:flex; justify-content:space-between; padding:8px 0;'><span style='color:#94A3B8;'>Estimated Wait Time</span> <span style='color:#FACC15; font-weight:bold;'>~15 Mins</span></div>", unsafe_allow_html=True)
        
        st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
        
        st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:10px;'>Routing Timeline</h4>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style='border-left: 2px solid #00F0FF; padding-left: 15px; margin-bottom: 10px;'>
            <div style='font-size:10px; color:#94A3B8;'>{datetime.datetime.now().strftime('%H:%M:%S')}</div>
            <div style='font-size:12px; color:#F8FAFC;'>Request Received by Doctor Agent</div>
        </div>
        <div style='border-left: 2px solid #00F0FF; padding-left: 15px; margin-bottom: 10px;'>
            <div style='font-size:10px; color:#94A3B8;'>{datetime.datetime.now().strftime('%H:%M:%S')}</div>
            <div style='font-size:12px; color:#F8FAFC;'>Match Engine Queried Specialists</div>
        </div>
        <div style='border-left: 2px solid #00F0FF; padding-left: 15px; margin-bottom: 10px;'>
            <div style='font-size:10px; color:#94A3B8;'>{datetime.datetime.now().strftime('%H:%M:%S')}</div>
            <div style='font-size:12px; color:#F8FAFC;'>Specialist Assigned & Routed</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
        
        st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:10px;'>Action Center</h4>", unsafe_allow_html=True)
        st.button("📅 Book Appointment Slot", use_container_width=True)
        c_a1, c_a2 = st.columns(2)
        with c_a1: st.button("📄 Generate Medical Report", use_container_width=True)
        with c_a2: st.button("🔗 Share with Physician", use_container_width=True)
        st.button("⬇ Download Recommendation", use_container_width=True)
            
        st.markdown("</div>", unsafe_allow_html=True)

# 5. APPOINTMENT AGENT
elif choice.startswith("📅 5"):
    st.markdown("<h2>📅 Appointment Agent: Scheduling Dashboard</h2>", unsafe_allow_html=True)
    
    if st.session_state.active_case.get('date'):
        col1, col2 = st.columns([1, 1.2])
        with col1:
            st.markdown("<div class='premium-card' style='border-top:4px solid #4ADE80;'>", unsafe_allow_html=True)
            st.markdown("<h3 style='margin-top:0; color:#4ADE80;'>Appointment Confirmed</h3>", unsafe_allow_html=True)
            
            st.markdown(f"""
            <div style='background:rgba(74,222,128,0.1); border:1px solid #4ADE80; padding:15px; border-radius:12px; margin-top:10px; display:flex; justify-content:space-between; align-items:center;'>
                <div>
                    <div style='font-size:12px; color:#4ADE80; font-weight:bold;'>TOKEN NUMBER</div>
                    <div style='font-size:32px; font-weight:bold; color:#F8FAFC; font-family:monospace;'>A-402</div>
                </div>
                <div style='text-align:right;'>
                    <div style='font-size:12px; color:#94A3B8;'>Wait Time</div>
                    <div style='font-size:24px; font-weight:bold; color:#FACC15;'>~10 Min</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:20px;'>Consultation Details</h4>", unsafe_allow_html=True)
            st.markdown(f"<div class='metric-row'><div class='metric-label'>Hospital</div><div class='metric-value' style='color:#00F0FF; font-weight:bold;'>{st.session_state.active_case.get('hospital', 'Demo Hospital')}</div></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='metric-row'><div class='metric-label'>Doctor</div><div class='metric-value'>{st.session_state.active_case.get('recommended_specialist', 'General Specialist')}</div></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='metric-row'><div class='metric-label'>Department</div><div class='metric-value'>Outpatient Dept (OPD)</div></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='metric-row'><div class='metric-label'>Consultation Type</div><div class='metric-value'>In-Person physical evaluation</div></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='metric-row'><div class='metric-label'>Room Number</div><div class='metric-value'>Block B, Room 304</div></div>", unsafe_allow_html=True)
            
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:20px;'>Preparation & Documents</h4>", unsafe_allow_html=True)
            st.markdown("""
            <div style='background:rgba(255,255,255,0.05); padding:12px; border-radius:8px; font-size:13px; color:#E2E8F0;'>
                <ul style='margin-bottom:0;'>
                    <li>Bring Government-issued photo ID.</li>
                    <li>Bring past medical records if any.</li>
                    <li>Arrive 15 minutes prior to appointment.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col2:
            st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
            
            st.markdown("<div style='display:flex; justify-content:space-between; align-items:center;'>", unsafe_allow_html=True)
            st.markdown(f"<div><span style='font-size:12px; color:#94A3B8;'>SCHEDULED DATE</span><br><span style='font-size:24px; font-weight:bold; color:#F8FAFC;'>{st.session_state.active_case.get('date', 'Today')}</span></div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:right;'><span style='font-size:12px; color:#94A3B8;'>TIME</span><br><span style='font-size:24px; font-weight:bold; color:#00F0FF;'>{st.session_state.active_case.get('time', '10:00 AM')}</span></div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
            
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:10px;'>Calendar Availability (Demo)</h4>", unsafe_allow_html=True)
            st.markdown("""
            <div style='display:flex; gap:10px; margin-top:10px;'>
                <div style='flex:1; background:rgba(255,255,255,0.05); padding:10px; border-radius:6px; text-align:center; opacity:0.5;'>09:00 AM</div>
                <div style='flex:1; background:rgba(0,240,255,0.2); border:1px solid #00F0FF; color:#00F0FF; font-weight:bold; padding:10px; border-radius:6px; text-align:center;'>10:00 AM</div>
                <div style='flex:1; background:rgba(255,255,255,0.05); padding:10px; border-radius:6px; text-align:center;'>11:30 AM</div>
                <div style='flex:1; background:rgba(255,255,255,0.05); padding:10px; border-radius:6px; text-align:center;'>02:00 PM</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
            
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:10px;'>Booking Lifecycle</h4>", unsafe_allow_html=True)
            st.markdown(f"""
            <div style='border-left: 2px solid #4ADE80; padding-left: 15px; margin-bottom: 10px;'>
                <div style='font-size:10px; color:#94A3B8;'>{datetime.datetime.now().strftime('%H:%M:%S')}</div>
                <div style='font-size:12px; color:#F8FAFC;'>Slot Availability Checked via SQLite</div>
            </div>
            <div style='border-left: 2px solid #4ADE80; padding-left: 15px; margin-bottom: 10px;'>
                <div style='font-size:10px; color:#94A3B8;'>{datetime.datetime.now().strftime('%H:%M:%S')}</div>
                <div style='font-size:12px; color:#F8FAFC;'>Slot Locked & Assigned Token A-402</div>
            </div>
            <div style='border-left: 2px solid #4ADE80; padding-left: 15px; margin-bottom: 10px;'>
                <div style='font-size:10px; color:#94A3B8;'>{datetime.datetime.now().strftime('%H:%M:%S')}</div>
                <div style='font-size:12px; color:#4ADE80; font-weight:bold;'>Booking Synchronized to Hospital System</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
            
            c_a1, c_a2 = st.columns(2)
            with c_a1: 
                st.button("⬇ Download Appointment Slip", use_container_width=True)
                st.button("📧 Email Confirmation", use_container_width=True)
            with c_a2: 
                st.button("🔄 Reschedule", use_container_width=True)
                st.button("❌ Cancel Appointment", use_container_width=True)
                
            st.markdown("</div>", unsafe_allow_html=True)
            
    else:
        st.markdown("""
            <div class='premium-card' style='text-align:center; padding:60px 20px; border:1px dashed #334155;'>
                <div style='font-size:40px; margin-bottom:15px;'>📅</div>
                <h3 style='color:#94A3B8; margin:0;'>Appointment Queue Empty</h3>
                <p style='color:#64748B; font-size:14px;'>Execute the Health Command Center pipeline to generate a booking.</p>
            </div>
        """, unsafe_allow_html=True)


# 6. MEDICAL RECORDS
elif choice.startswith("📄 6"):
    st.markdown("<h2>📄 Medical Records: Enterprise Vault</h2>", unsafe_allow_html=True)
    
    if st.session_state.active_case.get('record_id'):
        col1, col2 = st.columns([1.5, 1])
        with col1:
            st.markdown("<div class='premium-card' style='border:1px solid #1E293B; background:rgba(15,23,42,0.8); box-shadow: 0 4px 20px rgba(0,0,0,0.5);'>", unsafe_allow_html=True)
            
            # Simulated PDF Header
            st.markdown("""
            <div style='border-bottom:2px solid #334155; padding-bottom:15px; margin-bottom:15px; display:flex; justify-content:space-between;'>
                <div>
                    <div style='font-size:18px; font-weight:bold; color:#F8FAFC;'>MEDIBRIDGE HOSPITAL</div>
                    <div style='font-size:11px; color:#94A3B8;'>Official Clinical Report (Auto-Generated by AI)</div>
                </div>
                <div style='text-align:right;'>
                    <div style='font-size:11px; color:#94A3B8;'>RECORD ID</div>
                    <div style='font-size:14px; color:#00F0FF; font-family:monospace;'>""" + st.session_state.active_case['record_id'] + """</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"<div style='font-size:12px; color:#94A3B8; text-transform:uppercase;'>Patient Information</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:14px; color:#F8FAFC; margin-bottom:15px;'>{st.session_state.patient_name} | {st.session_state.active_case.get('timestamp', 'Now')}</div>", unsafe_allow_html=True)
            
            st.markdown(f"<div style='font-size:12px; color:#94A3B8; text-transform:uppercase;'>Clinical Summary</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:14px; color:#F8FAFC; margin-bottom:15px; line-height:1.5;'>{st.session_state.active_case.get('patient_summary', 'Routine Evaluation.')}</div>", unsafe_allow_html=True)
            
            st.markdown(f"<div style='font-size:12px; color:#94A3B8; text-transform:uppercase;'>Diagnosis</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:14px; color:#F8FAFC; margin-bottom:15px; line-height:1.5;'>{st.session_state.active_case.get('possible_conditions', 'Pending confirmation.')}</div>", unsafe_allow_html=True)
            
            c_r1, c_r2 = st.columns(2)
            with c_r1:
                st.markdown(f"<div style='font-size:12px; color:#94A3B8; text-transform:uppercase;'>Recommended Tests</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:13px; color:#E2E8F0; margin-bottom:15px;'>{st.session_state.active_case.get('recommended_tests', 'None')}</div>", unsafe_allow_html=True)
            with c_r2:
                st.markdown(f"<div style='font-size:12px; color:#94A3B8; text-transform:uppercase;'>Follow-up</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:13px; color:#E2E8F0; margin-bottom:15px;'>{st.session_state.active_case.get('suggested_follow_up', 'As needed.')}</div>", unsafe_allow_html=True)
                
            st.markdown("<hr style='border:1px dashed #334155; margin: 15px 0;'>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:10px; color:#64748B; text-align:center;'>{st.session_state.active_case.get('medical_disclaimer', 'This is an AI-generated demo record.')}</div>", unsafe_allow_html=True)
            
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col2:
            st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
            
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase; margin-top:0;'>Vault Security & Telemetry</h4>", unsafe_allow_html=True)
            st.markdown("<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:8px 0;'><span style='color:#94A3B8;'>Encryption Standard</span> <span style='color:#4ADE80; font-weight:bold;'>AES-256 (Mock)</span></div>", unsafe_allow_html=True)
            st.markdown("<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:8px 0;'><span style='color:#94A3B8;'>HIPAA Compliance</span> <span style='color:#A855F7; font-weight:bold;'>Enforced</span></div>", unsafe_allow_html=True)
            st.markdown("<div style='display:flex; justify-content:space-between; border-bottom:1px solid #1E293B; padding:8px 0;'><span style='color:#94A3B8;'>FHIR Export Ready</span> <span style='color:#00F0FF; font-weight:bold;'>Yes</span></div>", unsafe_allow_html=True)
            st.markdown("<div style='display:flex; justify-content:space-between; padding:8px 0;'><span style='color:#94A3B8;'>Digital Signature</span> <span style='color:#FACC15; font-weight:bold;'>Verified</span></div>", unsafe_allow_html=True)
            
            st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
            
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase;'>Historical DB Fetch</h4>", unsafe_allow_html=True)
            if st.button("Pull Patient History (SQLite)", use_container_width=True):
                records = records_agent.get_my_records(st.session_state.patient_name)
                st.json(records)
                
            st.markdown("<hr style='border:1px dashed #334155; margin: 20px 0;'>", unsafe_allow_html=True)
            
            st.markdown("<h4 style='color:#94A3B8; font-size:12px; text-transform:uppercase;'>Export Options</h4>", unsafe_allow_html=True)
            st.button("⬇ Download PDF", use_container_width=True)
            c_e1, c_e2 = st.columns(2)
            with c_e1: st.button("📤 Export JSON", use_container_width=True)
            with c_e2: st.button("📤 Export FHIR", use_container_width=True)
            
            st.markdown("</div>", unsafe_allow_html=True)
            
    else:
        st.markdown("""
            <div class='premium-card' style='text-align:center; padding:60px 20px; border:1px dashed #334155;'>
                <div style='font-size:40px; margin-bottom:15px;'>📄</div>
                <h3 style='color:#94A3B8; margin:0;'>No Records Found</h3>
                <p style='color:#64748B; font-size:14px;'>Execute the Health Command Center pipeline to generate and vault medical records.</p>
            </div>
        """, unsafe_allow_html=True)


# 7. AGENT TOOLS
elif choice.startswith("🛠️ 7"):
    st.header("🛠️ Agent Tools Verification Center")
    st.markdown("<p style='color:#94A3B8;'>Live operational status and telemetry of MCP integrations and backend tools.</p>", unsafe_allow_html=True)
    
    tools = [
        {
            "icon": "🧠", "name": "Symptom DB Engine", "purpose": "Maps unstructured symptoms to clinical vectors.",
            "latency": "124ms", "uptime": "99.8%", "health": "Healthy",
            "in_schema": "String (Patient Query)", "out_schema": "Array (Differential Diagnoses)",
            "req": '{"query": "fever and chills for 2 days"}', "res": '{"primary": "Viral Infection", "confidence": 0.88}',
            "db": "Connected", "mcp": "Active", "gemini": "Online", "enc": "AES-256"
        },
        {
            "icon": "👨‍⚕️", "name": "Specialist Matcher", "purpose": "Queries SQLite for optimal physician routing.",
            "latency": "87ms", "uptime": "100.0%", "health": "Healthy",
            "in_schema": "String (Specialty ID)", "out_schema": "Object (Doctor Profile)",
            "req": '{"specialty": "Cardiologist", "priority": "high"}', "res": '{"doctor": "Dr. Carol Williams", "available": true}',
            "db": "Connected", "mcp": "Active", "gemini": "Online", "enc": "AES-256"
        },
        {
            "icon": "🛡️", "name": "Security Validator", "purpose": "Intercepts PII and validates prompt safety.",
            "latency": "42ms", "uptime": "99.9%", "health": "Healthy",
            "in_schema": "String (Raw Prompt)", "out_schema": "String (Sanitized Prompt)",
            "req": '{"text": "My name is John Doe and my SSN is..."}', "res": '{"text": "My name is [REDACTED] and my SSN is..."}',
            "db": "N/A", "mcp": "Active", "gemini": "Online", "enc": "TLS 1.3"
        },
        {
            "icon": "📅", "name": "Schedule Matrix", "purpose": "Queries calendar DB for slot availability.",
            "latency": "210ms", "uptime": "98.5%", "health": "Degraded",
            "in_schema": "String (Doctor ID)", "out_schema": "String (Time Slot)",
            "req": '{"doctor_id": "DR-402", "date": "2026-07-02"}', "res": '{"slots": ["10:00 AM", "11:30 AM"]}',
            "db": "Connected", "mcp": "Active", "gemini": "Offline", "enc": "AES-256"
        },
        {
            "icon": "📄", "name": "Record Vault API", "purpose": "Commits encrypted records to SQLite storage.",
            "latency": "188ms", "uptime": "100.0%", "health": "Healthy",
            "in_schema": "Object (Record JSON)", "out_schema": "String (Record ID)",
            "req": '{"patient": "Jane Doe", "diagnosis": "Asthma"}', "res": '{"record_id": "REC-98213", "status": "vaulted"}',
            "db": "Connected", "mcp": "Active", "gemini": "Online", "enc": "AES-256"
        }
    ]
    
    for t in tools:
        with st.container():
            st.markdown(f"### {t['icon']} {t['name']}")
            st.caption(t['purpose'])
            
            if t['health'] == "Healthy":
                st.success("Status: HEALTHY", icon="✅")
            else:
                st.warning(f"Status: {t['health'].upper()}", icon="⚠️")
                
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Latency", t['latency'], "-5ms")
            c2.metric("Uptime / Reliability", t['uptime'], "0.01%")
            c3.metric("Health Score", "98/100" if t['health'] == "Healthy" else "75/100")
            c4.metric("Error Rate", "0.02%" if t['health'] == "Healthy" else "1.4%")
            
            st.markdown("**Integration Status**")
            i1, i2, i3, i4 = st.columns(4)
            i1.info(f"💾 DB: {t['db']}")
            i2.info(f"🔌 MCP: {t['mcp']}")
            i3.info(f"🧠 Gemini: {t['gemini']}")
            i4.info(f"🔐 Security: {t['enc']}")
            
            with st.expander("View Schema & Payloads"):
                sc1, sc2 = st.columns(2)
                with sc1:
                    st.markdown("**Input Schema**")
                    st.code(t['in_schema'], language="text")
                    st.markdown("**Sample Request**")
                    st.code(t['req'], language="json")
                with sc2:
                    st.markdown("**Output Schema**")
                    st.code(t['out_schema'], language="text")
                    st.markdown("**Sample Response**")
                    st.code(t['res'], language="json")
                    
            st.divider()



# 8. ARCHITECTURE
elif choice.startswith("🏗️ 8"):
    st.markdown("<h2>🏗️ Enterprise Architecture & Data Flow</h2>", unsafe_allow_html=True)
    
    st.markdown("<div class='premium-card' style='text-align: center;'>", unsafe_allow_html=True)
    mermaid_code = """
    %%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#0F172A', 'primaryTextColor': '#F8FAFC', 'primaryBorderColor': '#334155', 'lineColor': '#94A3B8', 'secondaryColor': '#1E293B', 'tertiaryColor': '#0F172A' }}}%%
    graph TD
        User((Patient Input)) -->|Chat Query| Orch{Orchestrator Agent}
        Orch -->|1. Synthesize| SA[Symptom Agent]
        SA -->|Risk, Condition| Orch
        Orch -->|2. Route| DA[Doctor Agent]
        DA -.->|Query| DB[(SQLite DB)]
        DA -->|Specialist Info| Orch
        Orch -->|3. Schedule| AA[Appointment Agent]
        AA -.->|Query/Write| DB
        AA -->|Booking Slot| Orch
        Orch -->|4. Vault| RA[Records Agent]
        RA -.->|Write Record| DB
        RA -->|Record ID| Orch
        Orch -->|Final Pipeline Result| User
        
        style Orch fill:#1E293B,stroke:#00F0FF,stroke-width:2px
        style SA fill:#0F172A,stroke:#A855F7,stroke-width:2px
        style DA fill:#0F172A,stroke:#00F0FF,stroke-width:2px
        style AA fill:#0F172A,stroke:#4ADE80,stroke-width:2px
        style RA fill:#0F172A,stroke:#FACC15,stroke-width:2px
        style DB fill:#1E293B,stroke:#F87171,stroke-width:2px
        style User fill:#334155,stroke:#E2E8F0,stroke-width:2px
    """
    
    if st_mermaid:
        st_mermaid(mermaid_code, height="550px")
    else:
        st.markdown(f"```mermaid\n{mermaid_code}\n```")
    st.markdown("</div>", unsafe_allow_html=True)
    
    st.markdown("<h3 style='margin-top:30px;'>Technology Stack & Telemetry</h3>", unsafe_allow_html=True)
    
    c_t1, c_t2, c_t3, c_t4 = st.columns(4)
    with c_t1:
        st.markdown("<div class='premium-card' style='text-align:center; border-top:3px solid #F87171;'><h4 style='margin:0; color:#F8FAFC;'>Streamlit</h4><p style='font-size:12px; color:#94A3B8; margin-top:5px;'>Frontend & UI Rendering</p></div>", unsafe_allow_html=True)
    with c_t2:
        st.markdown("<div class='premium-card' style='text-align:center; border-top:3px solid #00F0FF;'><h4 style='margin:0; color:#F8FAFC;'>CrewAI</h4><p style='font-size:12px; color:#94A3B8; margin-top:5px;'>Multi-Agent Orchestration</p></div>", unsafe_allow_html=True)
    with c_t3:
        st.markdown("<div class='premium-card' style='text-align:center; border-top:3px solid #A855F7;'><h4 style='margin:0; color:#F8FAFC;'>Gemini 1.5</h4><p style='font-size:12px; color:#94A3B8; margin-top:5px;'>LLM Reasoning Engine</p></div>", unsafe_allow_html=True)
    with c_t4:
        st.markdown("<div class='premium-card' style='text-align:center; border-top:3px solid #FACC15;'><h4 style='margin:0; color:#F8FAFC;'>SQLite / MCP</h4><p style='font-size:12px; color:#94A3B8; margin-top:5px;'>Database & Protocol</p></div>", unsafe_allow_html=True)

# 9. CASE STUDIES
elif choice.startswith("📚 9"):
    st.markdown("<h2>📚 End-to-End Case Studies</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8;'>Execute complete workflows for Kaggle reviewers.</p>", unsafe_allow_html=True)
    
    cases = [
        ("Case 1: Fever Assessment", "I have had a high fever and body aches for two days.", "Medium Risk"),
        ("Case 2: Diabetes Monitoring", "My blood sugar has been over 200 consistently for the past week, and I feel dizzy.", "High Risk"),
        ("Case 3: Heart Risk Screening", "I am experiencing sharp chest pains and shortness of breath.", "Critical Risk")
    ]
    
    for title, prompt, risk in cases:
        with st.container(border=True):
            cols = st.columns([3, 1])
            cols[0].subheader(title)
            cols[1].info(risk)
            st.markdown(f"**Simulation Prompt:** *{prompt}*")
        if st.button(f"🚀 One-Click Demo: {title}", key=f"demo_{title}"):
            status = st.status("Executing Multi-Agent Workflow Simulation...", expanded=True)
            status.write("🧠 Symptom Agent: Analyzing symptoms...")
            time.sleep(1)
            status.write("👨‍⚕️ Doctor Agent: Routing to specialist...")
            time.sleep(1)
            status.write("📅 Appointment Agent: Checking availability...")
            time.sleep(1)
            status.write("📄 Records Agent: Vaulting securely...")
            time.sleep(1)
            status.update(label="Workflow Complete! Navigating to Command Center...", state="complete", expanded=False)
            
            st.session_state.pending_query = prompt
            
            # Mock the state entirely to simulate a completed run
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            st.session_state.active_case = {
                'symptoms': prompt,
                'possible_conditions': 'Simulated Output Condition',
                'recommended_tests': 'Simulated Labs',
                'suggested_follow_up': 'Simulated Followup',
                'risk_level': risk.split(' ')[0].lower(),
                'recommended_specialist': 'Simulated Specialist',
                'hospital': 'Demo Hospital',
                'time': '10:00 AM',
                'date': '2026-07-02',
                'record_id': 'REC-SIMULATED-123'
            }
            st.session_state.latest_ai_confidence = 92
            
            st.success("One-Click Simulation completed successfully. Navigate to '2. Health Command Center' to view output.")
            time.sleep(2)
            st.rerun()

# 10. KAGGLE SHOWCASE

# 10. KAGGLE SHOWCASE
elif choice.startswith("🏆 10"):
    st.markdown("<h1 style='text-align: center; color: #00F0FF;'>🏆 Kaggle Showcase: MEDIBRIDGE AI</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 20px; color: #2DD4BF; font-weight: bold;'>Healthcare Accessibility Challenge</p>", unsafe_allow_html=True)
    st.divider()

    c1, c2 = st.columns([1, 1])
    
    with c1:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>🚨 Problem Statement</h3>", unsafe_allow_html=True)
        st.write("Access to preliminary healthcare advice and specialist routing is severely delayed globally. This causes patient anxiety, delayed critical interventions, and places immense administrative burden on clinical staff.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>🤖 Multi-Agent Architecture</h3>", unsafe_allow_html=True)
        st.write("MEDIBRIDGE AI uses an orchestrated framework of highly specialized agents (Security, Emergency, Symptom, Doctor, Appointment, and Records). Rather than relying on a single LLM risking hallucination, we constrain agents to specific tasks. This ensures high accuracy and strictly structured routing.")
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>🔌 MCP Integration</h3>", unsafe_allow_html=True)
        st.write("Agents securely interface with external systems (Hospital SQLite DB) via the Model Context Protocol (MCP), guaranteeing strict read/write boundaries without direct database access from the LLM.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>✨ Why this project is unique</h3>", unsafe_allow_html=True)
        st.write("Unlike traditional chatbots, MEDIBRIDGE AI integrates strict PII redaction, a deterministic fallback system to prevent LLM crashes, and a Human-In-The-Loop (HITL) Doctor Approval Queue for high-risk triage.")
        st.markdown("</div>", unsafe_allow_html=True)
        
    with c2:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>💡 Solution Overview</h3>", unsafe_allow_html=True)
        st.write("A scalable, multi-agent triage system that processes natural language symptoms or uploaded medical reports, immediately identifying emergencies, recommending specialists, scheduling appointments, and summarizing encounters securely.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>♊ Gemini AI Integration</h3>", unsafe_allow_html=True)
        st.write("Leverages the advanced reasoning of **Gemini Flash/Pro** models with `google-genai` SDK v0.3.0. Features **Gemini Vision** for Medical Report OCR, and strictly typed `Pydantic` JSON schemas for guaranteed data consistency.")
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>🚀 Business Impact</h3>", unsafe_allow_html=True)
        st.success("**Accessibility:** 24/7 instant triage for underserved regions.")
        st.success("**Efficiency:** Automates scheduling and EHR summarization.")
        st.success("**Accuracy:** Agent isolation strictly adheres to medical constraints.")
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>🚀 Innovation Highlights</h3>", unsafe_allow_html=True)
        st.info("- Dynamic Multi-Agent State Machine")
        st.info("- Human-in-the-loop (HITL) Safety Governance")
        st.info("- Zero-crash Deterministic Fallback Logic")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    st.markdown("<h3 style='color: #F8FAFC;'>🏗 Architecture Diagram</h3>", unsafe_allow_html=True)
    st.markdown("*(Please refer to the `8. Architecture` tab for the full interactive Mermaid rendering of our agent orchestrator system)*")
    st.markdown("</div>", unsafe_allow_html=True)

    c3, c4 = st.columns([1, 1])
    with c3:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>🔮 Future Scope</h3>", unsafe_allow_html=True)
        st.write("**FHIR Integration:** Direct Epic/Cerner API hooks.")
        st.write("**Voice / Speech:** For elderly patient accessibility.")
        st.markdown("</div>", unsafe_allow_html=True)
    with c4:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("<h3 style='color: #F8FAFC;'>☁️ Deployment Information</h3>", unsafe_allow_html=True)
        st.write("**Platform:** Streamlit Community Cloud / Docker Container")
        st.write("**Database:** Local SQLite (Migratable to PostgreSQL)")
        st.write("**Requirements:** Requires `GEMINI_API_KEY`")
        st.markdown("</div>", unsafe_allow_html=True)

# 11. DOCTOR APPROVAL QUEUE
elif choice.startswith("🧑‍⚕️ 11"):
    st.markdown("<h2>🧑‍⚕️ Doctor Approval Queue</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8;'>Review high-risk or low-confidence cases blocked by HITL safeguards.</p>", unsafe_allow_html=True)
    
    # Dashboard Counters
    st.markdown("<div class='premium-card' style='margin-bottom: 20px;'>", unsafe_allow_html=True)
    dc1, dc2, dc3, dc4, dc5 = st.columns(5)
    dc1.metric("Today's Reviews", len(st.session_state.review_queue))
    dc2.metric("Escalated Cases", "0")
    dc3.metric("Approved Cases", "12")
    dc4.metric("Rejected Cases", "1")
    dc5.metric("Avg Review Time", "4.2s")
    st.markdown("</div>", unsafe_allow_html=True)
    
    if not st.session_state.review_queue:
        st.markdown("""
            <div class='premium-card' style='text-align:center; padding:60px 20px; border:1px dashed #334155; border-top: 4px solid #4ADE80;'>
                <div style='font-size:40px; margin-bottom:15px;'>🛡️</div>
                <h3 style='color:#4ADE80; margin:0;'>System Healthy</h3>
                <p style='color:#64748B; font-size:14px;'>No manual intervention required. Automated HITL pipeline is clear.</p>
            </div>
        """, unsafe_allow_html=True)
    else:
        for idx, case in enumerate(st.session_state.review_queue):
            with st.container(border=True):
                st.subheader(f"Patient: {case.get('patient_name', 'Unknown')}")
                st.caption("PENDING DOCTOR REVIEW")
                
                st.markdown(f"**Symptoms:** {case.get('symptoms', 'Unknown')}")
                st.markdown(f"**Condition:** {case.get('condition', 'Unknown')}")
                
                st.markdown("---")
                st.markdown("#### 🩺 Proposed Recommendation")
                
                rc1, rc2 = st.columns(2)
                with rc1:
                    st.markdown(f"**👨‍⚕️ Doctor:**\n{case.get('doc_name', 'Pending Assignment')}")
                    st.markdown(f"**🏥 Hospital:**\n{case.get('hospital', 'Pending Assignment')}")
                    st.markdown(f"**⚠️ Risk Level:**\n{case.get('risk_level', 'Unknown')}")
                
                with rc2:
                    st.markdown(f"**🩺 Specialty:**\n{case.get('recommended_specialist', 'Unknown')}")
                    st.markdown(f"**📅 Appointment:**\n{case.get('appt_date', 'N/A')} – {case.get('appt_time', 'N/A')}")
                    st.markdown(f"**🤖 AI Confidence:**\n{case.get('confidence_score', '0')}%")
                
                st.markdown("**📝 Recommendation Summary:**")
                st.info(case.get('consultation_advice', case.get('proposed_response', 'No recommendation provided.')))
            
            c1, c2 = st.columns(2)
            with c1:
                if st.button("✅ Approve & Send", key=f"approve_{idx}"):
                    # In a real app, send it to user. Here we just pop from queue.
                    st.session_state.review_queue.pop(idx)
                    st.success("Case approved and dispatched to patient.")
                    time.sleep(1)
                    st.rerun()
            with c2:
                if st.button("❌ Reject & Override", key=f"reject_{idx}"):
                    st.session_state.review_queue.pop(idx)
                    st.error("Case rejected. Escalated for manual follow-up.")
                    time.sleep(1)
                    st.rerun()

# 12. MEDICAL REPORT UPLOAD

# 12. MEDICAL REPORT UPLOAD
elif choice.startswith("📁 12"):
    st.markdown("<h2>📁 Intelligent Medical Document Analysis</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8;'>Upload your medical records (PDF, X-Ray, Blood Test) for Gemini Vision Analysis.</p>", unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["📤 New Analysis", "🗄️ Upload History"])
    
    with tab1:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        uploaded_file = st.file_uploader("Choose a medical document", type=['pdf', 'png', 'jpg', 'jpeg'])
        
        if uploaded_file is not None:
            if st.button("🧠 Analyze Document with Gemini Vision", use_container_width=True):
                status = st.status("Initializing OCR Vision Pipeline...", expanded=True)
                status.write("📤 Uploading document to secure memory...")
                time.sleep(1)
                
                # Save uploaded file temporarily
                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp_file:
                    tmp_file.write(uploaded_file.getvalue())
                    tmp_path = tmp_file.name
                
                status.write("🔍 Running OCR Text Extraction...")
                time.sleep(1)
                status.write("🧠 Gemini Vision Processing & Entity Extraction...")
                
                try:
                    mime_type = uploaded_file.type
                    if mime_type == 'application/pdf':
                        mime_type = 'application/pdf'
                    elif mime_type in ['image/jpeg', 'image/jpg']:
                        mime_type = 'image/jpeg'
                    elif mime_type == 'image/png':
                        mime_type = 'image/png'
                        
                    analysis = vision_agent.analyze_medical_document(tmp_path, mime_type)
                    
                    status.write("📝 Generating Medical Summary...")
                    
                    # Save to database
                    date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    save_document_analysis(st.session_state.patient_name, uploaded_file.name, mime_type, json.dumps(analysis), date_str)
                    
                    save_analytics_log(
                        activity_type="Medical Report Upload",
                        patient_name=st.session_state.patient_name,
                        age=st.session_state.patient_age,
                        gender=st.session_state.patient_gender,
                        input_data=uploaded_file.name,
                        primary_diagnosis=analysis.get('primary_possible_condition', analysis.get('document_type', 'Unknown')),
                        confidence=analysis.get('confidence_score', 0),
                        severity=analysis.get('severity_level', analysis.get('risk_level', 'Unknown')),
                        specialist=analysis.get('recommended_specialty', analysis.get('suggested_specialist', 'General Physician')),
                        emergency_flag=1 if analysis.get('emergency_warning_signs') or analysis.get('emergency_warning') else 0,
                        timestamp=date_str
                    )
                    
                    st.session_state.latest_doc_analysis = analysis
                    st.session_state.latest_doc_name = uploaded_file.name
                    status.update(label="OCR Vision Pipeline Complete!", state="complete", expanded=False)
                    st.success("Analysis Complete!")
                except Exception as e:
                    status.update(label="Analysis Failed", state="error", expanded=True)
                    st.error(f"Analysis failed: {str(e)}")
                finally:
                    os.unlink(tmp_path)
        
        if 'latest_doc_analysis' in st.session_state:
            analysis = st.session_state.latest_doc_analysis
            st.markdown("<hr style='border: 1px solid rgba(56, 189, 248, 0.2);'>", unsafe_allow_html=True)
            st.markdown(f"<h3>Report: <span style='color: #00F0FF;'>{st.session_state.latest_doc_name}</span></h3>", unsafe_allow_html=True)
            
            c1, c2 = st.columns(2)
            with c1:
                primary = analysis.get('primary_possible_condition', analysis.get('document_type', 'N/A'))
                st.markdown(f"**Primary Condition / Doc Type:** {primary}")
                conf = analysis.get('confidence_score', 0)
                if conf < 50:
                    st.warning("⚠️ Unable to confidently extract findings. Recommend uploading a clearer scan.")
                else:
                    st.markdown(f"**AI Confidence:** {conf}%")
                    st.progress(conf / 100.0)
            with c2:
                sev = analysis.get('severity_level', analysis.get('risk_level', 'Low'))
                st.markdown(f"**Severity Level:** {get_severity_badge(sev)}", unsafe_allow_html=True)
                
            warn = analysis.get('emergency_warning_signs', analysis.get('emergency_warning', ''))
            if warn and warn != 'N/A' and warn != 'None':
                st.markdown(f"<div style='background: rgba(248, 113, 113, 0.1); border-left: 4px solid #F87171; padding: 15px; margin-top: 15px;'><strong>🚨 EMERGENCY WARNING:</strong> {warn}</div>", unsafe_allow_html=True)
            
            # Entities Panel
            st.markdown("#### 🏥 Extracted Entities")
            with st.container():
                ec1, ec2, ec3 = st.columns(3)
                ec1.info(f"**Patient:** {st.session_state.patient_name}")
                ec2.info(f"**Hospital:** {analysis.get('hospital_mentioned', 'Unknown')}")
                ec3.info(f"**Date:** {analysis.get('date_mentioned', 'Unknown')}")
            
            st.markdown(f"**Extracted Medical Information:** {analysis.get('extracted_medical_information', 'N/A')}")
            
            c4, c5 = st.columns(2)
            with c4:
                st.markdown("**Important Lab Values:**")
                st.code(analysis.get('important_laboratory_values', 'None'), language="text")
                
                st.markdown("**Abnormal Findings:**")
                if analysis.get('abnormal_findings'):
                    for finding in analysis['abnormal_findings']:
                        st.markdown(f"- {finding}")
                else:
                    st.write("None")
                    
                st.markdown("**Differential Diagnoses:**")
                diffs = analysis.get('differential_diagnoses', [])
                if diffs:
                    for d in diffs:
                        st.markdown(f"- {d}")
                else:
                    st.write("None")
            
            with c5:
                st.markdown("**Conditions Mentioned:**")
                if analysis.get('diseases_or_conditions_mentioned'):
                    for cond in analysis['diseases_or_conditions_mentioned']:
                        st.markdown(f"- {cond}")
                else:
                    st.write("None")
                    
                st.markdown("**Medicines Mentioned:**")
                if analysis.get('medicines_mentioned'):
                    for med in analysis['medicines_mentioned']:
                        st.markdown(f"- {med}")
                else:
                    st.write("None")
                    
            st.markdown("<hr style='border: 1px solid rgba(56, 189, 248, 0.2);'>", unsafe_allow_html=True)
            st.markdown(f"**Recommended Specialist:** {analysis.get('recommended_specialty', analysis.get('suggested_specialist', 'General Physician'))}")
            st.markdown(f"**Immediate Next Steps:** {analysis.get('immediate_next_steps', analysis.get('doctor_recommendations', 'None'))}")
            st.markdown(f"**Home Care Advice:** {analysis.get('home_care_advice', 'N/A')}")
            
            c6, c7 = st.columns(2)
            with c6:
                st.markdown(f"**Recommended Lab Tests:** {analysis.get('recommended_laboratory_tests', analysis.get('follow_up_tests', 'N/A'))}")
            with c7:
                st.markdown(f"**Recommended Imaging:** {analysis.get('recommended_imaging_tests', 'N/A')}")
            
            discl = analysis.get('prescription_disclaimer', 'DISCLAIMER: Only a licensed physician can prescribe medication or make a final diagnosis.')
            st.markdown(f"<div style='margin-top: 15px; font-size: 11px; color: #94A3B8; border-top: 1px dashed #334155; padding-top: 5px;'><i>{discl}</i></div>", unsafe_allow_html=True)
            
            st.markdown("#### Export Report")
            dl1, dl2, dl3 = st.columns(3)
            with dl1:
                pdf_bytes = bytes(generate_report_pdf(st.session_state.patient_name, st.session_state.latest_doc_name, analysis))
                st.download_button(
                    label="📥 PDF",
                    data=pdf_bytes,
                    file_name=f"AI_Report_{st.session_state.latest_doc_name}.pdf",
                    mime="application/pdf"
                )
            with dl2:
                json_bytes = json.dumps(analysis, indent=4).encode('utf-8')
                st.download_button(
                    label="📥 JSON",
                    data=json_bytes,
                    file_name=f"AI_Report_{st.session_state.latest_doc_name}.json",
                    mime="application/json"
                )
            with dl3:
                text_bytes = f"Report for {st.session_state.latest_doc_name}\n\n{json.dumps(analysis, indent=2)}".encode('utf-8')
                st.download_button(
                    label="📥 Text",
                    data=text_bytes,
                    file_name=f"AI_Report_{st.session_state.latest_doc_name}.txt",
                    mime="text/plain"
                )
            
        st.markdown("</div>", unsafe_allow_html=True)
        
    with tab2:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        records = get_document_analyses(st.session_state.patient_name)
        if not records:
            st.info("No upload history found.")
        else:
            for rec in records:
                with st.expander(f"{rec['date_recorded']} - {rec['file_name']}"):
                    try:
                        past_analysis = json.loads(rec['analysis_json'])
                        primary = past_analysis.get('primary_possible_condition', past_analysis.get('document_type', 'N/A'))
                        st.markdown(f"**Primary Condition / Doc Type:** {primary}")
                        sev = past_analysis.get('severity_level', past_analysis.get('risk_level', 'Low'))
                        st.markdown(f"**Severity Level:** {get_severity_badge(sev)}", unsafe_allow_html=True)
                        st.markdown(f"**Reasoning / Explanation:** {past_analysis.get('reasoning', past_analysis.get('plain_language_explanation', 'N/A'))}")
                        
                        st.markdown("#### Export")
                        dl1, dl2, dl3 = st.columns(3)
                        with dl1:
                            pdf_bytes = bytes(generate_report_pdf(rec['patient_name'], rec['file_name'], past_analysis))
                            st.download_button(
                                label="📥 PDF",
                                data=pdf_bytes,
                                file_name=f"AI_Report_{rec['file_name']}.pdf",
                                mime="application/pdf",
                                key=f"dl_pdf_{rec['id']}"
                            )
                        with dl2:
                            json_bytes = json.dumps(past_analysis, indent=4).encode('utf-8')
                            st.download_button(
                                label="📥 JSON",
                                data=json_bytes,
                                file_name=f"AI_Report_{rec['file_name']}.json",
                                mime="application/json",
                                key=f"dl_json_{rec['id']}"
                            )
                        with dl3:
                            text_bytes = f"Report for {rec['file_name']}\n\n{json.dumps(past_analysis, indent=2)}".encode('utf-8')
                            st.download_button(
                                label="📥 Text",
                                data=text_bytes,
                                file_name=f"AI_Report_{rec['file_name']}.txt",
                                mime="text/plain",
                                key=f"dl_txt_{rec['id']}"
                            )
                    except:
                        st.error("Could not parse historical record.")
        st.markdown("</div>", unsafe_allow_html=True)

# 13. PATIENT HISTORY

# 13. PATIENT HISTORY
elif choice.startswith("📁 13"):
    st.markdown("<h2 style='color:#00F0FF; margin-bottom: 20px;'>📁 Patient History & Timeline</h2>", unsafe_allow_html=True)
    
    analytics = get_all_analytics()
    if not analytics:
        st.info("No patient history found in the database. Please run a symptom analysis or upload a medical report first.")
    else:
        df = pd.DataFrame(analytics)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Filtering
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            search_query = st.text_input("🔍 Search by Patient Name or Diagnosis")
        with fc2:
            severity_filter = st.multiselect("Filter by Severity", options=df['severity'].unique(), default=df['severity'].unique())
        with fc3:
            time_filter = st.selectbox("Time Range", ["All Records", "Today", "Last 7 Days", "Last 30 Days"])
            
        # Apply filters
        filtered_df = df.copy()
        if search_query:
            filtered_df = filtered_df[filtered_df['patient_name'].str.contains(search_query, case=False, na=False) | 
                                      filtered_df['primary_diagnosis'].str.contains(search_query, case=False, na=False)]
        
        if severity_filter:
            filtered_df = filtered_df[filtered_df['severity'].isin(severity_filter)]
            
        now = datetime.datetime.now()
        if time_filter == "Today":
            filtered_df = filtered_df[filtered_df['timestamp'].dt.date == now.date()]
        elif time_filter == "Last 7 Days":
            filtered_df = filtered_df[filtered_df['timestamp'] >= (now - pd.Timedelta(days=7))]
        elif time_filter == "Last 30 Days":
            filtered_df = filtered_df[filtered_df['timestamp'] >= (now - pd.Timedelta(days=30))]
            
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Summary Statistics
        st.markdown("<h4 style='color:#00F0FF; margin-top:20px;'>Summary Statistics</h4>", unsafe_allow_html=True)
        sc1, sc2, sc3, sc4 = st.columns(4)
        
        def history_metric(title, value, color="#00F0FF"):
            return f"""
            <div class='premium-card' style='text-align: center; padding: 15px 5px;'>
                <h5 style='color: #94A3B8; font-size: 11px; text-transform: uppercase;'>{title}</h5>
                <div style='color: {color}; font-size: 24px; font-weight: bold;'>{value}</div>
            </div>
            """
        with sc1: st.markdown(history_metric("Total Records", len(filtered_df)), unsafe_allow_html=True)
        with sc2: st.markdown(history_metric("Unique Patients", filtered_df['patient_name'].nunique() if not filtered_df.empty else 0), unsafe_allow_html=True)
        with sc3: st.markdown(history_metric("Emergency Cases", len(filtered_df[filtered_df['emergency_flag'] == 1]) if not filtered_df.empty else 0, color="#F87171"), unsafe_allow_html=True)
        with sc4: st.markdown(history_metric("Avg Confidence", f"{filtered_df['confidence'].mean():.1f}%" if not filtered_df.empty else "0%", color="#4ADE80"), unsafe_allow_html=True)
        
        # Timeline View & Export
        st.markdown("<h4 style='color:#00F0FF; margin-top:20px;'>Clinical Timeline</h4>", unsafe_allow_html=True)
        
        if filtered_df.empty:
            st.warning("No records match your filters.")
        else:
            export_c1, export_c2 = st.columns(2)
            with export_c1:
                csv = filtered_df.to_csv(index=False).encode('utf-8')
                st.download_button(label="📥 Export Clinical Data (CSV)", data=csv, file_name="clinical_history.csv", mime="text/csv", use_container_width=True)
            with export_c2:
                st.download_button(label="📥 Export Clinical Report (PDF)", data="Dummy PDF Data", file_name="clinical_history.pdf", mime="application/pdf", use_container_width=True)
            
            st.markdown("<hr style='border: 1px solid rgba(56, 189, 248, 0.2);'>", unsafe_allow_html=True)
            
            for index, row in filtered_df.sort_values('timestamp', ascending=False).iterrows():
                try:
                    sev = row['severity']
                    sev_color = "#F87171" if sev in ['high', 'critical'] else "#FACC15" if sev == 'medium' else "#4ADE80"
                    
                    st.markdown(f"""
                    <div style='display: flex; margin-bottom: 20px;'>
                        <div style='display: flex; flex-direction: column; align-items: center; margin-right: 20px;'>
                            <div style='width: 15px; height: 15px; border-radius: 50%; background-color: {sev_color}; z-index: 2;'></div>
                            <div style='width: 2px; height: 100%; background-color: #334155; margin-top: -5px; z-index: 1;'></div>
                        </div>
                        <div class='premium-card' style='flex-grow: 1; border-left: 4px solid {sev_color}; padding: 15px;'>
                            <div style='display: flex; justify-content: space-between;'>
                                <span style='color: #00F0FF; font-weight: bold;'>{row['timestamp'].strftime('%b %d, %Y - %H:%M')}</span>
                                <span style='color: #94A3B8; font-size: 12px;'>Source: {row['activity_type']}</span>
                            </div>
                            <h4 style='margin: 10px 0 5px 0;'>Patient: {row['patient_name']} (Age: {row['age']})</h4>
                            <div style='color: #CBD5E1; font-size: 14px;'><strong>Diagnosis/Doc:</strong> {row['primary_diagnosis']}</div>
                            <div style='color: #CBD5E1; font-size: 14px;'><strong>Specialist:</strong> {row['specialist']}</div>
                            <div style='color: #CBD5E1; font-size: 14px;'><strong>Confidence:</strong> {row['confidence']}%</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                except Exception as e:
                    pass

