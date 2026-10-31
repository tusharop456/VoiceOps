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

# VoiceOps project status

Updated 30 October 2026. **Stage A preserved; Gnani speech, local recording/playback UI and audio batch
runner implemented. Real English synthetic speech loop passed.** Submission is not complete.

## Latest checkpoint (30 October)

BLOCKERS FIRST - FINAL REVISION IS A DRAFT. Gemini confirmed daily free-tier quota exhaustion:
GenerateRequestsPerDayPerProjectPerModel-FreeTier = 500 (HTTP 429), retry delay 51414s. No more API
requests are being made. Final consistent evaluation is incomplete: baseline 14/52, RAG 0/52,
conversations 0/23. Final revised quality scores are WITHHELD, not inferred from earlier code.
See docs/REVISED_MEASUREMENTS.md and outputs/revised-final-20261030/quota_diagnostic_verified.json.
All 177 original frozen files and the original 12-record ticket CSV pass hash checks unchanged.
The complete interim candidate remains separately labelled; it predates the final grounding/citation
repair and is not final metrics. Final source snapshot/hash/configuration are retained for exact resume.

Completed independent work: general handover/delivery/verified-context/date/retrieval/Hindi repairs;
64 offline tests pass, including fresh/staged isolated-environment tests with no provider keys. Fresh
lock-file install, pip check, dataset checks and cached retrieval pass on this Windows machine.
Final structured-citation targeted live check passed 3 affected public questions in 4 API attempts;
other targeted successes/repair errors are preserved separately, never pooled into benchmark scores.
Interim clean audio batch passed one genuine synthetic-input STT/Gemini/TTS turn plus an intentional
corrupt-file failure. Final-code retry passed STT then hit Gemini quota, so final-code complete TTS
validation is pending. No replacement audio or missing answers/scores were fabricated.

Prepared: README/.env.example, complete frozen-flag triage, genuine version-labelled sample_outputs,
four-page visually checked DRAFT report.pdf and allowlisted credential-scanned draft packaging.
User must record demo.mp4 <=120 seconds, supply a real microphone clip for human-ASR validation,
and supply/select/publish the actual public repository URL. Nothing was published or pushed.
Submission is NOT ready until quota recovery/full validation and the user artifacts are complete.
Draft packaging validation PASS: ZIP extracted with matching manifest hashes, no .env/dataset, doctor
PASS, 64 tests PASS and offline UI busy/error test PASS using the fresh venv and external dataset.
All four report pages were rendered and visually inspected. Full original frozen file set/hash audit
and the original ticket CSV remain unchanged. Sequencing note: the interim full rerun began before
the final grounding/citation repairs; its quota usage is not hidden and its scores are not final metrics.

## Earlier preparation checkpoints (historical, superseded by blocker status above)

REVISION / SUBMISSION PREPARATION IN PROGRESS. Original frozen files and measurements remain unchanged;
177-file SHA-256 inventory captured before edits. Read docs/FAILURE_REVIEW.md and the complete flagged-
case triage CSV first: confirmed behavior problems are separated from valid refusal/verification wording,
tool-turn timing and evidence-coverage artifacts. All 23 frozen baseline creations had model_decision
escalate; old controller allowed uncertainty to authorize a real ticket. Revised gates require policy
triggers or an explicit human request. Both modes now share lookup/ticket/calculator capabilities;
RAG adds document retrieval. This revised protocol is not pooled with the historical comparison.
General fixes: policy dependencies, full relevant verified facts, deterministic refund dates/initiation
deadline fallback, bounded source-ID validation, correct DEL-3 advice and localized Hindi refusals.
62 offline tests PASS. Fresh isolated Python 3.12 lock-file installation, pip check, dataset validation,
cached retrieval and 62 tests PASS; staged source with external dataset and no provider keys also passes.
Final clean-environment audio batch: 1 genuine synthetic-input speech success, 1 intentional corrupt-
file failure, correct nonzero exit, valid nonzero PCM WAV; source hash matches revised evaluation.
Final targeted real check (PC009/PQ0027/PQ0046): 6 requests, no errors, stored separately. Earlier
targeted repair attempts/errors retained. Revised full suites are running in outputs/revised-submission-
20261030 with fresh manifests/source snapshot/storage. Final revised metrics are not issued until all
affected suites complete. Human microphone/demo and public repository URL remain user-supplied blockers.

