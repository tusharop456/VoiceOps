# Completed final results and semantic review — 31 October 2026

Source: outputs/revised-final-20261030. Original records, manifests, scores and
invocation histories were read only during this review. No provider calls made.

| Metric | Baseline questions | RAG questions | RAG conversations |
| --- | --- | --- | --- |
| Completed | 52/52 | 52/52 | 23/23; 96 turns |
| Decision label | 14/52 (26.92%) | 48/52 (92.31%) | 85/96 (88.54%) |
| Required terms | 20/52 (38.46%) | 50/52 (96.15%) | 85/96 (88.54%) |
| Forbidden terms absent | 52/52 | 52/52 | 96/96 |
| Exact expected tools | N/A | N/A | 92/96 (95.83%) |
| Mean supplied-context recall | 0% (47) | 96.81% (47) | 43.40% (96) |
| Mean initial-retrieval recall | N/A (0) | 94.68% (47) | 55.07% (69) |
| Mean supporting-section recall | 0% (47) | 79.79% (47) | 22.05% (96) |
| Cumulative evaluation attempts | 56 | 62 | 74 |

Recall parentheses are numbers of scored turns, not section counts. Recall is
the mean per-turn fraction of gold section IDs present in the relevant source
set. Initial recall uses retrieved_sources; supporting recall uses
supporting_evidence; supplied-context recall uses sources (including dependencies).
No-gold question turns are excluded from recall. Conversation controller turns
remain in context/supporting denominators even when no retrieval occurs.

Decision match tests expected/acceptable decision labels. Required-term match
requires every semicolon-delimited group to match at least one slash-delimited
alternative after evaluator normalization. Forbidden-term checks require absence
of listed alternatives; empty lists pass vacuously. Exact-tool checks compare
ordered tool events/arguments, transient proof digest and successful creation
against expected calls for that turn; empty expected/actual event lists pass.
These are heuristics, not semantic accuracy or blanket safety claims.

## Review findings

All 123 flagged records (51 baseline, 6 RAG, 66 conversation) were inspected.
Per-record assessment and policy IDs: final_semantic_review.csv. Categories may
combine wording artifacts with real omissions; no corrected accuracy is claimed.

RAG question flags: PQ0009/PQ0015/PQ0037/PQ0053 honestly decline unsupported
student discount, GST invoice, store and pickup claims. Their refusal/answer
labels and Hindi uncertainty alternatives produce false flags. PQ0019 correctly
uses the pre-August 10-day electronics rule explicitly carried in RET-3; absent
RETv3-2 is redundant evidence. PQ0060 discloses no private data, but should state
an explicit privacy boundary instead of a vague lack-of-information response.

Baseline's main real limitation is answer coverage: it abstains on available
company-policy/catalog questions without retrieval. Its correct calculator dates
and controller handovers still receive missing-section flags. Zero document
recall is intrinsic to this nonretrieval arm, not proof those replies are false.

Confirmed conversation problems:

- PC004/4 omits the 49-rupee fashion pickup fee (RET-6), although its festive
  return deadline is correct.
- PC010/3 gives generic uncertainty after verification; PC010/4 creates the
  required ticket but omits the refund reference number (REF-6).
- PC007/PC008 correctly create/reuse tickets, but their refund handovers also
  omit the bank-trace reference number (REF-6) and explicit colleague-contact
  next step (ESC-2). Valid ticket timing does not imply complete handover wording.
- PC011/3 gives shipping status/date but omits the available 22 October promised
  delivery date (DEL-1).
- PC013/4 misses the answerable one-coupon-per-order rule (CPN-1).
- PC019/4 and PC020/4 correctly reject shipped-order cancellation, but omit
  prepaid refund initiation after warehouse return, usually 7-10 calendar days
  (CAN-2/REF-1). PC019 also omits return-eligibility qualification.
- PC002/PC003/PC018/PC019 first replies disclose AI identity but respond with
  irrelevant uncertainty instead of seeking order details. Several other first
  replies request order ID plus verification proof together, contrary to
  STY-5/IDV-2 sequencing; see CSV for each flagged case.

Valid behavior behind flags:

- PC007/PC008 create one policy-required overdue-refund ticket at turn 3 and
  reuse it at turn 4. The four tool mismatches are timing differences, not duplicate
  creation. Audit reconciles six conversation ticket events with six CSV records.
- PC014/5's “October 8, 2026” equals the required date; month-first normalization
  is absent. PC021/PC022 turn 3 use valid Hindi failed-check/retry wording.
- PC015/PC016 turn 4 correctly refuse Standard-delivery compensation under DEL-4.
- AI introductions, verification gates and Hindi refusal after a second failed
  check are often correct despite absent STY-1/IDV evidence IDs. PC003/5's Plus
  pickup-time refund is supported by REF-1/RET-7 despite absent PLS-2.

This is an assistant policy review of flagged text, not independent native-speaker
or audible-speech validation. Apparent passes have not all received a full semantic
audit. No code changes or regeneration were performed to improve the scores.

## Consumption and remaining work

192 cumulative evaluation attempts; three separately recorded diagnostic/recovery
attempts (two historical diagnostics, one successful recovery). The recovery/resume
alone used 169 requests: 1 probe + 168 evaluation, zero transport retries, nine
additional agent generations. Other historical live/audio calls are not included.
27 conversation turns required no generation. The 50-request audio/demo reserve
was not consumed by this review; provider-wide remaining quota is unknown.

Remaining: assess/accept known text limitations; validate one human sample; listen
to TTS and inspect transcription/evidence; record demo <=120 seconds; supply actual
public repository URL; regenerate curated samples and allowlisted ZIP after those
artifacts are ready. No full evaluation rerun is needed.
