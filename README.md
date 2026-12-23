# FastAPI Lead Intake & Qualification

A sales team can use this API to sort incoming enquiries by service and urgency. Given a message, it returns a suggested category, a short explanation and a flag indicating whether a person should review it.

Two [test enquiries](evaluation_cases.csv) show how the API handles a tight deadline when the service is clear and when it is missing.

| Enquiry | Service | Urgency | Review |
|---|---|---|---|
| “Connect our booking portal to Salesforce by close of business today.” | CRM integration | High | No |
| “It is urgent and must happen in an hour. Can your team do it?” | Other | High | Yes |

Both prospects need a quick reply. The first enquiry can go to the CRM team. For the second, someone needs to ask what the prospect wants done.

**Current scope.** A local n8n workflow has called the deployed API on Render over HTTPS. The API returns a decision to the caller. The caller is responsible for saving the decision, assigning a reviewer and updating any CRM records. The PostgreSQL service can already store a lead and its first event together, independently of the HTTP routes.

[Try it locally](#try-it-locally) · [API reference](#api-reference) · [Architecture](docs/ARCHITECTURE.md) · [Results and next steps](docs/PROJECT_STATUS.md) · [Contributor guide](AGENTS.md)

## How the classifier performed

In one run on Render, **20 of 20 held-out synthetic enquiries** matched all three expected labels. The API flagged all five cases that needed review and none of the other fifteen. Median request time was **2.258 seconds**. Estimated model cost was **$0.0015041** across the 20 responses.

This small test measures label agreement. Explanation quality and performance on real customer messages still need separate checks. See the [evaluation record](docs/PROJECT_STATUS.md#evaluation-record) for the test design, development errors and cost coverage.

## Try it locally

The project was tested on Windows with Python 3.14.6. From the repository root in PowerShell, create a virtual environment once, then install the pinned dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set a private `API_KEY` in `.env` before starting the server. For live classification, set `OPENAI_API_KEY` on the server as well. The web app reads existing environment variables first. Check for an old shell value if a key in `.env` appears to have no effect.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open [the health endpoint](http://127.0.0.1:8000/health). The expected reply is `{"status":"ok"}`. This checks the web server only. The HTTP routes work without PostgreSQL.

## API reference

| Method and path | Purpose | Authentication |
|---|---|---|
| `GET /health` | Check that the server responds. | Public |
| `POST /leads/qualify` | Classify a single message without collecting contact details. | `X-API-Key` |
| `POST /leads` | Validate a contact form and return mock company information. | `X-API-Key` |

The POST routes run independently. Use the application’s `API_KEY` for the header. Keep provider credentials out of clients and workflows.

### Qualify a message

In [Swagger UI](http://127.0.0.1:8000/docs), expand `POST /leads/qualify`, select **Try it out**, enter the header value and submit this JSON. A live call can incur a model charge.

```json
{
  "event_id": "demo-001",
  "message": "Connect our booking portal to Salesforce by close of business today."
}
```

These are the only accepted fields. Use a whitespace-free `event_id` of 1–128 characters and a nonblank `message` of up to 4,000 characters. The classifier sends the message to OpenAI. Use synthetic examples and omit personal details.

**Example response** with an illustrative request ID, explanation and token counts

```json
{
  "request_id": "1696439a-5b3e-4a01-a76a-578a72b61ed1",
  "event_id": "demo-001",
  "status": "classified",
  "needs_review": false,
  "qualification": {
    "service_interest": "crm_integration",
    "urgency": "high",
    "reason": "The customer wants the booking portal connected to Salesforce by the end of today.",
    "needs_review": false
  },
  "usage": {
    "model": "gpt-6-luna",
    "input_tokens": 1000,
    "cached_tokens": 200,
    "cache_write_tokens": 100,
    "output_tokens": 100,
    "estimated_usd": "0.000134500"
  }
}
```

The [schema](lead_schemas.py) accepts `crm_integration`, `marketing_automation`, `lead_generation` or `other`, with `low`, `medium` or `high` urgency.

**Check the decision even on HTTP 200.** Match the returned event ID and inspect `needs_review` before acting. A review flag with a classification means a person should inspect the suggestion. A review flag with `qualification: null` means the classifier could not produce a usable result. Hold the message for a person in either case.

An invalid application key returns `401` for a valid body. Invalid input can return `422`. For a timeout or `5xx`, check service logs before resubmitting. Reusing the event ID can trigger another paid call.

### Submit contact details

Use `POST /leads` to test form intake. The `phone` field is optional.

```json
{
  "event_id": "form-001",
  "name": "Amina Khan",
  "email": "amina@example.com",
  "message": "Can you connect our booking portal to Salesforce?"
}
```

The response includes `status: received`, a `request_id`, the submitted `lead` and a fixed demo `company_info` record from JSONPlaceholder. This lookup uses the same sample company for every submission.

## Tests and evaluation

Run the offline tests and verify the two case sets without API charges or a database.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests
.\.venv\Scripts\python.exe evaluate_leads.py dev
.\.venv\Scripts\python.exe evaluate_leads.py eval
```

The dry runs check case counts and unique IDs. For live scoring, [verify the target deployment](docs/PROJECT_STATUS.md#repeat-the-evaluation) before entering a credential. The script defaults to the original Render service.

The full suite includes PostgreSQL tests that clear tables. Follow the [database setup and test precautions](docs/ARCHITECTURE.md#local-postgresql) first.

## Working with the project

- [Connect n8n to Render](docs/ARCHITECTURE.md#render-and-n8n) and check both a successful request and a rejected one.
- [Export a sample batch to CSV](docs/ARCHITECTURE.md#batch-export) using the separate batch prompt.
- [Review implementation gaps](docs/PROJECT_STATUS.md#next-integration) before adding CRM writes.
- [Run the development checks](AGENTS.md#verification) before opening a pull request.
