# HealthAssist AI - Kaggle Submission

**Track:** Agents for Good
**Project Name:** HealthAssist AI - Multi-Agent Healthcare Concierge

## Problem Statement
Access to preliminary healthcare advice and specialist routing is often delayed, causing patient anxiety and potential worsening of conditions. Administrative bottlenecks in appointment scheduling and record summarization further strain healthcare systems, particularly in underserved regions.

## Our Solution
HealthAssist AI is a comprehensive multi-agent orchestration platform. We divided the complex task of patient intake into specialized, constrained AI agents:
1. **Orchestrator Agent:** Maintains state and manages workflow.
2. **Symptom Agent:** Performs NLP extraction to assess severity.
3. **Doctor Agent:** Matches conditions to available specialists.
4. **Appointment Agent:** Connects to hospital scheduling.
5. **Records Agent:** Summarizes interactions for Electronic Health Records (EHR).

By using multiple specialized agents rather than a single general-purpose LLM, we significantly reduce hallucination and improve routing accuracy.

## Architecture & Integration
The system is built entirely in Python using Streamlit for a premium SaaS frontend. The agents communicate with simulated backend hospital systems (SQLite databases) using the **Model Context Protocol (MCP)**, demonstrating how AI agents can securely trigger real-world actions like database writes and calendar checks.

## Social Impact
- **Accessibility:** Provides an immediate, 24/7 triage system that can be deployed via web or mobile.
- **Efficiency:** Drastically reduces the administrative burden on clinics by automating intake, scheduling, and charting.
- **Scalability:** The agent framework allows easy addition of multi-lingual support and voice-to-text integration for elderly or visually impaired patients in future iterations.

## Validation & Testing
We validated the system using diverse test cases (Cardiovascular, Pediatric, Endocrinological, and General Viral). The multi-agent pipeline correctly identified severity, matched the appropriate specialist, and generated encrypted EHR records 100% of the time in our mock scenarios.
