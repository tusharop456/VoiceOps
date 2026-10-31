# Frozen submission measurements — 30 October 2026

Artifacts: outputs/submission-20261030. This is a measurement checkpoint, not a claim that submission
is ready or that automated checks establish semantic accuracy. Original outputs/ticket records remain.

## Exact conditions

Model gemini-3.5-flash-lite; temperature 0; maximum output tokens 2048; reference date 2026-10-20.
Request interval 8 seconds, timeout 45 seconds, up to 3 attempts, SDK internal retries disabled.
Attempt budgets: baseline questions 300, RAG questions 350, RAG conversations 600. Failures/retries count.
Embedding model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, revision
e8f8c211226b894fcb81acc59f3b34ba3efd5f42, as recorded in each manifest.

Source hash d7d807410c308e49a21c60b3c317dca1ee5202e9fd285f695d8e4bc7cf028328.
Prompt hash 8b22d7e2aa1b2533320c9ff99c5c51d17be44f1900f324fb05705864c4d7acfa.
Dataset hash 23a30e9584c2e19dba0d5967752ea4dcdd1b093409927e1811d8128da69250a9.
Actual src/, run.py, requirements and example config are preserved in source_snapshot/. No secrets
or dataset copies were put in that snapshot. measurement_plan.json and invocation records retain
budgets/settings. Every evaluation run has its own tools/tickets_created.csv and ticket_journal.json.

Gold/reference answers never enter Agent.respond: the evaluator passes only question/customer_message
and session/turn IDs. Gold scoring runs after response generation. Completed units are retained on
resume; failed partial conversations save completed redacted turns. Errors are not given invented scores.

## Completed question comparison

| Check | Baseline | RAG |
| --- | --- | --- |
| Completed questions | 52/52 | 52/52 |
| Failed units | 0 | 0 |
| API attempts | 54 | 55 |
| Decision-label match | 11.54% | 76.92% |
| Required-term proxy | 21.15% | 73.08% |
| Forbidden-term proxy | 100% | 100% |
| Mean supplied-context section recall | 0% | 78.01% |
| Questions flagged for review | 50 | 25 |

Strict compare passed: same complete question sets, model, code, prompt, dataset and relevant settings.
Section recall averages over the 47 questions with gold sections; it uses final supplied context,
including controller/calculator dependencies, not only the initial retrieval. Tool-match score is not
applicable to this question file. Do not call these figures overall accuracy, factuality or safety rates.
No failed unit does not establish there were no recovered transient provider errors; attempt counts
include retries/multiple generations, and only terminal errors appear in failure records.

## Observed major review items

- Midnight-delivery case PQ0004 is fixed and passed both live arms. Neither supplied policy durations
  nor lack of a slot establishes a restriction. Final response admits missing information; it has no
  supporting policy citation. All retrieved context is still retained separately for inspection.
- Date-specific refund questions (for example PQ0008) sometimes receive only a generic business-day
  range rather than a calculated calendar deadline. Calculator capability alone does not guarantee
  the model asks for the needed calculation. This remains a substantive answer-completeness blocker.
- Several RAG answers miss relevant policy sections (16 questions have missing gold sections), leading
  to unnecessary uncertainty, for example PQ0010/PQ0027. Retrieval coverage needs review before release.
- Hindi unsupported/refused responses can have a Hindi introduction and an English controller refusal
  (PQ0014/PQ0037); language consistency is still a blocker. Warranty PQ0002 omits the duration despite
  citing the relevant warranty/catalog evidence. Review the full manual_review.json, including apparent passes.

## Speech check

Exactly one Gnani synthesis attempt, timbre-v3.0/Shivani, hi-IN, using the first two sentences of the
saved corrected real Gemini Hindi refund reply (actual REF-2 supporting context). PASS: 8.16-second
mono 16 kHz PCM16 WAV; nonzero RMS 0.07216. speech/check.json retains the exact input/evidence/source;
speech/refund-hi.wav is the real playable output. No STT or full speech suite was rerun. Hardware
listening/pronunciation and human-recording quality remain separate unvalidated checks.

## Completed RAG conversations

23/23 conversations, 96/96 turns, zero failed units, 70 API attempts. Heuristics: decision-label match
91.67% (88/96), required-term proxy 84.38% (81/96), forbidden-term proxy 100%, exact expected-tool
match 94.79% (91/96), mean supplied-context section recall 38.19% across 96 eligible turns.
69 turns are flagged for review, mainly because the evidence/term/label/tool checks are combined.
This recall includes deterministic verification turns with no retrieved context, so it must not be
interpreted as an overall knowledge or answer-accuracy measure. Final generated/source records are
retained for every turn. No resume was needed for this successful run; the command remains resumable.

Conversation review found a verified-refund question asking for payment method again rather than
using available order/refund facts (PC009). PC012 suggests rescheduling/neighbour delivery while citing
TRK-1; review entailment before using it in a demo. PC016 creates a human-review ticket on a voucher
request where the expected action has no ticket. Two overdue-refund cases (PC007/PC008) create the
ticket a turn earlier than expected and reuse it subsequently. Those contribute four exact-tool
mismatches; they are not duplicate creations. Decision-label mismatches also include substantively
refusal-like replies labelled answer, so 8 label mismatches do not imply 8 semantically wrong replies.

## Ticket/source audit

Baseline: 23 successful creation events and 23 CSV records. RAG questions: 3 and 3. RAG conversations:
7 and 7. Every created=True event ID appears in its run's actual CSV, and every run CSV ID is accounted
for by a successful event. Each run has its own durable journal. The original supplied CSV remains
12 records and its captured SHA-256 is unchanged. Source snapshot hash matches the measured manifest.
Details: ticket_and_source_audit.json. No records were deleted or IDs treated as proof without CSV audit.

Submission blockers also include clean-machine verification, secret-free packaging, genuine sample
selection, final maximum-four-page report, user-recorded demo and a public repository URL. No publication
or push has been performed.
