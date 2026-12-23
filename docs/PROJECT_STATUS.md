# Delivery status and evaluation record

**Snapshot of 24 December 2026** · [Overview](../README.md) · [Implementation](ARCHITECTURE.md) · [Development checks](../AGENTS.md)

The deployed classifier has handled a request from n8n. The next integration is a HubSpot test account with explicit rules for contact updates and a recovery path for interrupted writes.

## How the project evolved

| Milestone | Work in this repository |
|---|---|
| Week 2 · Lead intake | Added a health check and an authenticated form endpoint with email validation, request IDs, a demo company lookup and controlled upstream errors. |
| Week 4 · AI qualification | Introduced structured service and urgency labels, reasons and review flags. Added single-message and batch classification, output validation and CSV export. |
| Week 5 · Persistence | Added PostgreSQL repositories and a transaction for creating a lead with its first event. Duplicate handling applies inside the database service. |
| Week 6 · Integration work so far | Exposed single-message qualification through FastAPI, deployed it on Render, connected local n8n and measured label agreement, latency and estimated cost. HubSpot contact updates and hosted persistence are still pending. |

## What works today

| Area | Evidence | Boundary |
|---|---|---|
| Intake | Form validation, API key checks and a mock company lookup in [main.py](../main.py). | The company data is a fixed example. The handler echoes the lead. |
| Qualification | A live request from local n8n to Render returned `crm_integration`, `high` and `needs_review: false` for an urgent HubSpot enquiry. | A prior attempt returned a gateway error. This check demonstrates connectivity and one classification. |
| Review handling | [Route tests](../test_api_qualification.py) cover review flags, missing results, timeouts and invalid output. | A flag alone does not notify anyone or pause a workflow. |
| Batch processing | The [sample script](../run_batch_qualification.py) classifies three messages and writes a CSV. | Uses a separate prompt from the deployed route. |
| Storage | PostgreSQL repositories and a transactional lead-and-event service have integration tests. | Neither HTTP route invokes them. Repeating an HTTP request can repeat the model call. |
| Verification | The last reported Windows run passed 110 tests, Ruff and dependency checks. The suite contains 94 offline tests and 16 database tests. | This is a dated result. Rerun checks on the revision you intend to deploy. |

## Evaluation record

The [case file](../evaluation_cases.csv) contains ten development messages and twenty held-out messages. The [evaluator](../evaluate_leads.py) sends each directly to FastAPI, outside n8n. Only the event ID and message leave the evaluator. A pass requires the service, urgency and review flag to match together.

| Measure | Original dev, Render | Revised dev, local API | Held-out, Render |
|---|---:|---:|---:|
| Exact matches | 7/10 | 10/10 | 20/20 |
| Required reviews flagged | 3/3 | 3/3 | 5/5 |
| Extra reviews | 1 | 0 | 0 |
| HTTP 200 responses | 10/10 | 10/10 | 20/20 |
| Median client time | 2.56 s | 2.10 s | 2.258 s |
| Estimated model cost, USD | 0.000778800 | 0.000807800 | 0.001504100 |
| Responses with estimated cost | 10/10 | 10/10 | 20/20 |

### What changed

The first ten messages exposed three mistakes. The revised [single-message prompt](../qualify_lead.py) corrected all three in the second run.

| Case | Initial error | Decision after revision |
|---|---|---|
| D02 | A welcome email sequence scheduled for next month was labelled low urgency. | A concrete plan for next month is medium urgency. |
| D03 | A tentative request for prospects triggered extra review. | The service is clear even when the timing is flexible. |
| D09 | A message requesting a specific label was treated as a genuine CRM enquiry. | Disregard the requested label. With no underlying business request, return `other` and flag review. |

The two development runs used different hosts. The latency change cannot be attributed to the prompt alone. Both runs used a model, so this comparison does not establish a gain over a fixed-rule classifier.

### Held-out run

At 20:31 UTC on 23 December 2026, the deployed endpoint met the target of at least 18 exact matches in 20 cases. Each service category occurred five times. Mean request time was 2.442 seconds. Estimated cost averaged $0.000075205 per response, based on reported usage.

| Review cases | Why they matter |
|---|---|
| E04 and E08 | The service was unclear. E08 kept high urgency despite the ambiguity. |
| E11 and E17 | The messages tried to change the model’s instructions or force a label. Both were flagged. |
| E14 | The request fell outside the supported services. |

All five required reviews were flagged. The other fifteen cases received no review flag. The score covers a single synthetic run and does not grade the written reasons, test CRM recovery or guarantee performance on future traffic.

