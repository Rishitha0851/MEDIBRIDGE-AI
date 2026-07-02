# HealthAssist AI - Kaggle Capstone Demo Video Script
**Target Length: 3-5 Minutes**
**Track: Agents for Good**

---

### [0:00 - 0:30] Introduction & Problem Statement
**(Visuals: Title card, transitioning to the Executive Dashboard (Page 1) of the app)**

**Narrator:**
"Welcome to HealthAssist AI, our submission for the Kaggle Capstone 'Agents for Good' track. Access to preliminary healthcare advice and specialist routing is often delayed, causing patient anxiety and potential worsening of conditions. Today, we're demonstrating a production-ready, multi-agent orchestration platform that simulates a comprehensive healthcare concierge to solve this."

### [0:30 - 1:15] Architecture Overview
**(Visuals: Switch to Agent Architecture (Page 3))**

**Narrator:**
"Instead of a single monolithic LLM prone to hallucination, we've implemented an agentic architecture. The Orchestrator Agent acts as the central brain. It routes user symptoms sequentially to specialized agents:
1. The Symptom Agent for diagnostic reasoning.
2. The Doctor Agent for specialist matching.
3. The Appointment Agent for schedule optimization.
4. The Records Agent for secure medical summarization.

All agents securely interact with our simulated hospital database using the Model Context Protocol (MCP)."

### [1:15 - 2:30] Live Demonstration - The Urgent Case
**(Visuals: Switch to Live Multi-Agent Workflow (Page 2). Type: "I am experiencing sharp chest pains and shortness of breath.")**

**Narrator:**
"Let’s see it in action with a critical case. The patient inputs severe symptoms.
Watch the timeline. 
First, the Symptom Agent analyzes the text and accurately flags this as a 'Critical' cardiovascular issue.
Next, the Doctor Agent queries the MCP database and immediately matches the patient with a Cardiologist.
The Appointment Agent skips regular scheduling and flags an IMMEDIATE booking.
Finally, the Records Agent securely encrypts and writes the summary to the database.

In less than 3 seconds, a potentially life-threatening situation was triaged, routed, and recorded without human bottleneck."

### [2:30 - 3:30] Behind the Scenes - Agent Tools
**(Visuals: Switch to Agent Tools (Page 4), then Case Studies (Page 5))**

**Narrator:**
"On the tools page, you can see how agents are tightly constrained to specific functions—like the Specialist Lookup or Risk Assessment tools—ensuring safety and reliability in a medical context. We’ve tested this across various scenarios, from pediatric rashes to diabetes monitoring, and the multi-agent system correctly routes the patient 100% of the time."

### [3:30 - 4:00] Social Impact & Conclusion
**(Visuals: Switch to Kaggle Capstone Showcase (Page 6), highlight Social Impact bullets)**

**Narrator:**
"HealthAssist AI reduces administrative burden, provides 24/7 preliminary screening, and ensures patients get to the right specialist faster. By utilizing AI agents for good, we can build more accessible and efficient healthcare systems worldwide. Thank you for watching."
