import streamlit as st

# --- LLM CONFIGURATION (GEMINI PLACEHOLDERS) ---
GEMINI_MODEL_ID = "gemini-3.5-pro"
GEMINI_API_KEY = "PLACEHOLDER_FOR_API_KEY"
ENABLE_HITL = True  # Human-in-the-loop toggle

# --- CUSTOM CSS FOR DARK HEALTHCARE OPERATIONS CENTER ---
def load_css():
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
        
        html, body, [class*="css"], p, span, div, h1, h2, h3, h4, h5, h6, li, a {
            font-family: 'Inter', sans-serif;
            color: #E2E8F0 !important;
        }
        
        /* Dark Navy Cyber Background */
        .stApp {
            background: #0A0F1A;
        }
        
        /* Hide Streamlit Defaults */
        #MainMenu {visibility: hidden;}
        header {visibility: hidden;}
        footer {visibility: hidden;}
        .block-container {
            padding-top: 1rem !important;
            padding-bottom: 3rem !important;
        }
        
        /* Sidebar */
        [data-testid="stSidebar"] {
            background: rgba(15, 23, 42, 0.95) !important;
            backdrop-filter: blur(10px);
            border-right: 1px solid rgba(56, 189, 248, 0.2);
        }
        [data-testid="stSidebar"] * {
            color: #CBD5E1 !important;
        }
        
        /* Glassmorphism Cards */
        .premium-card {
            background: rgba(30, 41, 59, 0.6);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border-radius: 12px;
            border: 1px solid rgba(56, 189, 248, 0.15);
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5);
            padding: 24px;
            margin-bottom: 24px;
            transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        }
        .premium-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 30px rgba(56, 189, 248, 0.15);
            border-color: rgba(56, 189, 248, 0.5);
        }
        
        h1 { color: #FFFFFF !important; font-weight: 800 !important; }
        h2, h3 { color: #F8FAFC !important; font-weight: 700 !important; }
        h4, h5 { color: #E2E8F0 !important; font-weight: 600 !important; }
        
        .text-primary { color: #38BDF8 !important; } 
        .text-neon { color: #00F0FF !important; text-shadow: 0 0 10px rgba(0, 240, 255, 0.5); }
        .text-teal { color: #2DD4BF !important; } 
        
        /* Animated Status Indicators */
        @keyframes pulse {
            0% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.7; transform: scale(1.05); }
            100% { opacity: 1; transform: scale(1); }
        }
        .status-dot {
            display: inline-block;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 8px;
            animation: pulse 2s infinite;
        }
        .status-online { background-color: #4ADE80; box-shadow: 0 0 8px #4ADE80; }
        .status-running { background-color: #FACC15; box-shadow: 0 0 8px #FACC15; }
        
        /* Badges */
        .badge {
            padding: 6px 12px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: 700;
            display: inline-block;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            margin-right: 8px;
        }
        .badge-success { background: rgba(74, 222, 128, 0.15); color: #4ADE80 !important; border: 1px solid rgba(74, 222, 128, 0.3); }
        .badge-warning { background: rgba(250, 204, 21, 0.15); color: #FACC15 !important; border: 1px solid rgba(250, 204, 21, 0.3); }
        .badge-danger { background: rgba(248, 113, 113, 0.15); color: #F87171 !important; border: 1px solid rgba(248, 113, 113, 0.3); }
        .badge-info { background: rgba(56, 189, 248, 0.15); color: #38BDF8 !important; border: 1px solid rgba(56, 189, 248, 0.3); }
        
        /* Stat Cards */
        .stat-value {
            font-size: 3rem;
            font-weight: 800;
            color: #00F0FF !important;
            margin: 5px 0;
            line-height: 1;
            text-shadow: 0 0 15px rgba(0, 240, 255, 0.3);
        }
        
        /* Timeline / Chat styling */
        .timeline-item {
            border-left: 2px solid rgba(56, 189, 248, 0.3);
            padding-left: 24px;
            margin-bottom: 24px;
            position: relative;
        }
        .timeline-item::before {
            content: '';
            position: absolute;
            left: -6px;
            top: 4px;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #38BDF8;
            box-shadow: 0 0 10px #38BDF8;
        }
        .chat-user {
            background: rgba(56, 189, 248, 0.05);
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 16px;
            border-left: 3px solid #38BDF8;
        }
        .chat-agent {
            background: rgba(45, 212, 191, 0.05);
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 16px;
            border-left: 3px solid #2DD4BF;
        }
        
        /* Execution Metrics */
        .metric-row {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            font-size: 13px;
        }
        .metric-label {
            color: #94A3B8;
            font-weight: 600;
            width: 140px;
            flex-shrink: 0;
        }
        .metric-value {
            color: #E2E8F0;
            font-family: 'Courier New', monospace;
        }
        
        /* Buttons */
        .stButton > button {
            background: rgba(56, 189, 248, 0.1) !important;
            color: #00F0FF !important;
            font-weight: 600 !important;
            border: 1px solid rgba(0, 240, 255, 0.5) !important;
            border-radius: 4px !important;
            transition: all 0.2s ease;
            width: 100%;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .stButton > button:hover {
            background: rgba(0, 240, 255, 0.2) !important;
            box-shadow: 0 0 15px rgba(0, 240, 255, 0.4);
        }
        
        .stTextInput > div > div > input {
            background-color: rgba(15, 23, 42, 0.8) !important;
            color: #00F0FF !important;
            border: 1px solid rgba(56, 189, 248, 0.3) !important;
        }
        .stTextInput > div > div > input:focus {
            border-color: #00F0FF !important;
            box-shadow: 0 0 10px rgba(0, 240, 255, 0.2) !important;
        }
        
        .stTextArea > div > div > textarea {
            background-color: rgba(15, 23, 42, 0.8) !important;
            color: #E2E8F0 !important;
            border: 1px solid rgba(56, 189, 248, 0.3) !important;
        }
    </style>
    """, unsafe_allow_html=True)
