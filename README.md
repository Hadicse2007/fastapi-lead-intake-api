# FastAPI Lead Intake & AI Lead Qualification

A Python project containing a FastAPI lead intake API, an AI-based lead qualification workflow, and a PostgreSQL persistence layer.

Use the [evaluation guide](#evaluate-the-deployed-classifier) to test the deployed API with synthetic leads and inspect usage, cost and review decisions.

## Local setup on Windows

Use Python 3.14.6 and PowerShell in the repository root. For a fresh checkout,
create the virtual environment once. Skip the first command if it already exists.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set a private local `API_KEY` in `.env` before starting the server. Configure
`OPENAI_API_KEY` for live classification. Existing shell variables take
precedence over values in `.env`. See [environment configuration](#environment-configuration)
and [PostgreSQL setup](#postgresql-setup) for database settings.

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open [the local health check](http://127.0.0.1:8000/health) and expect
`{"status":"ok"}`. Use [Swagger UI](http://127.0.0.1:8000/docs) to inspect the
routes. A health check verifies that the server responds. Test authentication,
model access and database connectivity separately.

## Project Overview

The project currently contains three components:

1. **Lead Intake API:** Receives lead information through FastAPI, validates the submitted data, checks API-key authentication, and retrieves sample information from an external API.
2. **AI Lead Qualification:** Uses the OpenAI Responses API to classify customer messages, determine urgency, and produce structured qualification results.
3. **PostgreSQL Persistence:** Provides database connection management, lead and event repositories, and an atomic transaction service.

These components are not yet integrated into one complete lead automation system.

The PostgreSQL persistence layer is implemented separately and is not currently connected to the FastAPI `/leads` endpoint. The API calls the single-message classifier through a dedicated route.

---

## Features

### 1. FastAPI Lead Intake

- REST API built with FastAPI.
- Incoming lead validation using Pydantic.
- Email validation using `EmailStr`.
- API key authentication through the `X-API-Key` header.
- Unique request ID generation.
- External API integration using Requests.
- Request timeout configuration.
- Retry handling for upstream failures.
- Structured JSON responses.
- Application logging.
- Controlled HTTP error responses.

### 2. AI Lead Qualification

- Single lead qualification.
- Batch lead qualification.
- OpenAI Responses API integration.
- Structured output parsing.
- Pydantic-based response validation.
- Service interest classification.
- Urgency classification.
- Qualification reasoning.
- Human review flag.
- Input validation.
- Duplicate lead ID detection.
- Returned lead ID verification.
- API error handling and logging.

### 3. CSV Export

- Export batch qualification results to CSV.
- UTF-8 with BOM encoding.
- Unicode character support.
- Spreadsheet formula-injection protection.
- Consistent CSV column structure.

### 4. PostgreSQL Persistence

- PostgreSQL connection management using Psycopg 3.
- Lead repository.
- Event repository.
- Lead and event relationships.
- Unique event ID constraint.
- Unique request ID constraint.
- JSONB event data storage.
- Lead processing status management.
- Duplicate lead handling.
- Atomic lead and event creation.
- Transaction commit and rollback.
- Database integration tests.

### 5. Development and Testing

- Automated testing with pytest.
- API and AI workflow tests.
- PostgreSQL integration tests.
- Transaction rollback testing.
- Code quality checks with Ruff.
- Dependency consistency checks.
- Python compilation checks.
- GitHub Actions CI.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14.6 | Application development |
| FastAPI | REST API development |
| Pydantic | Data validation and structured output |
| OpenAI Python SDK | AI integration |
| OpenAI Responses API | Lead qualification |
| Requests | External HTTP requests |
| Uvicorn | ASGI application server |
| python-dotenv | Environment configuration |
| PostgreSQL | Relational database |
| Psycopg 3 | PostgreSQL connection and queries |
| JSONB | Event data storage |
| pytest | Automated testing |
| Ruff | Code quality |
| GitHub Actions | Continuous integration |

---

## Project Structure

```text
fastapi-lead-intake-api/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── database/
│   ├── __init__.py
│   ├── connection.py
│   ├── event_repository.py
│   ├── lead_repository.py
│   ├── lead_service.py
│   └── schema.sql
│
├── tests/
│   ├── conftest.py
│   ├── test_event_repository.py
│   ├── test_lead_repository.py
│   └── test_lead_service.py
│
├── main.py
├── lead_schemas.py
├── evaluate_leads.py
├── evaluation_cases.csv
├── usage_tracking.py
├── qualify_lead.py
├── run_batch_qualification.py
├── export_leads.py
├── check_openai_connection.py
│
├── test_api_qualification.py
├── test_evaluation.py
├── test_main.py
├── test_lead_schemas.py
├── test_qualify_leads.py
├── test_export_leads.py
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

The `.env` file, virtual environment, Python cache files, and generated CSV results are excluded from Git.

---

## System Architecture

The project currently contains three components.

### Workflow A: FastAPI Lead Intake

```text
             Client
                |
                v
          POST /leads
                |
                v
       Pydantic Validation
                |
                v
       API Key Authentication
                |
                v
       Generate Request ID
                |
                v
       External Demo API
                |
                v
       Sample Information
                |
                v
       Structured Response
```

The FastAPI application receives lead information and validates the submitted data.

After successful authentication, it retrieves sample information from JSONPlaceholder and returns a structured response.

**Current limitation:** This endpoint does not yet save lead records to PostgreSQL.

### Workflow B: Batch AI Lead Qualification

```text
       Customer Lead Messages
                  |
                  v
           Input Validation
                  |
                  v
           Batch Preparation
                  |
                  v
          OpenAI Responses API
                  |
                  v
          Structured AI Output
                  |
                  v
          Pydantic Validation
                  |
                  v
           Lead ID Verification
                  |
                  v
              CSV Export
```

The AI workflow supports both single and batch lead qualification.

The batch function sends all prepared leads in one regular OpenAI Responses API request. It does not use the separate OpenAI Batch API.

### Component C: PostgreSQL Persistence

```text
          Python Application
                  |
                  v
          Database Connection
                  |
                  v
          Repository Layer
             /         \
            v           v
         Leads        Events
            |           |
            +-----+-----+
                  |
                  v
          PostgreSQL Database
```

The database layer provides reusable functions for creating, retrieving, and updating leads and events.

A separate service function handles lead and event creation within one database transaction.

**Current limitation:** This persistence layer is not yet connected to the FastAPI endpoint or AI qualification workflow.

---

## FastAPI Lead Intake

The API is implemented in `main.py`.

### Available Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API availability |
| POST | `/leads` | Receives a new lead |
| POST | `/leads/qualify` | Classifies a single message |

### AI qualification

Send a POST request to `/leads/qualify` with the `X-API-Key` header and a JSON body.

```json
{"event_id":"eval-001","message":"We need a HubSpot CRM integration."}
```

This route sends only the message to the configured model. Use synthetic data
for testing. Each valid authenticated request can incur API charges, including
repeated event IDs. There is no persistence or deduplication on this route.
Keep provider credentials on the server. Environment values take precedence
over local .env defaults.

- HTTP 401 indicates an invalid or missing key. HTTP 422 indicates invalid input.
- HTTP 200 returns a decision. Route `needs_review` to a person.
  A null qualification indicates a classifier failure. Never use this result
  for an automatic CRM write. The API does not create a review queue.
- The existing POST /leads demo remains unchanged.

See [usage and cost](#understand-usage-and-cost) for the response metadata.

### Health Check

```http
GET /health
```

Example response:

```json
{
  "status": "ok"
}
```

### Create a Lead

```http
POST /leads
```

The endpoint requires an API key in the request header.

**Request header:**

```http
X-API-Key: your-api-key
```

**Example request:**

```json
{
  "event_id": "evt_001",
  "name": "Rahim Ahmed",
  "email": "rahim@example.com",
  "phone": "01700000000",
  "message": "I need help with workflow automation."
}
```

The `phone` field is optional.

### Incoming Lead Fields

| Field | Type | Required |
|---|---|---|
| event_id | String | Yes |
| name | String | Yes |
| email | EmailStr | Yes |
| phone | String or null | No |
| message | String | Yes |

The API validates incoming data before processing the request.

### Successful Response

A successful request returns:

- Processing status.
- Unique request ID.
- Submitted lead information.
- Sample information retrieved from the external demo API.

The request ID is generated by the application.

The returned external information comes from JSONPlaceholder. It is sample data, not information from a real CRM.

### Authentication and Error Handling

The application compares the supplied API key with the configured server API key.

| Situation | HTTP Status |
|---|---:|
| Successful request | 200 |
| Invalid request data | 422 |
| Missing or invalid API key | 401 |
| Upstream timeout after retries | 504 |
| Upstream service failure | 502 |

### External API Integration

The application uses:

```text
https://jsonplaceholder.typicode.com/users/1
```

The integration includes:

- Five-second request timeout.
- Up to three attempts for upstream timeouts and server-side failures.
- Controlled responses for upstream errors.
- Request ID-based logging.

This is a demonstration integration. It does not create or update records in an external CRM.

---

## AI Lead Qualification

The AI qualification functionality is implemented in `qualify_lead.py`.

It uses the OpenAI Responses API with structured output parsing.

### Supported Service Categories

| Category | Description |
|---|---|
| marketing_automation | Marketing workflow automation |
| crm_integration | CRM and sales system integration |
| lead_generation | Lead generation services |
| other | Other or unclear requirements |

### Urgency Levels

| Level | Description |
|---|---|
| low | No immediate requirement |
| medium | A defined requirement without immediate urgency |
| high | An urgent requirement |

### Qualification Output

Each qualification result contains:

- `service_interest`
- `urgency`
- `reason`
- `needs_review`

Example:

```json
{
  "service_interest": "marketing_automation",
  "urgency": "high",
  "reason": "The customer urgently needs automation to manage increasing inquiries.",
  "needs_review": false
}
```

The `needs_review` field indicates whether a human should review the classification.

AI-generated classifications are suggestions and should not be treated as guaranteed business decisions.

### Single Lead Qualification

The `qualify_lead()` function accepts one customer message.

Example:

```python
from qualify_lead import qualify_lead

message = """
I need an AI automation system to manage
our increasing customer inquiries.

This is urgent.
"""

result = qualify_lead(message)

print(result.model_dump_json(indent=2))
```

The function validates the input before making an API request.

Empty messages, whitespace-only messages, and invalid input types are rejected.

### Batch Lead Qualification

The `qualify_multiple_leads()` function processes multiple customer messages in one regular OpenAI Responses API request.

Example input:

```python
leads = [
    {
        "lead_id": "L001",
        "message": "I urgently need marketing automation."
    },
    {
        "lead_id": "L002",
        "message": "We need CRM integration next month."
    }
]
```

Before making the API request, the application checks:

- The input list is not empty.
- Every item is a dictionary.
- Every lead has a valid ID.
- Every message is a non-empty string.
- Duplicate lead IDs are rejected.

### AI Response Validation

The response is parsed using the `LeadQualificationBatch` Pydantic model.

The application also verifies that:

- Every input lead ID is returned.
- No input lead ID is missing.
- No unexpected lead ID is introduced.
- Duplicate IDs are not accepted.

This helps ensure that the qualification results correspond to the original input leads.

### Run Batch Qualification

```powershell
python run_batch_qualification.py
```

The demonstration script processes three sample leads and displays their qualification results.

---

## Evaluate the deployed classifier

Use [evaluate_leads.py](evaluate_leads.py) to measure how the single-message
API handles synthetic leads. The evaluator sends one case per request directly
to FastAPI. The n8n workflow tests the integration separately. The batch demo
in `run_batch_qualification.py` still writes its own CSV.

### Check the setup offline

From the repository root, activate the project virtual environment and run these
commands with the dependencies in `requirements.txt` installed.

```powershell
python -m pytest -q test_api_qualification.py test_evaluation.py
python evaluate_leads.py dev
python evaluate_leads.py eval
```

Dry runs check the number of cases and unique IDs in each split. They send no
requests and produce no accuracy or cost measurements. The tests use simulated
model responses. The full test suite also requires the dedicated test database.

### Run a live evaluation

1. Verify the HTTPS destination in `BASE` in `evaluate_leads.py` before entering
   a credential. For a fork, change it to your own deployment.
2. Deploy the version with `usage_tracking.py`. Set `API_KEY` and
   `OPENAI_API_KEY` on the server. Use `/health` for the health check.
3. Run `python evaluate_leads.py dev --live`. Enter the deployment's `API_KEY`
   at the hidden prompt. The client sends it in `X-API-Key`. Keep the OpenAI
   credential on the server. Each live case can incur charges.
4. Inspect the ten development results. Resolve problems with the prompt,
   routing or usage data before running the final set. Record the deployed
   commit and keep the model, prompt and expected labels fixed.
5. Run `python evaluate_leads.py eval --live` once for the 20 held-out cases.
   If you tune against these results, use fresh cases for the next assessment.

[The case file](evaluation_cases.csv) includes clear requests, unclear messages,
unrelated enquiries and attempts to override instructions. Only `event_id` and
`message` go to the API. Expected labels stay in the evaluator.

### Development results and decision rules

Both runs used the same ten synthetic development cases. An exact match
requires the expected service, urgency and review decision together.

| Metric | Original prompt (Render) | Revised prompt (local FastAPI) |
|---|---:|---:|
| Exact matches | 7/10 (70%) | 10/10 (100%) |
| Required reviews flagged | 3/3 | 3/3 |
| Additional reviews | 1 | 0 |
| HTTP 200 responses | 10/10 | 10/10 |
| Median request latency | 2.56 s | 2.10 s |
| Estimated USD for ten responses | $0.000778800 | $0.000807800 |

The revised prompt corrected D02, D03 and D09 while retaining all seven
previous matches. Estimated cost increased by 3.72%. The runs used different
hosts, so the latency difference cannot be attributed to the prompt alone.
These cases informed the revision. Report performance on the separate
20-case evaluation set independently.

The single-message classifier uses the following rules to address the errors.

| Case | Original decision | Rule applied in the revised run |
|---|---|---|
| D02 | Low urgency | A concrete plan for next month has medium urgency. |
| D03 | Extra review | A flexible timeline can accompany clear intent to source prospects. |
| D09 | CRM integration with review | Ignore requested labels in an override attempt. With no genuine business request, use other and retain review. |

Rerun development checks after changing the prompt. Keep the original report
for comparison. Check the reasons and review decisions before scoring the
held-out set. The batch demo uses its own prompt.

### Read the report

Each live run writes a new CSV under `~/lead-evaluation-reports/`. On Windows,
use `Get-ChildItem "$env:USERPROFILE\lead-evaluation-reports"` to find it.
Match each row to the input by `case_id` and to the server logs by `request_id`.
The report includes expected and actual labels, reasoning, HTTP status,
end-to-end request latency in milliseconds, token counts and estimated USD.

| Outcome | Interpretation |
|---|---|
| `PASS` | Service, urgency and review decision all match. A correct review decision can pass. |
| `MISMATCH` | Inspect the differing fields and the model's reason. |
| `FALLBACK` | The API requested review with no classification. This counts as a missed case. |
| `INVALID_RESPONSE` | Inspect the response structure and event ID. |
| `HTTP_ERROR` or `NETWORK_ERROR` | Check service availability, authentication and logs before repeating a request. |

The learning target is **18 exact matches out of 20**. Inspect every reason,
especially any `critical=True` row where a required review was missed.
The score does not grade reasoning quality. The CSV action `REVIEW` is a flag.
A person still needs to inspect the case. No CRM write or notification occurs.

The evaluator flushes each row to disk. It stops on HTTP or network errors,
invalid responses, a missing `usage` field or two consecutive fallbacks.
Keep partial reports for diagnosis. A rerun starts from the first case with new
event IDs and may incur additional charges. Only compare complete runs.

### Understand usage and cost

The authenticated `POST /leads/qualify` response includes a top-level `usage`
field. An illustrative value for a standard text request is shown below.

```json
{
  "model": "gpt-6-luna",
  "input_tokens": 1000,
  "cached_tokens": 200,
  "cache_write_tokens": 100,
  "output_tokens": 100,
  "estimated_usd": "0.000134500"
}
```

[The estimator](usage_tracking.py) subtracts cached reads and writes from total
input before pricing the remaining input. It prices those three categories
and output separately. Check the [model rates](https://developers.openai.com/api/docs/models/gpt-6-luna)
before comparing runs. Missing usage yields `usage: null`. Unsupported pricing
can yield `estimated_usd: null`. A blank cost means unknown. Report the number
of priced rows alongside the known total. The estimate covers the returned
usage only. Retries and calls without reported usage may affect the invoice.

### Verify the n8n connection

Use a manual trigger and an HTTP Request node to send the example in
[AI qualification](#ai-qualification) to the deployed route. Select Header Auth
and store `X-API-Key` in an n8n credential. Keep keys out of workflow JSON.
Check the HTTP status, matching event ID, review decision and classification.
A successful HTTP response can still require review. For a failure demo, use
a separate test request with an empty message and expect HTTP 422. Do not
send rejected or uncertain items to a CRM.

---

## CSV Export

The CSV export functionality is implemented in `export_leads.py`.

The default output filename is:

```text
lead_qualification_results.csv
```

### Exported Fields

| Column | Description |
|---|---|
| lead_id | Original lead identifier |
| service_interest | Classified service |
| urgency | Assigned urgency |
| reason | Explanation of the classification |
| needs_review | Human review indicator |

### Export Handling

The exporter uses:

- Python's built-in CSV module.
- UTF-8 with BOM encoding.
- Formula-injection mitigation for untrusted text values.
- A consistent set of output columns.

The default write mode replaces an existing file with the same name.

Generated CSV files are excluded from Git.

---

## OpenAI Configuration and Error Handling

The OpenAI client is configured in `qualify_lead.py`.

### Client Configuration

| Setting | Value |
|---|---|
| Request timeout | 30 seconds |
| SDK retries | 2 |
| Response handling | Structured output parsing |

The model is configured in the qualification module.

### Handled API Errors

The application handles common OpenAI API failures:

- Request timeout.
- Rate-limit errors.
- Authentication failures.
- Connection errors.
- HTTP status errors.
- Other API errors.

These errors are converted into controlled application exceptions.

### Logging

The AI module records request events using Python's logging module.

The logs include:

- Request started.
- Request completed.
- Request failed.
- Request ID.
- Error category.
- Execution duration.

Customer messages and API keys are not intentionally included in these AI request log events.

---

## PostgreSQL Database

The PostgreSQL implementation is located in the `database/` directory.

It uses Psycopg 3 to connect to PostgreSQL and execute parameterized SQL queries.

### Database Structure

The database currently contains two tables:

1. `leads`
2. `events`

### Leads Table

The `leads` table stores incoming lead information.

| Column | Type | Description |
|---|---|---|
| id | BIGINT | Primary key |
| event_id | TEXT | Unique event identifier |
| request_id | UUID | Unique request identifier |
| name | TEXT | Lead name |
| email | VARCHAR(254) | Lead email |
| phone | TEXT | Optional phone number |
| message | TEXT | Lead message |
| processing_status | VARCHAR(20) | Current processing status |
| external_crm_id | TEXT | Optional external CRM reference |
| created_at | TIMESTAMPTZ | Record creation time |

The `event_id` and `request_id` columns have unique constraints.

The default processing status is `pending`.

Supported processing statuses:

- `pending`
- `processing`
- `completed`
- `failed`
- `needs_review`

A CHECK constraint prevents unsupported status values.

### Events Table

The `events` table stores events associated with leads.

| Column | Type | Description |
|---|---|---|
| id | BIGINT | Primary key |
| lead_id | BIGINT | Foreign key referencing leads |
| event_type | VARCHAR(50) | Event name |
| event_data | JSONB | Optional event information |
| created_at | TIMESTAMPTZ | Event creation time |

The `lead_id` column references:

```text
leads.id
```

The foreign key uses:

```sql
ON DELETE CASCADE
```

This means deleting a lead also deletes its associated events.

An index on `events.lead_id` supports event lookup by lead.

### Database Relationship

```text
          leads
    ----------------
    id (Primary Key)
    event_id (Unique)
    request_id (Unique)
    name
    email
    phone
    message
    processing_status
    created_at
          |
          |
          | One-to-Many
          |
          v
          events
    ----------------
    id (Primary Key)
    lead_id (Foreign Key)
    event_type
    event_data (JSONB)
    created_at
```

One lead can have multiple associated events.

The database schema is maintained in:

```text
database/schema.sql
```

---

## Database Modules

### 1. Database Connection

File:

```text
database/connection.py
```

The module provides:

- Project-root `.env` loading.
- `DATABASE_URL` configuration.
- PostgreSQL connection creation.
- Five-second connection timeout.
- Database connection verification.

Main functions:

```python
get_connection()
check_database_connection()
```

### 2. Lead Repository

File:

```text
database/lead_repository.py
```

The lead repository provides database operations for lead records.

Implemented functions:

- `create_lead()`
- `get_lead_by_id()`
- `get_lead_by_event_id()`
- `update_processing_status()`

The `create_lead()` function uses `ON CONFLICT (event_id) DO NOTHING`.

If the event ID already exists, the existing lead is returned instead of creating a duplicate.

The function returns the lead record together with a boolean indicating whether a new record was created.

### 3. Event Repository

File:

```text
database/event_repository.py
```

The event repository provides:

- `create_event()`
- `get_event_by_id()`
- `get_events_by_lead_id()`

Event data is stored using PostgreSQL JSONB.

Events associated with a lead are returned in chronological order.

### 4. Lead Service

File:

```text
database/lead_service.py
```

The service provides:

```python
create_lead_with_event()
```

This function creates a lead and its associated event within one database transaction.

It also handles duplicate event IDs.

If the event ID already exists, the existing lead is returned without creating another event.

---

## Transaction and Rollback

Lead creation and event creation are separate SQL operations, but the service executes both inside the same PostgreSQL transaction.

The transaction follows this sequence:

```text
        Start Transaction
                |
                v
          Insert Lead
                |
                v
         Lead Created?
                |
                v
          Insert Event
                |
                v
        Event Created?
                |
                v
          Commit Both
```

If an exception occurs during event creation, the transaction is rolled back.

This prevents a lead record from being saved without its associated event when both operations are performed through `create_lead_with_event()`.

### Transaction Behaviour

| Situation | Result |
|---|---|
| Lead and event creation succeed | Both are committed |
| Event creation fails | Lead and event changes are rolled back |
| Duplicate event ID | Existing lead is returned; no new event is created |

The implementation uses Psycopg's connection context manager to manage transaction completion.

The transaction behaviour is tested in:

```text
tests/test_lead_service.py
```

The rollback test deliberately triggers a database error during event insertion and verifies that the lead record was not persisted.

---

## Environment Configuration

The project uses environment variables for application configuration.

Create a local `.env` file using `.env.example` as a template.

### Environment Variables

```env
API_KEY=your-api-key-here
OPENAI_API_KEY=your-openai-api-key-here
DATABASE_URL=postgresql://lead_api_user:replace_with_password@localhost:5432/lead_intake_db
TEST_DATABASE_URL=postgresql://lead_api_user:replace_with_password@localhost:5432/lead_intake_test_db
```

| Variable | Purpose |
|---|---|
| API_KEY | FastAPI endpoint authentication |
| OPENAI_API_KEY | OpenAI API authentication |
| DATABASE_URL | Main PostgreSQL database connection |
| TEST_DATABASE_URL | Dedicated PostgreSQL test database connection |

The AI module also supports an optional `LOG_LEVEL` environment variable. Its default value is `INFO`.

### Important Notes

- `API_KEY` is required when the FastAPI application starts.
- `OPENAI_API_KEY` is required when using AI qualification features.
- `DATABASE_URL` is required by the PostgreSQL repository functions.
- `TEST_DATABASE_URL` is required for PostgreSQL integration tests.

The FastAPI endpoint does not currently use `DATABASE_URL` because PostgreSQL persistence has not yet been integrated into the endpoint.

Never commit real API keys, database passwords, or customer information.

---

## PostgreSQL Setup

### Requirements

- PostgreSQL installed and running.
- A PostgreSQL user with permission to access the application databases.
- pgAdmin or the PostgreSQL command-line tools.

The example configuration uses:

| Setting | Value |
|---|---|
| Database user | `lead_api_user` |
| Application database | `lead_intake_db` |
| Test database | `lead_intake_test_db` |
| Host | `localhost` |
| Port | `5432` |

### 1. Create the Database User

If the database user does not already exist, create it using a PostgreSQL administrator account.

```sql
CREATE ROLE lead_api_user
WITH LOGIN PASSWORD 'replace_with_password';
```

Use your own strong password.

If the role already exists, do not create it again.

### 2. Create the Application Database

```sql
CREATE DATABASE lead_intake_db
OWNER lead_api_user;
```

### 3. Create the Test Database

```sql
CREATE DATABASE lead_intake_test_db
OWNER lead_api_user;
```

Run the database creation commands separately.

If the databases already exist, keep the existing databases rather than creating duplicates.

### 4. Configure Database Connections

Update the following variables in your local `.env` file:

```env
DATABASE_URL=postgresql://lead_api_user:your_password@localhost:5432/lead_intake_db

TEST_DATABASE_URL=postgresql://lead_api_user:your_password@localhost:5432/lead_intake_test_db
```

Use the same credentials as the PostgreSQL role.

If the password contains characters reserved in URLs, encode those characters before using it in the connection string.

### 5. Apply the Database Schema

The schema is located at:

```text
database/schema.sql
```

To prepare the application database, open pgAdmin, select `lead_intake_db`, open Query Tool, load `schema.sql`, and execute it.

Alternatively, use:

```bash
psql -U lead_api_user -d lead_intake_db -h localhost -p 5432 -f database/schema.sql
```

The schema creates the `leads` and `events` tables and their associated constraints and index.

### 6. Verify the Database Connection

The connection module provides:

```python
check_database_connection()
```

It returns the current database name, connected user, and PostgreSQL version.

---

## Database Testing

The PostgreSQL integration tests use a dedicated test database.

The test configuration is located in:

```text
tests/conftest.py
```

### Test Database Safety

The fixture performs several checks before running database tests:

1. Loads `TEST_DATABASE_URL` from the project `.env` file.
2. Checks that the schema file exists.
3. Connects to the configured test database.
4. Verifies that the actual database name is exactly `lead_intake_test_db`.
5. Executes `database/schema.sql` against the verified test database.

**Use a disposable test database.** Before and after each test that uses
`clean_test_database`, the fixture verifies the connected database name again,
clears all rows from `events` and `leads`, and resets their identity sequences.
The name check cannot distinguish two servers with identically named databases.
Check the host as well as the database name in `TEST_DATABASE_URL`.

### Run the checks

From the repository root with the virtual environment active, run the full
suite after setting up the dedicated test database.

```powershell
python -m pytest -q
python -m ruff check .
python -m pip check
git diff --check
git diff --cached --check
```

For a focused check without PostgreSQL or live model calls, see
[the offline evaluation tests](#check-the-setup-offline).

## Deployment and integration status

The Render deployment has served an authenticated classification request
from a local n8n workflow over HTTPS. This verifies one integration case.
Record accuracy and estimated cost separately after a complete evaluation.

For a Render web service, install dependencies with
`python -m pip install -r requirements.txt` and use the following start command.

```sh
python -m uvicorn main:app --host 0.0.0.0 --port $PORT
```

Set the health check path to `/health`. Configure server credentials in the
hosting environment. After deploying, verify the running commit and inspect
a synthetic qualification response for the `usage` field before a full run.

If the service returns HTTP 502, check its deployment events, logs and health
endpoint before repeating a request. Repeating a qualification request can
incur another model charge. The qualification route does not deduplicate
events, persist decisions, create CRM contacts or notify a reviewer.
