# Internship Project Doc (8 Weeks)
## Project: Customer Pulse AI — Multichannel Message Summarization & Tracker

**Internship goal:** deliver a working Phase-1 prototype that turns multichannel customer communications into a real-time “client pulse” dashboard (Streamlit-style), with clear summaries, risks, and action items.

---

## 1) Project Background

In many enterprise teams (Customer Success, Account Management, Sales, Onboarding, Partnerships), important customer context is scattered across **email, Slack, Zoom calls**, etc. Key information gets buried in long threads and meeting transcripts, which makes it hard to keep context, respond quickly, and avoid escalations. This leads to missed follow-ups, poorly prepared meetings, repeated questions to customers, and slower ramp-up for new team members. 

To address this, **Customer Pulse AI** aims to connect to communication channels, summarize key insights, flag potential risks, and keep a **client context dashboard** continuously updated—so teams don’t need to manually read and track every message.

---

## 2) Current Scope (Phase 1)

Phase 1 is an **interactive prototype (POC)**:
- Integrate **Slack, Gmail, and Zoom transcripts** (real connections are optional; sandbox/simulated mode is allowed)
- Demonstrate real-time summarization and updates to a client status dashboard
- Provide a live demo environment that feels “no training needed” 

---

## 3) Project Requirements

### 3.1 Functional Requirements (Phase 1)

**Channel connection / ingestion**
- Support importing messages from:
  - Slack (e.g., a client-specific channel)
  - Gmail threads
  - Zoom transcripts (auto-ingested after calls, or imported from files in sandbox mode) 

**Core processing**
- Automatically:
  - Read new messages
  - Summarize conversations
  - Track blockers, tone, tasks, urgency
  - Update the dashboard in near real-time

**Dashboard (Streamlit-style)**
Users can:
- Mark tasks as done
- Add internal notes
- Filter by client or urgency
- Print/export to PDF before meetings 

### 3.2 Non-Functional Requirements (Phase 1 “demo-ready”)

Because client communication is confidential, the system should be designed with:
- Option to self-host (on-prem or VPC)
- No permanent storage in third-party clouds by default
- Models able to run locally or in a private inference environment :contentReference

> For the internship prototype: implement “privacy posture” via local storage defaults and a clear data-retention switch (e.g., store raw messages vs. only store summaries).

---

## 4) Proposed Technical Approach (Simple + Extensible)

### 4.1 Architecture (Phase 1)

We follow a modular pipeline approach:
1. **Ingestion**: standardize messages across sources
2. **Summarization**: create/refresh a “Client Pulse” object from recent messages + prior summary
3. **Optional enrichments**: sentiment/tone, risk flags, action items
4. **Output Composer**: produce final client summary JSON and write to dashboard storage
5. **Dashboard**: Streamlit app reads summary objects and lets users interact 

### 4.2 Minimal Data Contracts (what we store)

**A) Canonical Message (per event)**
- `message_id`, `source` (slack/email/zoom), `timestamp`
- `client_id` (customer key)
- `sender` (name/email/role if available)
- `content_text`
- `thread_id` / `conversation_id`
- `metadata` (channel name, email subject, meeting id, etc.)

**B) Client Pulse (per client)**
- `client_id`, `updated_at`
- `summary` (short narrative)
- `risks[]` (strings)
- `action_items[]` (each has `task`, optional `owner`, optional `due_date`, `status`)
- `sentiment_score` (simple numeric)
- `internal_notes` (user-entered)
- `source_stats` (counts of slack/email/zoom messages used)

> Phase 1 keeps this intentionally simple. Later phases can add richer memory/analytics without breaking the contract.

### 4.3 Suggested Tech Stack (Phase 1)
- Language: Python
- Data validation: Pydantic
- Storage: SQLite (or DuckDB)
- UI: Streamlit
- LLM: any API or mock provider for sandbox mode

---

## 5) 8-Week Internship Plan (Tasks + Deliverables)

**Principles**
- Tasks are sized to be achievable for an intern.
- Prefer sandbox data first; real API integrations are “stretch”.
- Each week has a clear deliverable and acceptance criteria.

---

### Week 1 — Design Doc + Project Skeleton (Capstone 0: Design Review)

**Main deliverable:** a concise **Design Document** (4–6 pages) + runnable repo skeleton.

**Tasks**
1. Read the project brief and define Phase-1 scope and assumptions.
2. Produce a Design Doc covering:
   - Problem statement & Phase-1 goals
   - Data contracts (Canonical Message, Client Pulse)
   - Proposed pipeline modules
   - Dashboard wireframe (what appears on the page)
   - Storage approach + privacy defaults
   - Risks & out-of-scope items
3. Create repo skeleton:
   - `ingestion/`, `pipeline/`, `storage/`, `dashboard/`, `tests/`
4. Add a small sandbox dataset:
   - 2–3 clients, each with Slack/email/Zoom sample messages.

**Acceptance**
- Design Doc can be reviewed in 30 minutes and answers “what are we building and how?”
- `python run_demo.py` loads sandbox messages and prints them in canonical format.

