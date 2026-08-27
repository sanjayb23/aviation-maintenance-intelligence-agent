# Aviation Maintenance Intelligence Agent

A full-stack document synchronization application for aviation maintenance information.

The project compares maintenance content stored in **Notion** and **SuperDocs**, maps corresponding content blocks, detects changes and conflicts, and provides a human-controlled approval and conflict-resolution workflow before external changes are committed. It also supports asynchronous DOCX export.

---

# Aviation Maintenance Intelligence Agent

A full-stack document synchronization application for aviation maintenance information.

## Screenshots

### Main Dashboard
![Main Dashboard](docs/screenshots/dashboard.png)

### Conflict Detection & Approval
![Conflict Detection](docs/screenshots/conflict-detection.png)

### Conflict Resolution
![Conflict Resolution](docs/screenshots/conflict-resolution.png)

### Successful Synchronization
![Successful Synchronization](docs/screenshots/success.png)

### DOCX Export
![DOCX Export](docs/screenshots/export.png)


---

## 1. Project Overview

Aviation maintenance information can exist in multiple document systems and may change independently.

This application provides a controlled workflow to:

1. Read maintenance information from Notion and SuperDocs.
2. Map corresponding content blocks.
3. Compare the current values with previously synchronized values.
4. Detect one-sided changes and conflicting edits.
5. Present changes for human review.
6. Require approval before applying changes to SuperDocs.
7. Resolve conflicts by choosing Notion, SuperDocs, or manual content.
8. Export a SuperDocs document as a DOCX file.

### Core principle

> Conflicting edits are not silently overwritten. The user is given visibility and control over the final synchronization decision.

---

## 2. Key Features

- Notion ↔ SuperDocs document comparison
- Automatic initial block mapping
- Block-level change detection
- Conflict detection using synchronization state
- Synchronization preview with no committed changes
- Synchronization run and analysis
- Human approval workflow for SuperDocs changes
- Approve / Reject pending SuperDocs changes
- Conflict resolution:
  - Use Notion
  - Use SuperDocs
  - Manual content
- Persistent synchronization mappings using SQLite
- DOCX export from SuperDocs HTML
- Asynchronous export jobs with status tracking
- Frontend status, conflict, approval, and error feedback
- FastAPI backend with REST endpoints
- React + Vite frontend
- Automated backend test suite

---

## 3. Architecture

```text
┌──────────────────────────────┐
│          React UI            │
│        Vite Frontend         │
└──────────────┬───────────────┘
               │ HTTP
               ▼
┌──────────────────────────────┐
│        FastAPI Backend       │
│                              │
│  API Routes                  │
│  ├── Document APIs           │
│  ├── Sync APIs               │
│  └── Export APIs             │
│                              │
│  Services                    │
│  ├── Notion Service          │
│  ├── SuperDocs Service       │
│  ├── Sync Engine             │
│  ├── Sync Coordinator        │
│  ├── Block Mapper             │
│  └── Export Service          │
│                              │
│  SQLite Sync State           │
└───────┬───────────────┬──────┘
        │               │
        ▼               ▼
   Notion API      SuperDocs API
```

---

## 4. Synchronization Workflow

```text
       ┌─────────┐
       │ Compare │
       └────┬────┘
            │
            ▼
       ┌─────────┐
       │ Detect  │
       └────┬────┘
            │
      ┌─────┴─────┐
      │           │
      ▼           ▼
 No conflict   Conflict
      │           │
      │           ▼
      │     Human resolution
      │           │
      └─────┬─────┘
            ▼
        Approval
            │
       ┌────┴────┐
       ▼         ▼
    Approve    Reject
       │
       ▼
   Commit change
```

### Compare

The backend retrieves the current Notion blocks and SuperDocs document HTML and converts the SuperDocs content into comparable blocks.

### Detect

The synchronization engine evaluates each mapped block.

Possible outcomes include:

- No change
- Change that can be synchronized
- Conflict requiring human resolution

### Approve

When a change needs to be written to SuperDocs, it is placed into a pending approval state.

