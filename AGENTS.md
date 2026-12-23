# Working on the lead intake API

Read the [overview](README.md), [architecture](docs/ARCHITECTURE.md) and [delivery status](docs/PROJECT_STATUS.md) before planning a change. Verify the relevant code and tests in the current checkout. Status notes describe a particular revision.

## Workflow

- Check `git status --short --branch` before editing. Preserve unrelated changes. Work on a dedicated branch from an up-to-date `main`. Keep commits focused on one feature or fix.
- Use the existing virtual environment and dependencies. Follow [local setup](README.md#try-it-locally) for a fresh checkout. Keep changes small enough to review alongside their tests.
- Update the README when setup, usage or the public contract changes. Update architecture for new data flows and status for verified milestones. Separate implemented behaviour from plans.
- Run the relevant checks locally before pushing. Inspect the staged diff and name any tests you could not run. Use a pull request for integration.

## Where to make changes

| Change | Start here | Check with |
|---|---|---|
| Intake, headers or mock enrichment | [main.py](main.py) | [test_main.py](test_main.py) |
| Single-message routing and fallback | [main.py](main.py), [lead_schemas.py](lead_schemas.py) | [test_api_qualification.py](test_api_qualification.py), [test_lead_schemas.py](test_lead_schemas.py) |
| Prompt, SDK handling or batch validation | [qualify_lead.py](qualify_lead.py) | [test_qualify_leads.py](test_qualify_leads.py) |
| Scoring, reports or cost estimates | [evaluate_leads.py](evaluate_leads.py), [usage_tracking.py](usage_tracking.py) | [test_evaluation.py](test_evaluation.py) |
| Spreadsheet output | [export_leads.py](export_leads.py) | [test_export_leads.py](test_export_leads.py) |
| Schema, repositories or transactions | [database](database/) | [database tests](tests/) and [fixtures](tests/conftest.py) |

## Contracts to preserve

- Keep the two POST operations independent unless the requested change explicitly connects them. Preserve response fields and HTTP behaviour for existing callers. Cover any intentional contract change with tests and an updated example.
- Test invalid input and incorrect authentication without a model call. Keep `other` on the review path. Test both a usable suggestion requiring review and a handled failure with `qualification: null`. An HTTP 200 alone never authorises a CRM write.
- Treat lead text as untrusted input. Keep customer data, live credentials, headers and raw provider errors out of examples, logs and commits. Keep `.env` private and use placeholders in `.env.example`.
- Use parameterised SQL. Keep lead creation and its first event in one transaction. Preserve rollback and duplicate behaviour. A duplicated inbound ID in PostgreSQL does not make a downstream API call safe to repeat.
- Keep model calls mocked in automated tests. Use synthetic messages for demonstrations. Run paid evaluations and change CRM records only when the task calls for them.
- Keep evaluation labels independent of the prompt. Tune on development cases. Preserve earlier run records when reporting improvements.

## Verification

From the repository root in PowerShell, run these checks without a database or provider key.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe evaluate_leads.py dev
.\.venv\Scripts\python.exe evaluate_leads.py eval
```

The root test modules use mocks. The `tests/` directory contains 16 PostgreSQL tests in this revision. For the full suite, first verify the host and database in `TEST_DATABASE_URL`. The cleanup fixture truncates both tables and resets their identity counters. Use only a [dedicated disposable database](docs/ARCHITECTURE.md#local-postgresql) named `lead_intake_test_db`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Run `git diff --check` before staging. Stage only the intended files. Then run `git diff --cached --check`, `git diff --cached --stat` and `git status --short --branch`. Exclude generated reports, local workspace settings and credentials.

For a requested live evaluation, verify the target first and follow the [evaluation procedure](docs/PROJECT_STATUS.md#repeat-the-evaluation). The [connection probe](check_openai_connection.py) also makes a live request and explicitly loads `.env` with `override=True`, unlike the web app.
