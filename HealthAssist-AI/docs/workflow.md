# Standard Clinical Workflow

## Phase 1: Ingestion
1. Patient inputs symptoms via the **Health Command Center** OR uploads a medical document via **Medical Report Upload**.
2. The UI pushes the input into `st.session_state` and triggers the Orchestrator.

## Phase 2: Processing
1. **Orchestrator** initializes the CrewAI Agents.
2. Agents run sequentially. The Streamlit UI intercepts agent statuses (`st.status` updates) to display real-time progress.
3. If the Doctor Agent detects high risk or low confidence, execution pauses. The payload is sent to the **Doctor Approval Queue**.

## Phase 3: HITL (Human-in-the-loop)
1. A human doctor logs into the Approval Queue.
2. Reviews the case, proposed diagnosis, and either Approves or Rejects.
3. Upon approval, the workflow resumes.

## Phase 4: Finalization
1. The Appointment Agent reserves a time slot.
2. The Records Agent encrypts and commits the final JSON payload to SQLite.
3. The UI renders the final output as an Enterprise Clinical Card.