The user explicitly chooses **Approve** or **Reject**.

### Resolve

For a conflict, the user can choose:

- **Use Notion** — select the Notion value.
- **Use SuperDocs** — select the SuperDocs value.
- **Manual** — provide a specific value.

The application keeps the conflict visible until it is resolved.

---

## 5. Project Structure

```text
aviation-maintenance-intelligence-agent/
│
├── README.md
│
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   └── document_classifier.py
│   │   │
│   │   ├── api/
│   │   │   ├── routes.py
│   │   │   ├── sync_routes.py
│   │   │   └── export_routes.py
│   │   │
│   │   ├── core/
│   │   │   └── config.py
│   │   │
│   │   ├── database/
│   │   │   └── database.py
│   │   │
│   │   ├── models/
│   │   │   ├── document.py
│   │   │   └── sync.py
│   │   │
│   │   ├── schemas/
│   │   │   ├── document.py
│   │   │   └── sync.py
│   │   │
│   │   ├── services/
│   │   │   ├── block_mapper.py
│   │   │   ├── document_service.py
│   │   │   ├── export_service.py
│   │   │   ├── notion_service.py
│   │   │   ├── superdocs_service.py
│   │   │   ├── sync_coordinator.py
│   │   │   └── sync_service.py
│   │   │
│   │   ├── utils/
│   │   │   └── helpers.py
│   │   │
│   │   └── main.py
│   │
│   └── test/
│       ├── test_app_routes.py
│       ├── test_block_mapper.py
│       ├── test_sync_api.py
│       ├── test_sync_coordinator.py
│       ├── test_sync_service.py
│       └── additional synchronization tests
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── async-export/
│   └── async_export.py
│
└── docs/
```

---

## 6. Technology Stack

### Frontend

- React 19
- React DOM
- Vite
- JavaScript
- CSS

### Backend

- Python
- FastAPI
- Pydantic
- HTTPX
- python-dotenv
- aiofiles
- BeautifulSoup
- SQLite
- pytest

### External APIs

- Notion API
- SuperDocs REST API

---

## 7. API Endpoints

### Document APIs

Document-related routes are exposed through the main application router.

### Synchronization APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/sync/preview` | Compare documents without committing changes |
| POST | `/sync/run` | Run synchronization analysis |
| POST | `/sync/execute` | Determine the action for a block |
| POST | `/sync/resolve` | Resolve a synchronization conflict |

Additional synchronization finalization routes are available through the sync router.

### Export APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/exports/docx` | Start an asynchronous DOCX export |
| GET | `/exports/{job_id}` | Check export job status |
| GET | `/exports/{job_id}/download` | Download the completed DOCX |

---

## 8. DOCX Export

The export system is designed around an asynchronous job model.

```text
Frontend
   │
   │ POST /exports/docx
   ▼
ExportService
   │
   │ create job
   ▼
queued → processing → completed
                       │
                       ▼
                  download DOCX
```

The export service:

1. Validates the document ID.
2. Creates an export job.
3. Retrieves the current SuperDocs HTML.
4. Sends the HTML to the SuperDocs DOCX export endpoint.
5. Streams the generated file to disk.
6. Updates the job status.
7. Provides a download endpoint.

---

## 9. Local Setup

### Prerequisites

- Python 3.10+
- Node.js and npm
- A valid Notion API credential
- A valid SuperDocs API credential

### Backend

Open a terminal:

```powershell
cd backend
```

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the backend dependencies used by the application:

```powershell
pip install fastapi uvicorn pydantic httpx python-dotenv aiofiles beautifulsoup4 pytest
```

Create:

```text
backend/.env
```

with:

```env
NOTION_API_KEY=your_notion_api_key
SUPERDOCS_API_KEY=your_superdocs_api_key
```

Never commit real API keys to source control.

Start the backend:

```powershell
uvicorn app.main:app --reload
```

The backend is normally available at:

```text
http://127.0.0.1:8000
```

### Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

The Vite development server is normally available at:

