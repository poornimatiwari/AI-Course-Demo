# Incident Assistant

A chatbot over a ServiceNow incident export. It shows TTR, SLA, CSAT and reopen
rate for the last 30 days, finds recurring issues, recommends fixes from past
resolution notes and suggests improvements.

```bash
cd incident-assistant
uv run streamlit run app.py        # opens http://localhost:8501
uv run python -m unittest          # tests
uv run sample_data.py              # writes sample_incidents.xlsx
```

AI answers use the Qwen settings in `../.env`. Without them, the chat lists fixes
from similar past tickets.

## Deploy to Vercel

Set the project's Root Directory to `incident-assistant`. `server.py` is the
entry point. Vercel does not list Streamlit as a supported framework: it needs
Fluid compute for WebSockets, and a session can drop when the function reaches
its time limit or a request lands on another instance (file upload especially).

Turn on Deployment Protection before adding the `QWEN_*` environment variables
or uploading real tickets, or anyone with the link can use your key.

## Your own data

Export the incident list from ServiceNow to Excel or CSV. Export about 3 to 6
months: the app analyses the last 30 days and uses the rest as history.

Required: Number, Opened, Short description.
Used if present: Resolved, Category, Configuration item, Priority, Assignment
group, State, Resolution notes, Reassignment count, Reopen count, Made SLA,
Contact type, CSAT.

CSAT is usually stored in ServiceNow surveys, not on the incident, so you may
need to join it in as a `CSAT` column (1 to 5).

## How it works

- `analysis.py` calculates every number with pandas. The AI does not do any maths.
- `assistant.py` sends Qwen a short summary and the closest past tickets.
- The window is counted back from the newest ticket in the file, not from today.

## Privacy

Emails, IP addresses and long numbers are masked before text goes to Qwen.
**Names and other personal details are not detected.** If the Qwen address is
`http://`, AI answers are off for uploaded files until you switch them on.
