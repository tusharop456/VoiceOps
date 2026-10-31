# Final revision: evaluation complete; review and audio pending

31 October recovery update: final baseline 52/52, RAG 52/52 and conversations
23/23 (96/96 turns) are complete in outputs/revised-final-20261030. The single
recovery probe and resumed evaluation consumed 169 requests (1 + 168), with no
transport retries. Cumulative final evaluation attempts are 192. Nine additional
generations were part of the unchanged agent flow. Audit and matched comparison
passed; semantic review and final human-audio/demo validation remain pending.
See ../outputs/revised-final-20261030/RECOVERY_COMPLETED.md for the completion
ledger. Preserve these results; do not rerun the historical resume commands below.

## Historical pre-recovery measurements and methodology

Gemini confirmed HTTP 429 daily free-tier exhaustion for unchanged gemini-3.5-flash-lite:
GenerateRequestsPerDayPerProjectPerModel-FreeTier, value 500, retry delay 51414 seconds.
Evidence: outputs/revised-final-20261030/quota_diagnostic_verified.json. No key/model switch, billing
change or quota bypass was attempted. Local attempt budgets do not replenish provider quota.

| Final-code suite | Completed | Evaluation attempts | Final quality metrics |
| --- | --- | --- | --- |
| Tool-augmented baseline questions | 14/52 | 18 | PENDING |
| RAG questions | 0/52 | 3 | PENDING |
| RAG conversations | 0/23 (0/96 turns) | 3 | PENDING |

Diagnostic/audio attempts are separate. Raw partial summaries are genuine progress, not final scores.
The strict final comparison correctly fails because completed sets differ. No missing score is invented.
All 177 captured files in outputs/submission-20261030 are unchanged, including its source snapshot.
The complete interim candidate in outputs/revised-submission-20261030 predates the last grounding/
citation repairs. Its scores are not substituted for final-code measurements or pooled with originals.

## General repairs and methodology

- Ticket creation requires policy/controller reasons or an explicit human request. All 23 frozen
  baseline ticket-creating replies had model_decision=escalate. Both arms had real lookup/ticket access;
  uncertainty plus the old permissive gate caused many creations. Not every ticket was unjustified:
  actual ESC-1 triggers must be checked individually.
- Revised modes share verification, lookup, supplied ticket semantics, deterministic calculators and
  policy gates. RAG adds document retrieval. Baseline is tool-augmented/nonretrieval, not knowledge-free:
  calculator facts can contain policy-derived values. See docs/FAILURE_REVIEW.md for the original confound.
- Known caller/verified dates and refund methods trigger deterministic calendar calculations before
  generation. One bounded correction is allowed; missing known dates can be rendered from actual
  calculator facts with calculator evidence. No practice answers or IDs drive response logic.
- DEL-3 failed-attempt/SMS advice is distinct from TRK-2 missing-parcel neighbour checks. Necessary
  refund/return/delivery/cancellation sections and public-SKU damage dependencies are supplied.
- Hindi fallbacks are localized. Absent coverage is not a negative availability policy. Structured
  output constrains citations to actual context IDs; semantic entailment still requires validation/review.

All frozen review flags have triage groups in docs/frozen_case_triage.csv. Valid refusal wording,
Hindi retries, earlier-but-deduplicated tickets and style/evidence coverage flags are distinguished
from observed behavior defects. Mixed cases remain subject to semantic review. Gold/reference answers
never enter generation, retrieval, calculations or validation; evaluator input is message-whitelisted.

## Actual validation

64 offline tests PASS in the working environment and fresh/staged environment. Final targeted live
records in outputs/revised-targeted-3d8a4204-fbc5-4952-82fa-f7a18efe3718 completed three affected public
questions with four attempts and no execution errors: calendar timing, honest unknown-benefit response
and actual return-policy citations. Other targeted order/refund/delivery/voucher checks and repair
failures remain in separate revised-targeted directories. Targeted samples are not benchmark metrics.

A fresh Python 3.12.14 venv installed requirements-lock.txt without system site packages. pip check,
dataset validation, cached multilingual retrieval and offline tests passed. Staged source with external
dataset/no provider keys passed doctor and 64 tests. This is the same Windows machine with reused
embedding weights; an independent machine is untested.

Interim clean audio batch passed one genuine synthetic Gnani clip through STT/Gemini/TTS; one corrupt
file failed locally and processing continued. The final-code retry in outputs/final-clean-audio-batch
passed STT then hit Gemini quota. Final-code TTS is PENDING, with no fabricated audio. Curated audio
is explicitly labelled interim and the final failure is included separately. Human microphone/noise
and subjective pronunciation quality remain untested.

## Resume after quota recovery, keeping source/model/settings unchanged

```powershell
Set-Location C:\Users\acer\Desktop\VoiceOps
.venv\Scripts\python.exe -u -m tests.submission_run --output outputs/revised-final-20261030
.venv\Scripts\python.exe tools/audit_revised.py
.venv\Scripts\python.exe run.py compare outputs/revised-final-20261030/baseline outputs/revised-final-20261030/rag
```

The harness uses --resume, eight-second pacing, 45-second timeout, up to three attempts, and explicit
300/350/600 per-invocation budgets. Complete suites are retained without rewriting. Incomplete replay
uses the same durable issue keys. Never delete CSV/journal to retry. Any code/prompt/dataset change
requires a new directory; never combine old/new scores.

After completion rerun one final-code audio batch to a new directory, verify WAV/text/evidence,
update sample provenance, audit, regenerate the report and rebuild the package. Optional PDF authoring
dependencies are in tools/requirements-report.txt; no PDF dependency is needed to run the app.

User must supply demo.mp4 <=120 seconds, a human microphone clip for human-ASR validation, and the
actual public repository URL/publication step. See docs/DEMO_SCRIPT.md. No video, author identity,
repository URL or missing score is fabricated. The four-page report and ZIP are intentionally DRAFTS.