```text
http://localhost:5173
```

---

## 10. Running the Application

1. Start the FastAPI backend.
2. Start the React/Vite frontend.
3. Open the frontend in a browser.
4. Enter the **Notion Page ID**.
5. Enter the **SuperDocs Document ID**.
6. Select **Preview Synchronization**.
7. Review the detected mappings and conflicts.
8. Select **Run Synchronization**.
9. Review any pending SuperDocs changes.
10. Approve or reject proposed changes.
11. Resolve conflicts using the available resolution options.
12. Use **Export DOCX** when a document export is required.

---

## 11. Example Synchronization Scenario

Suppose the previously synchronized value is:

```text
Inspection every 750 hours
```

If Notion changes to:

```text
Inspection every 700 hours
```

while SuperDocs remains at:

```text
Inspection every 750 hours
```

the system can identify the Notion-side change and prepare the corresponding SuperDocs update for approval.

If both sides change independently, for example:

```text
Notion:    Inspection every 700 hours
SuperDocs: Inspection every 800 hours
Base:      Inspection every 750 hours
```

the system identifies a conflict rather than silently choosing one value.

The user can then resolve the conflict through the UI.

---

## 12. Human Approval and Change Safety

The synchronization workflow intentionally separates:

**analysis → decision → external change**

This provides several safeguards:

- Preview does not commit changes.
- Conflicting edits require a human decision.
- SuperDocs changes requiring approval remain pending until explicitly approved.
- Rejected changes are not approved for commitment.
- Synchronization results are displayed to the user.
- API errors are surfaced through the application status and result areas.

---

## 13. Persistence

Synchronization mappings are stored using SQLite.

The database maintains information such as:

- Mapping ID
- Notion block ID
- SuperDocs block ID
- Last synchronized content
- Content hashes
- Notion hash
- SuperDocs hash
- Last synchronization timestamp

This state allows the synchronization engine to compare current content against the previously synchronized baseline.

---

## 14. Testing

The backend contains tests covering:

- Application routes
- Block mapping
- Block mapping edge cases
- Database persistence
- External service behavior
- Synchronization API
- Synchronization integration
- Synchronization coordinator
- Synchronization edge cases
- Synchronization engine scenarios
- Synchronization finalization
- Synchronization state
- Sync planning and execution

Run the test suite from the backend directory:

```powershell
pytest
```

---

## 15. Frontend Workflow

The main frontend provides a single workflow for synchronization:

```text
Configure synchronization
          ↓
Synchronization workflow
          ↓
Compare → Detect → Approve
          ↓
Pending approval / Conflict resolution
          ↓
Sync results
```

The interface displays:

- Notion block count
- SuperDocs block count
- Mapped block count
- Conflict count
- Pending approvals
- Proposed content
- Approval and rejection actions
- Conflict resolution actions
- Synchronization status
- Export status

---

## 16. Error Handling

The backend returns HTTP errors for invalid requests and external API failures.

The frontend displays these failures in the synchronization results area rather than silently ignoring them.

Export jobs also maintain an explicit state:

```text
queued
processing
completed
failed
```

This makes asynchronous export progress observable.

---

## 17. Security Notes

API credentials must be supplied through environment variables.

Do not commit:

```text
.env
.venv/
node_modules/
__pycache__/
.pytest_cache/
generated export files
```

Before submitting or publishing the project, remove any real credentials and local environment directories from the archive.

---

## 18. Project Objective

The objective of this project is to provide a dependable document-intelligence workflow for aviation maintenance information where changes between systems can be:

- compared,
- mapped,
- detected,
- reviewed,
- approved,
- rejected,
- resolved,
- and exported,

while keeping a human in control of potentially consequential external document changes.

---

## 19. Status

The implemented application includes a working frontend and FastAPI backend with:

- Synchronization preview
- Synchronization run
- Conflict detection
- Approval workflow
- Rejection workflow
- Notion conflict resolution
- SuperDocs conflict resolution
- DOCX export
- Synchronization result reporting
- Backend test coverage