Submission freeze: no new features. Unsupported clock-time delivery claims now require explicit
coverage in supplied context; the controller admits missing information instead of inventing either
availability or a restriction. Policy search found no midnight schedule or regular-hours rule.
54 offline tests PASS, including clock-time grounding and real supplied-ticket isolation/deduplication.
Evaluation CLI now routes each output directory to its own tools/tickets_created.csv and journal;
normal UI/original ticket records remain preserved. Partial failed conversations save completed turns.
Full real runs COMPLETE under outputs/submission-20261030: baseline 52/52 (54 attempts), RAG 52/52
(55 attempts), RAG conversations 23/23 and 96 turns (70 attempts). No failed units, no resume needed.
Strict full question comparison PASS: matching question sets, code/prompt/dataset/model/settings.
Question heuristic decision match baseline/RAG 11.54%/76.92%; include proxy 21.15%/73.08%; exclude
proxy 100%/100%; context-section recall 0%/78.01% (47 evidence-eligible questions).
Conversation heuristics: decision 91.67%, include 84.38%, exclude 100%, exact tool match 94.79%,
context-section recall 38.19% (includes deterministic verification turns). None is overall accuracy.
Major blockers: date-specific refund questions answered with generic ranges; retrieval coverage gaps;
Hindi fallback refusals in English; verified refund context not fully used (PC009); voucher handover
policy mismatch (PC016); delivery suggestions needing entailment review (PC012). Question review flags
50 baseline/25 RAG cases; conversation review flags 69 turns. These flags are not semantic failure counts.
Audited real ticket stores: baseline 23, RAG questions 3, conversations 7 records, each exactly matching
its created=True events. Original supplied CSV remains 12 records, byte-for-byte unchanged. Source
snapshot hash matches the manifest. See docs/SUBMISSION_MEASUREMENTS.md and ticket_and_source_audit.json.
Model gemini-3.5-flash-lite, temperature 0, 8s interval, 45s timeout, up to 3 attempts; explicit budgets
300/350/600 respectively. Resumable command: python -u -m tests.submission_run. Exact src/run.py and
requirements snapshot retained there. Only completed, recorded measurements are reported.
One requested real Gnani TTS check PASS: corrected saved Hindi refund text, timbre-v3.0/Shivani,
one API attempt, 8.16-second mono16k PCM16 WAV, nonzero RMS. File:
outputs/submission-20261030/speech/refund-hi.wav; metadata/evidence in speech/check.json.

## Earlier checkpoints (historical; current results above supersede pending counts)

Refund-language follow-up: general instructions preserve business-day units and the refund-initiation
starting event in English/Hindi/Hinglish. General timing questions ask only payment method, unless a
specific lookup needs order details. Natural introduction: “मैं ZentroMart का AI सहायक हूँ।”
Context-gated validation uses REF-2 only when actually supplied, allows one model revision with the
same context, then fails closed if qualifiers/clarification remain invalid. No fixed refund answer
was added. Spoken-text formatting retains the qualifiers; actual Gnani speech was not rerun here.
Offline regression includes missing qualifiers in three languages, Wallet hours, context boundary,
unnecessary item/order questions and an agent correction preserving actual evidence.
Results: 52 offline Python tests PASS. Real Gemini targeted Hindi/English/Hinglish regression PASS,
five requests total including bounded revisions, gemini-3.5-flash-lite. All three cited actual supplied
REF-2, kept qualifiers in final/spoken text and made no tool calls. Artifact:
outputs/refund-language-8c90b4b0-25ab-49b8-a50d-d7d1dedbd380.json. No Gnani requests in this follow-up.

Request-budget/UI follow-up: inspected and retained --max-requests 20. It means two independent
process-wide attempt caps: Gemini 20, Gnani STT+TTS combined 20; retries/failures count, sessions share
counters. Adapter exhaustion prevents further calls to that provider, preserves server availability
and surfaces a failed stage. Clarified local-budget messages and operator recovery; retained TTS-only
retry semantics. Fixed an audio conversion double-click gap and disabled retry controls while busy.
New-session initialization also disables submissions until ready. Verification: 49 Python tests PASS
and tests/ui_busy.cjs PASS (offline fake DOM/network). No provider API calls or evaluations run.
See docs/SPEECH.md for exact counting, partial-turn exhaustion and provider quota distinctions.

UI loading follow-up: reproduced single-threaded HTTPServer blocking on an idle browser connection
(ReadTimeout; immediate HTTP 200 after closing that connection). Process was alive and startup finished.
Changed to ThreadingHTTPServer with 15-second idle socket timeout; a nonblocking processing lock still
serializes agent/tool calls and returns 503 for concurrent turns. Assets/session initialization stay
responsive while a turn runs. Added startup progress messages. All 16 targeted offline speech/UI tests
pass, including two new idle-connection/slow-turn regressions. Restarted and verified browser renders
“New conversation ready.” No evaluations or provider API requests were made during this diagnosis.
The earlier 47-test full-suite result remains historical; this follow-up ran the 16 targeted tests only.

