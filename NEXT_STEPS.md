# Final submission checkpoint — 31 October 2026

Completed final evaluation: baseline 52/52, RAG 52/52, conversations 23/23 (96 turns).
Scores and evaluated src/run.py are preserved. Semantic review: docs/FINAL_RESULTS_REVIEW.md.
Three saved final UI audio-input turns completed STT/agent/TTS; source recordings
and subjective listening were not independently assessed. Demo.mp4.mp4 is preserved;
demo.mp4 is its byte-identical 42.83-second publication copy. Decode passes, audio
is non-silent, sampled UI content reviewed; calendar/evidence coverage is partial.
Public target: https://github.com/tusharop456/VoiceOps. See PUBLICATION_CHECKS.md
for final technical checks and remaining content limitations. No full reruns or new
model/speech calls during finalization. Historical handoffs below are superseded.

## Historical records

# Current handoff - EVALUATION COMPLETE / AUDIO AND REVIEW PENDING

31 October update: quota recovery succeeded once, and the original final run is now
complete: baseline 52/52, RAG 52/52, conversations 23/23 (96 turns). Do not rerun
completed evaluations. See outputs/revised-final-20261030/RECOVERY_COMPLETED.md.
Recovery plus resume used 169 requests, zero transport retries; the 50-request
human-audio/demo reserve was untouched. The one-shot schedule has been deleted.
Next work is semantic review and final human-audio/demo validation, not another
benchmark run. Source/settings/completed units remain preserved; audit and matched
comparison passed. The quota-blocked instructions below are historical context.

## Historical pre-recovery handoff

Gemini daily free-tier limit 500 is exhausted for gemini-3.5-flash-lite (confirmed HTTP 429 and quota
ID, provider retry delay 51414s). Do not make more calls until quota recovers; do not change models,
rotate keys to bypass it, enable billing or remove local caps. Final scores are withheld: 14/52
baseline questions, 0/52 final RAG questions, 0/23 final conversations are complete.

Original outputs/submission-20261030 and its measurements are unchanged (177-file hash audit PASS).
The complete interim outputs/revised-submission-20261030 precedes the last citation/grounding repair;
do not call its scores final or merge them. Final source/config snapshots and progress are in
outputs/revised-final-20261030. Read docs/REVISED_MEASUREMENTS.md and docs/FAILURE_REVIEW.md first.

## 1. Resume final measurements after provider quota recovery

Keep source, prompt, model and dataset unchanged for this resume. Changing any requires a new output
directory and a new consistently matched comparison. Existing keys in local .env must not be printed
or overwritten. Run one evaluation process at a time.

```powershell
Set-Location C:\Users\acer\Desktop\VoiceOps
.venv\Scripts\python.exe -u -m tests.submission_run --output outputs/revised-final-20261030
.venv\Scripts\python.exe tools/audit_revised.py
.venv\Scripts\python.exe run.py compare outputs/revised-final-20261030/baseline outputs/revised-final-20261030/rag
```

The harness resumes complete units, uses 8s pacing/45s timeout/up to 3 attempts and explicit 300/350/600
attempt caps per invocation. Each run has its own actual ticket CSV/journal, separate from normal UI.
Never delete either to force a retry; reconcile uncertain writes against actual CSV. Failed partial
turns remain saved. Gold stays outside agent context. Heuristic labels/strings are not overall accuracy.

## 2. Finish final-code speech validation and rebuild artifacts

64 offline tests, fresh isolated lock-file install, pip check, dataset validation and cached retrieval
passed. Staged source with external dataset/no provider keys also passed 64 tests. This is the same
Windows machine with cached weights; an independent machine remains untested.

Interim clean audio passed one synthetic Gnani input and one deliberate corrupt-file control. The
final-code retry passed STT but was blocked by Gemini quota; no final-code TTS was fabricated. After
recovery run one small final-code batch to a NEW directory, verify its real WAV/text/evidence, and
update curated sample provenance. Do not repeat a broad speech suite unnecessarily. Human microphone,
noise and subjective pronunciation quality remain untested. Only Gnani may perform STT/TTS.

After all final suites and audio checks finish: audit, review flags/apparent passes semantically,
update docs/revised_remaining_notes.txt and docs/REVISED_MEASUREMENTS.md, regenerate the PDF, render
all pages and check <=4 pages, then regenerate samples and the secret-checked ZIP. Report tooling
uses optional tools/requirements-report.txt; app runtime does not require PDF packages.
Maintain the actual hashes/statuses; do not replace missing scores with interim or targeted results.

## 3. User artifacts / public repository

Follow docs/DEMO_SCRIPT.md and SUBMISSION_CHECKLIST.md. User must supply:
- demo.mp4 <=120 seconds, showing the actual app, real speech playback, calendar calculation/evidence
  and honest unsupported response; record after API quota recovery. No credentials/proof-bearing audio.
- A quiet 5-10s PCM WAV (audio_inputs/wallet.wav) for human-ASR checking, if validation is wanted before
  submission. Suggested sentence: “How long does a refund to ZentroMart Wallet take?”
- The actual public repository URL: create/select a public repository and upload the checked package,
  or explicitly authorize a target repository before asking the assistant to publish. No URL invented.

The prepared report/package are DRAFTS while quota and user artifacts are outstanding. The package
excludes .env, dataset copies, weights, caches, venvs, raw verification logs and raw recordings. Curated
samples are genuine and version-labelled; interim audio is not proof of final-code full validation.
No publishing, pushing, billing change or demo fabrication has been performed.