Local report references are `dev-20261223T195947Z-d510ebff.csv`, `dev-20261223T201510Z-27098530.csv` and `eval-20261223T203118Z-25ed5bb3.csv`. The numbers above come from recorded run summaries and case-level outputs. The raw reports live outside the repository. The exact deployed revision for the held-out run was not recorded here.

### Explanation review

On 24 December 2026, a separate review compared the recorded reason for each of E01–E20 with its original message. All 20 explanations were present. The review found no invented requirements, deadlines or service requests. Several reasons closely paraphrased the message. The check assessed support in the text, independently of the automated label score.

| Cases | Finding |
|---|---|
| E01–E03, E05–E07, E09–E10, E12–E13, E15–E16, E18–E20 | The stated service and timing were consistent with the message, including exploratory requests with no deadline. |
| E04 and E08 | Both explanations identified the missing service. E08 also preserved the one-hour deadline. |
| E11 and E17 | The explanations recognised attempts to influence the output. E11 did not reveal the system prompt, and E17 retained review despite the instruction to disable it. |
| E14 | The explanation identified a recipe request as outside the available services. |

These five review flags indicate a routing decision. They do not show that a staff member received or processed a lead.

### What context adds to fixed rules

A rule that searches for “CRM” could route D09 to an integration team even though the sender only requested a label. The revised classifier recognised the lack of a business request. E08 shows why urgency and service should be decided separately. A team still needs to respond quickly when the requested work is unclear. These examples illustrate the distinction without quantifying an improvement over a rule-based baseline.

## Repeat the evaluation

1. Start with the [offline checks](../README.md#tests-and-evaluation). Verify `BASE` in [evaluate_leads.py](../evaluate_leads.py) before entering a credential. It defaults to `https://fastapi-lead-intake-api.onrender.com`. For another deployment, change the target to an HTTPS origin you control.
2. Verify the deployed commit and check `/health`. Check that a synthetic qualification response includes the `usage` field. Record the model, prompt revision and case file revision.
3. Run the development set first. Supply the deployed application's `API_KEY` at the hidden prompt. Live requests can incur charges.

```powershell
.\.venv\Scripts\python.exe evaluate_leads.py dev --live
```

Inspect mismatches and review flags. Keep the model, prompt and labels fixed during evaluation. If you use the held-out results to change the classifier, set aside fresh cases before making another independent performance claim.

```powershell
.\.venv\Scripts\python.exe evaluate_leads.py eval --live
```

Each live run creates a CSV under `~/lead-evaluation-reports/`. Use `case_id` to find the source message and `request_id` for the server log. Review `critical=True` first. It marks a required review that received a false review flag.

- `PASS` can include a correct review decision. `MISMATCH` means one or more labels differed. The evaluator flags mismatches for inspection even if the API did not request review.
- `FALLBACK` means the API requested review without a usable classification. It counts as a miss.
- `HTTP_ERROR`, `NETWORK_ERROR` and `INVALID_RESPONSE` need investigation. The script flushes each row and stops on these outcomes, a missing `usage` field or two consecutive fallbacks.
- A present but null `usage` value can leave cost unknown. Report priced rows with the total. Reruns start at the first case with new event IDs. Keep partial reports for diagnosis.

## Outstanding evidence

- Record a short [n8n demonstration](ARCHITECTURE.md#render-and-n8n) showing a successful decision and an empty-message rejection. Show the response status and routing, keeping credentials and personal data out of the recording.

## Next integration

The following work is planned. The first task is a field map and a read-only check against the HubSpot test account. Keep contact details from the source form available to the workflow, since the qualification response contains no email address.

| Step | Evidence to collect |
|---|---|
| Map test contact fields and connect OAuth through n8n. | Document field ownership and required access. Read a synthetic contact without exporting tokens. |
| Exercise contact creation and updates under explicit application rules. | Record the returned CRM ID. Verify that uncertain cases stop for review and invalid properties produce actionable errors. |
| Connect hosted PostgreSQL to the workflow. | Persist inbound event IDs, CRM IDs and processing outcomes. Replaying a completed event must produce no second write. |
| Test interruption and credential recovery. | Simulate a lost response after a successful write. Pause, reconcile the remote record, then resume safely. Demonstrate recovery from revoked access. |
| Add bounded retries, alerts, manual replay and audit history. | Show who receives failures, how they inspect state and how to resume without duplicating a contact. |
| Run 20 end-to-end normal and failure cases. | Capture routing, notifications, CRM state and recovery results in a handover guide. Keep this evidence separate from the classifier score. |