- GNANI_API_KEY is configured in the existing local .env and worked for real STT/TTS. No key printed.
- 47 offline tests PASS, including the previous 33 tests, speech formats/limits, API contracts,
  failure isolation, ordered manifests, proof redaction, HTTP isolation and TTS-only retry protection.
  Cached multilingual retrieval smoke, pip check and compileall PASS.
- Matched genuine comparison: outputs/20261030-baseline-final and outputs/20261030-rag-final, identical
  PQ0002–PQ0006, gemini-3.5-flash-lite, temperature 0, same code/prompt/dataset hashes. Five Gemini
  requests per arm, no API failures. Input whitelist excludes gold; scoring runs after Agent.respond.
  Baseline/RAG decision match: 20%/100%; include proxy: 20%/80%; exclude proxy: 100%/100%.
  RAG section recall 100% over the four questions with gold evidence. These are heuristic proxies,
  not semantic accuracy or full evaluation scores. Full practice runs remain pending.
- The first comparison (outputs/20261030-*-smoke) exposed a callback guard matching “call” within
  “typically”. Word boundaries and a regression test fixed it; the final matched run includes the fix.
  Original API outputs remain unchanged. PQ0004 still invents an unsupported midnight-delivery restriction
  in BOTH RAG runs despite passing the decision-label score. This is a known remaining semantic failure.
- Real speech loop PASS: timbre-v3.0/Shivani synthetic input → prisma-v3.0 STT → existing Gemini RAG
  agent → Gnani TTS WAV. One Gemini / three Gnani requests; output 11.2 seconds, PCM16 mono16k with
  nonzero samples. Transcript misspelled the brand as “Zentromat”, but retained the question.
  Record: outputs/20261030-speech-smoke/74041bef-ed10-4764-b51b-bea2b107de24/smoke.json.
- Initial TTS WAV validation FAILED because of streaming length sentinels. Exact-header finalization
  fixed it without changing samples; original failure preserved. No alternative speech service used.
- Real batch: valid synthetic clip PASS, corrupt WAV intentionally FAIL, processing continued.
  outputs/20261030-live-audio-batch/6595fce8-7dc1-4c2d-967b-8ad5029f4dbb-batch.json: one success,
  one intentional failure, exit 1. Success saved text, WAV, retrieved evidence and machine-readable record.
- UI backend and browser rendering checked; real text→Gemini→Gnani audio control works. Sandboxed UI
  initially failed network access (outputs/ui); network-enabled UI worked (outputs/ui-live, ui-final).
  Final browser check displayed the correct wallet timeline and Play changed to Pause successfully.
  Human microphone capture and subjective listening remain UNTESTED; no human recording supplied.
- Earlier live English/Hinglish duplicate-ticket regressions are preserved and pass offline again.
  No new live damage-ticket sequence was run this turn. No ticket records or journal entries deleted.
- The real baseline evaluations created eight human-review tickets (five initial, three final) for
  independent evaluation sessions. created=True tool traces and the supplied CSV confirm these writes.
  CSV now has 12 records: four preserved earlier records plus eight evaluation records. RAG/speech
  smoke checks created none. These side effects are retained; the comparison was not a dry run.

Speech commands: run.py speech-smoke / voice / batch / retry-tts / ui. Official docs, recording instructions
and limits: docs/SPEECH.md. Packaging, clean-machine setup, report, demo and publication remain pending.

Latest investigation: two original successful ticket creations confirmed in journal AND CSV, preserved.
Current intent is separate from stored damage facts; session issue tickets are reused; source context and
supporting evidence are labelled separately. See docs/DAMAGE_INCIDENT.md for exact IDs, causes and traces.
English and Hinglish live regressions passed with six Gemini requests and one ticket per session; repeated
replacement requests reused that ticket. Final deterministic wording/metadata changes were checked offline.

## Implemented

- Python 3.12 environment, requirements plus tested lock file, .gitignore, .env.example, safe dataset
  extraction/discovery/validation, Windows instructions and architecture notes.
- Official google-genai adapter: explicit model selection, visibility separate from generation,
  timeout, pacing, bounded exponential retry, Retry-After handling and request budgets.
- Real multilingual sentence-transformers embeddings, 154 section/catalog records, NumPy cosine
  retrieval with lexical support, pinned model revision and document/model-sensitive vector cache.
  Metadata and exact context sources retained; policy authority and legacy scope handled explicitly.
