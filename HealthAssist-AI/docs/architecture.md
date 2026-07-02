# Architecture Overview

## Multi-Agent System (CrewAI)
MEDIBRIDGE AI uses a synchronized CrewAI multi-agent architecture to manage complex healthcare workflows.

### 1. Symptom Agent
- **Role**: Initial Triage
- **Function**: Parses raw patient input (text) and extracts critical medical entities (symptoms, duration, severity). Outputs differential diagnoses using LangChain integration.

### 2. Doctor Agent
- **Role**: Specialist Routing & HITL Override
- **Function**: Ingests Symptom Agent output. Computes AI Confidence Score. If Confidence < 85%, triggers the Human-In-The-Loop (HITL) manual review queue. Otherwise, assigns a Specialist.

### 3. Appointment Agent
- **Role**: Scheduling
- **Function**: Queries mock FHIR SQLite endpoints to find available slots for the assigned specialist.

### 4. Records Agent
- **Role**: Data Vaulting
- **Function**: Finalizes the JSON payload and commits it to the SQLite database.

### 5. Vision Agent
- **Role**: OCR Processing
- **Function**: Leverages Google Gemini 1.5 Flash Vision to parse uploaded medical PDFs and images, extracting entities and generating diagnostic summaries.
