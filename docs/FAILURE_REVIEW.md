# Frozen-run review and revised comparison protocol

The original outputs/submission-20261030 files are immutable. A SHA-256 inventory was captured before
edits in scratch/frozen-submission-hashes.json; the submission preparation check verifies every file.
This review is post-generation and never enters model context. No practice reference answer is used
to construct responses, retrieval, calculations or policy decisions.

## Confirmed behavior problems

| General cause | Frozen examples | Repair / validation |
| --- | --- | --- |
| LLM escalation accepted as tool authority | Baseline 23 tickets, voucher PC016 | Only controller policy triggers/explicit human requests authorize tickets in either mode; uncertainty offers help |
| Retrieval missed essential dependency | PQ0010, PQ0027, refund/date questions | Intent-based public policy dependencies for refund, delivery, cancellation, pickup/returns; no IDs or expected answers |
| Needed calendar calculation not requested | PQ0008, PQ0022, PQ0029, PQ0033, PQ0059 | Unambiguous caller initiation date + method invokes deterministic calculator; verified refund facts are computed before generation |
| Verified context ignored | PC009 | Refund initiation/method/receipt dates and pickup initiation deadline carried explicitly; validate answers use available dates rather than ask again |
| Delivery suggestion exceeded policy | PC012 | DEL-3 supplied explicitly; no leaving with neighbours; TRK-2 neighbour checks are only for already-delivered missing parcels |
| English controller fallback after Hindi introduction | PQ0014, PQ0037 | Localized fallback via session language |
| Needed qualification/completeness omitted | PQ0002 warranty duration, return windows | Grounding/answer completeness instructions and broader dependency coverage; remains subject to semantic review |

Actual policy support: ESC-1 lists seven handover triggers; ESC-2 requires a ticket before handover.
DEL-3 permits up to three delivery attempts and SMS rescheduling after a failed attempt. TRK-2 asks
customers to check neighbours for an already-delivered missing order, not to arrange neighbour delivery.
DEL-4 allows the stated late-Express fee credit, no other compensation. REF-1/REF-2 and the holiday
table determine initiation and receipt dates. These are supplied documents, not practice labels.

## Heuristic-only or mixed mismatches

- PC015 and PC020 contain refusal-like final wording but are labelled answer rather than refuse.
  That is a decision-label mismatch, not proof the underlying advice is wrong. Do not count it as
  a semantic failure without reviewing the actual policy/response.
- PC007/PC008 create one overdue-refund ticket during verification completion and reuse it on the
  next turn. The gold expects creation a turn later. Four exact-tool-turn mismatches therefore do
  not establish duplicate tickets. Both successful events and actual CSV records confirm one per case.
- PC021/PC022 say verification failed and request the allowed retry; valid Hindi wording can miss
  literal must-include strings. Judge verification attempts and privacy from events, not substrings.
- Evidence recall on deterministic identity-gate turns can be zero because the controller does not
  retrieve documents. That is a measurement-coverage artifact, not necessarily an answer defect.
- PC003/PC004 return eligibility is answered, but the stated window/qualification may be omitted.
  This is mixed completeness/wording review, not safely classified as wholly correct or incorrect.
- All remaining flags need case-level review; neither a matching string nor an unmatched synonym
  settles semantic correctness. Apparent passes must also be sampled.

## Why baseline created 23 tickets

The frozen baseline was an active agent, not a read-only language model. Both arms could call the
real supplied lookup_order and create_ticket. Baseline had no retrieved policies and no calculator
tool, while RAG had retrieval and calculators. The model often selected decision=escalate when unsure;
the old controller trusted that decision even when ESC-1 did not require handover. Each independent
question session could therefore create a real synthetic ticket. The 23 created=True events were
reconciled against the isolated baseline CSV; none was inferred merely from displayed IDs.

The old comparison thus measured a bundled system difference (retrieval plus calculator availability
and an overly permissive tool gate). It is preserved as historical, not presented as a clean RAG ablation.

## Revised tool-matched comparison

Both modes now share verification, lookup_order, supplied create_ticket semantics, deterministic
policy calculators, public-catalog safety gates and the same controller escalation/privacy constraints.
Only RAG supplies retrieved company-document text. Baseline receives actual verified/tool/calculator
facts and may learn policy-derived values from those tools: label it a tool-augmented nonretrieval
baseline, not a knowledge-free pure LLM. Neither mode can execute refunds/cancellations/replacements.
Uncertainty alone cannot authorize a ticket. Same-session/issue deduplication and durable journals
remain active. Each evaluation directory has its own CSV/journal, separate from normal UI records.

Revised runs use fresh output directories and the unchanged gemini-3.5-flash-lite model. Do not mix
records, aggregate scores or manifests with the frozen runs. Scoring v2 retains literal term/decision/
exact-tool checks and adds denominators, initial retrieval recall (only retrieval-bearing turns), and
supporting-section recall separately from total supplied-context recall. These are all heuristics;
supporting citation presence does not prove entailment. No semantic accuracy score is claimed.

Final revision also recognizes crack/torn damage consistently, supplies RET-4/DEL-5 and required
DWM-3 context, and explicitly distinguishes absent coverage from a documented negative availability
claim. The superseded revised candidate is retained under outputs/revised-submission-20261030; final
metrics come only from outputs/revised-final-20261030, with a fresh matched model/prompt/code manifest.

Final citation-format validation uses the documented JSON-schema response format and enum values
drawn only from actual supplied section IDs. Official reference:
https://ai.google.dev/gemini-api/docs/generate-content/structured-output . Syntax constraints do not
prove semantic entailment; separate policy validation and review are still necessary.