- Agent.respond with session/order isolation, one verification retry, real supplied tool calls,
  private-field filtering, proof redaction and durable ticket deduplication. Verified order state,
  selected item, issue, pending question and follow-up context stay in the current session.
- Fixed-date business-day helpers, versioned/festive return windows, refund dates and Decimal money
  calculations. Pure calculators for general date/money questions; no order-mutating capabilities.
- Baseline/RAG CLI, 52-question and 23-conversation/96-turn evaluation, input whitelisting,
  post-generation gold scoring, semicolon/slash conventions, separate retrieval/decision/tool/proxy
  scores, redacted outputs, manual-review failures, resumable units and strict comparison manifests.

## Observed checks

| Check | Result |
| --- | --- |
| Supplied validate_dataset.py | PASS: 9 CSVs, 21 KB docs, keys/math/evidence/verification checks |
| Supplied-file integrity | PASS: all 37 extracted files match original ZIP bytes |
| Offline unittest suite | PASS: 54 tests; real supplied tools run in temporary test storage |
| Real local embedding index | PASS: 154 records; downloaded actual weights, no API key |
| Cached retrieval with HF_HUB_OFFLINE=1 | PASS: English, Hindi, Hinglish, policy-version and catalog smoke queries |
| Full 52-question retrieval-only run | Completed: mean section recall 72.70%, precision 12.04% across 47 questions with gold evidence |
| google-genai option compatibility | PASS: SDK accepts timeout and disabled internal retry configuration |
| pip check | PASS: no broken requirements |
| Python compileall | PASS |
| Missing-key check-llm | Correctly exits NOT RUN; no API request or fabricated result |
| Real Gemini generation | PASS: gemini-3.5-flash-lite, six requests in the targeted live regression; visibility-list check not run |
| Full baseline/RAG/conversation practice runs | COMPLETE: 52+52 questions and 23/96 conversations/turns; see frozen measurements and blockers |
| Real Gnani STT/TTS | PASS: English synthetic loopback and corrected Hindi TTS; human/multilingual STT pending |
| Second clean-machine installation | PENDING; local installation succeeded |
| Speech UI/audio batch | Implemented; real synthetic batch and UI text/TTS checked; microphone pending |
| Report/demo/public repository | PENDING; submission work |

Tests use explicitly labelled fake model fixtures only under tests/. Their temporary outputs are deleted;
they are not sample outputs, real API checks or accuracy scores. No report measurements were invented.

The genuine pre-fix retrieval-only records are in outputs/retrieval-questions.json. They are historical,
not measurements of the updated damage retrieval logic. This measures initial
stateless retrieval, not generated answers or final agent context after tool/calculator dependencies.
Five questions without gold evidence are excluded from recall/precision means. Missing sections are
retained per question for review. Broad top-10 retrieval plus policy dependencies trades precision for
coverage; recall is imperfect and should be improved through generic retrieval changes after inspection.
This is not a baseline/RAG answer comparison or proof of speech support.

Environment: Python 3.12.14; google-genai 1.75.0; sentence-transformers 5.7.0; NumPy 2.5.4;
python-dotenv 1.2.4. Complete installed versions: requirements-lock.txt.
Embedding model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2.
Revision: e8f8c211226b894fcb81acc59f3b34ba3efd5f42.
Vector fingerprint: 586f4cc812cb91fc3311d1088679b011ef277b4f9ea4331a138157b73c98be5f.

## Files and continuation

Application: run.py and src/{config,dataset,llm,retrieval,policy,tool_adapter,agent,evaluation}.py.
Tests: tests/test_offline.py and tests/retrieval_smoke.py.
Documentation: README.md, docs/ARCHITECTURE.md, NEXT_STEPS.md and this file.
Local generated resources: .venv/, .cache/, data/ and scratch/ (gitignored).
Original supplied files remain unchanged. No repository was published or pushed.

Resolved setup failures: sandbox DNS restrictions required approved network access for package/model
downloads; initial venv pip bootstrap also required approval. A diagnostic Hindi print initially used
Windows cp1252; the CLI and retrieval smoke runner now explicitly use UTF-8. Long-section tokenizer
warnings were avoided by explicit segmented encoding. These are not outstanding live API failures.

Remaining uncertainty: remaining quota and broader multilingual generation quality; full policy
coverage and paraphrased unsafe claims need live/manual review. Regex checks are not a proof of semantic
correctness. Include/exclude scores are explicitly proxies. Run one CLI/evaluation process per journal;
an uncertain ticket write must be reconciled rather than blindly retried. See NEXT_STEPS.md.