**Capstone check-in**
- 30-minute design review with supervisor.

---

### Week 2 — Message Ingestion (Sandbox Mode)

**Tasks**
1. Implement 3 simple importers:
   - Slack: read exported JSON or prepared test JSON
   - Gmail: read CSV/JSON (subject/from/to/body/time)
   - Zoom: read transcript `.txt`
2. Implement `client_resolver` rules:
   - Map each message to a `client_id` (e.g., channel name contains client, email domain map, transcript file naming).
3. Write unit tests for canonicalization.

**Deliverable**
- `import_all()` returns `List[CanonicalMessage]` grouped by client.

**Acceptance**
- No crashes on malformed lines; skipped records are logged.

---

### Week 3 — Storage + Dedup + Simple Update Loop

**Tasks**
1. Store canonical messages in SQLite:
   - tables: `messages`, `clients`, `pulse`, `pulse_history`
2. Implement dedup by `message_id` (idempotent ingestion).
3. Create a “poll loop” script:
   - ingest → group by client → compute which clients have new messages.

**Deliverable**
- `python pipeline_poll.py` updates DB with new messages.

**Acceptance**
- Re-running pipeline does not duplicate messages.

---

### Week 4 — Summarization to Client Pulse JSON

**Tasks**
1. Implement `build_client_pulse(client_id, new_messages, previous_pulse)`:
   - produce `summary`, `risks`, `action_items`, `sentiment_score`, `updated_at`
2. Add robust JSON validation:
   - if LLM output is invalid, retry once (or fallback to rule-based summary).
3. Save the resulting pulse to DB and append to `pulse_history`.

**Deliverable**
- `pulse.json` output for each client + stored in DB.

**Acceptance**
- For sandbox dataset, each client gets a readable summary and at least 1 action item.

---

### Week 5 — Streamlit Dashboard (Capstone 1: Usable Prototype UI)

**Tasks**
1. Build a Streamlit dashboard page:
   - left: client list (sortable by urgency/risk)
   - right: selected client pulse (summary/risks/tasks/sentiment)
2. Add interactions:
   - mark tasks done
   - add internal notes
   - filter by client or urgency
3. Add a “Refresh” button to re-run the pipeline.

**Deliverable**
- Streamlit app that reads from DB and updates when pipeline runs.

**Acceptance**
- A user can open the dashboard and understand the current status within 10 seconds.

**Capstone demo**
- 5-minute live walkthrough.

---

### Week 6 — Risk & Sentiment (Simple + Stable)

**Tasks**
1. Implement simple risk scoring:
   - rule-based keywords (e.g., “urgent”, “blocked”, “delay”, deadlines)
   - optional LLM refinement
2. Implement sentiment score:
   - simple LLM scoring OR a basic heuristic (polarity keywords)
3. Show risk badges and trend indicator in UI (optional trend line = stretch).

**Deliverable**
- Risk level displayed per client; sortable list.

**Acceptance**
- Sandbox “urgent” examples reliably increase urgency/risk.

---

### Week 7 — Action Items + PDF Export (Capstone 2: Meeting Prep Pack)

**Tasks**
1. Improve action item extraction:
   - include `owner` / `due_date` if available
2. Add export:
   - “Meeting Brief PDF” for the selected client:
     - summary, top risks, open tasks, last updated timestamp
3. Add basic logging and error reporting:
   - `run_logs` table or log files.

**Deliverable**
- One-click export for a client meeting brief.

**Acceptance**
- PDF export works for all sandbox clients without manual edits.

---

### Week 8 — Final Packaging + End-to-End Demo (Capstone 3)

**Tasks**
1. Dockerize (or provide a one-command setup script).
2. Create a “demo playbook”:
   - import sandbox data → run pipeline → open dashboard → export PDF
3. Write final documentation:
   - architecture overview
   - how to run
   - known limitations & next steps (Phase 2 ideas)

**Deliverable**
- A demo-ready package (repo + instructions) and a 3–5 minute final demo.

**Acceptance**
- A new team member can run the demo from scratch in < 15 minutes.

---

## 6) Capstones Summary

- **Capstone 0 (Week 1): Design Doc Review**
  - Approve data contracts + architecture plan.

- **Capstone 1 (Week 5): Interactive Dashboard Prototype**
  - Users can view client pulse, mark tasks, add notes, filter.

- **Capstone 2 (Week 7): Meeting Brief Export**
  - One-click PDF that’s ready for real meetings.

- **Capstone 3 (Week 8): End-to-End Demo Package**
  - Repeatable setup + complete pipeline + dashboard.

---

## 7) What “Done” Looks Like (Phase 1 Prototype)

A Phase-1 demo is “successful” if it:
- Ingests Slack/Gmail/Zoom (at least sandbox mode)
- Produces a structured client pulse summary object
- Updates a Streamlit dashboard with tasks/notes/filtering and PDF export
- Demonstrates privacy-aware defaults (local storage; configurable retention)