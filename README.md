# FastAPI Lead Intake & AI Qualification

A sales team can use this service to validate a website enquiry and decide who should look at it next. The two operations run independently. If you already collect contact details in a form or CRM, you can send just the enquiry text and an event ID for classification.

| Task | What you send | What you get back |
|---|---|---|
| [Lead intake](#submit-contact-details) | A contact form with an event ID, name, email, message and optional phone number | The validated form, a request ID and sample company data from a demo lookup |
| [AI qualification](#qualify-a-message) | An event ID and a message | A service category, urgency, a short reason and a review decision, or a review flag if classification fails |

For example, a website can submit a full form to `POST /leads`. If the form passes validation, the calling workflow can forward just `lead.event_id` and `lead.message` as `event_id` and `message` to `POST /leads/qualify`. The API never triggers that second call automatically.

## When a lead needs review

These [sample enquiries](evaluation_cases.csv) share a tight deadline. Only one names the work to be done.

| Enquiry | Service | Urgency | Review |
|---|---|---|---|
| “Connect our booking portal to Salesforce by close of business today.” | CRM integration | High | No |
| “It is urgent and must happen in an hour. Can your team do it?” | Other | High | Yes |

Both prospects need a quick reply. The first enquiry can go to the CRM team. For the second, someone needs to ask what the prospect wants done.

## Integration and storage

- **Live requests.** A local n8n workflow sent a HubSpot integration enquiry to FastAPI on Render over HTTPS. The API classified it as high urgency and returned the decision to n8n. [Reproduce the check](docs/ARCHITECTURE.md#render-and-n8n).
- **Batch processing.** The [batch script](run_batch_qualification.py) classifies three sample leads in one model request and exports the results to CSV. It uses a separate prompt from the HTTP route.
- **PostgreSQL.** The [database service](docs/ARCHITECTURE.md#postgresql-service) saves a lead and its first event in one transaction. Replaying the same event ID returns the existing lead. Neither HTTP route calls this service, so repeated qualification requests can incur another charge.

The caller still needs to store the decision, notify a reviewer or update a CRM. HubSpot contact writes are [planned](docs/PROJECT_STATUS.md#next-integration).

[Try it locally](#try-it-locally) · [API reference](#api-reference) · [Architecture](docs/ARCHITECTURE.md) · [Results and next steps](docs/PROJECT_STATUS.md) · [Contributor guide](AGENTS.md)

## How the classifier performed

In one run on Render, **20 of 20 held-out synthetic enquiries** matched all three expected labels. The API flagged all five cases that needed review and none of the other fifteen. Median request time was **2.258 seconds**. Estimated model cost was **$0.0015041** across the 20 responses.

A [separate check of all 20 explanations](docs/PROJECT_STATUS.md#explanation-review) found no unsupported claims about the enquiries. The [evaluation record](docs/PROJECT_STATUS.md#evaluation-record) covers this synthetic sample only. Performance on live customer traffic remains unmeasured.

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

Use the application’s `API_KEY` for the header. Keep provider credentials out of clients and workflows. The examples below use the same enquiry so you can compare the two request bodies.

### Submit contact details

Use `POST /leads` to test form intake. The `phone` field is optional. The API checks the email format, then requests a fixed sample company from JSONPlaceholder.

```json
{
  "event_id": "demo-001",
  "name": "Amina Khan",
  "email": "amina@example.com",
  "message": "Connect our booking portal to Salesforce by close of business today."
}
```

A successful response includes `status: received`, a `request_id`, the submitted `lead` and `company_info`. The demo company is the same for every enquiry. The lookup makes up to three attempts on timeouts or server errors. If those attempts fail, the API returns `504` for a timeout or `502` for an upstream error.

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

An invalid application key returns `401` for a valid body. Invalid input can return `422`. For a timeout or `5xx`, check service logs before resubmitting.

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

- [Explore the request flow](docs/ARCHITECTURE.md#request-flow) to see how the API handles validation, upstream failures and review decisions.
- [Export a sample batch to CSV](docs/ARCHITECTURE.md#batch-export) using the separate batch prompt.
- [Review implementation gaps](docs/PROJECT_STATUS.md#next-integration) before adding CRM writes.
- [Run the development checks](AGENTS.md#verification) before opening a pull request.
