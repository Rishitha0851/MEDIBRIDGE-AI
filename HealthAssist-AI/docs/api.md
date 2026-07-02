# API Reference (Mock FHIR MCP)

The `mcp_server` directory acts as a mock FHIR (Fast Healthcare Interoperability Resources) endpoint for the Agents.

## Endpoints (SQLite Functions)

### `save_document_analysis(patient_name, file_name, mime_type, analysis_json, date)`
Vaults OCR Vision summaries.

### `get_document_analyses(patient_name)`
Retrieves all historical OCR summaries for a patient.

### `save_analytics_log(...)`
Generates a highly structured clinical log for the Patient History Timeline.

### `get_all_analytics()`
Returns the complete `clinical_logs` table for rendering on Route 13.
