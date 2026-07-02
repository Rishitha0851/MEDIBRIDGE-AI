# HealthAssist AI - Agent Architecture

This diagram visualizes the multi-agent communication flow within the HealthAssist AI Capstone project.

```mermaid
flowchart TD
    %% Styling
    classDef user fill:#3b82f6,stroke:#1d4ed8,stroke-width:2px,color:#fff
    classDef orch fill:#fef08a,stroke:#eab308,stroke-width:2px,color:#000
    classDef agent fill:#dcfce7,stroke:#22c55e,stroke-width:2px,color:#000
    classDef mcp fill:#f3e8ff,stroke:#a855f7,stroke-width:2px,color:#000
    classDef db fill:#cbd5e1,stroke:#64748b,stroke-width:2px,color:#000

    %% Nodes
    U(👤 User Input / Symptoms):::user
    O(👑 Orchestrator Agent):::orch
    
    A1(🧠 Symptom Agent):::agent
    A2(👨‍⚕️ Doctor Agent):::agent
    A3(📅 Appointment Agent):::agent
    A4(📁 Records Agent):::agent
    
    MCP(🔌 Model Context Protocol Server):::mcp
    DB[(SQLite Database)]:::db

    %% Flow
    U -->|Sends Text| O
    
    O -->|1. Request Analysis| A1
    A1 -.->|Conditions & Severity| O
    
    O -->|2. Find Specialist| A2
    A2 <-->|query_doctors| MCP
    A2 -.->|Doctor Recommendation| O
    
    O -->|3. Check Calendar| A3
    A3 <-->|fetch_availability| MCP
    A3 -.->|Suggested Slot| O
    
    O -->|4. Store Summary| A4
    A4 <-->|secure_write_record| MCP
    A4 -.->|Success Status| O
    
    MCP <-->|CRUD Operations| DB
    
    O -->|Final Integrated Response| U
```

## Flow Description
1. **User Input:** Patient enters symptoms.
2. **Orchestrator:** The central brain routes requests sequentially.
3. **Symptom Agent:** Translates NLP text into structured medical severity and condition matches.
4. **Doctor Agent:** Matches the condition with available specialists via the MCP.
5. **Appointment Agent:** Connects to the scheduling database via MCP to find empty slots.
6. **Records Agent:** Generates a secure summary and writes it to the EHR database via MCP.
