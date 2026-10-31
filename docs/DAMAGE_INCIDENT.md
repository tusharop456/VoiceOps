# Damage escalation incident: 29 October 2026

## What actually happened

The two original ticket IDs are confirmed by BOTH successful journal entries and supplied-tool CSV rows:

| Timestamp in supplied CSV | Ticket ID | Recorded turn context |
| --- | --- | --- |
| 13:03:52 | TKT0d30af8236b540a789ba9e02c05f04da | Verification supplied, not a damage request |
| 13:04:11 | TKT0713d1ffb0fe420f9cf3aedd310dce48 | Damaged TV, immediate replacement requested |

Both belong to session 7bf96e26-8c92-4d0f-b7d4-d0e4e7e7f781, order 89782837, with separate turn keys.
Both journal results contain created=true. Their summaries describe the same high-value damage issue.
The records were not deleted, rewritten or hidden. The old CLI did not persist complete generation or
per-turn lookup traces; original model wording cannot be reconstructed from these files alone.

Verified diagnostic lookup showed delivered status, a stored damage claim for the TV, and zero earlier
contacts. Running the original deterministic escalation rule on the verification context yielded no
reason. The model was nevertheless allowed to request escalation from all stored order facts. This
explains the likely first trigger; it is an inference from code and persisted summaries, not a recovered
raw Gemini trace. The second successful creation is directly explained by turn-key-only deduplication.

## Policy and fixes

DWM-3 and ESC-1 require human handling of high-value damage claims; they do not turn a delivery-status
question into a new damage complaint. ESC-2 requires a successful ticket before confirmed handover;
ESC-4 forbids unsupported outcomes. STY-4 requires the customer's conversational language. None of
these supports promising a senior callback or a specific contact time.

The controller now owns current_topic/current_request and language separately from model-written issue
summaries. Verification resumes the caller's request. Status context contains only status/timeline facts;
damage fields are withheld from unrelated requests. Unsupported status escalation is blocked. Mandatory
safety, explicit-human and applicable policy escalation still work. High-value damage uses the affected
item's price, not the order total or an unrelated stored damage item.

Successful and uncertain ticket outcomes are keyed by session + order + issue topic + affected item.
Follow-ups reuse the same result; successful reuse emits ticket_reuse and no new create_ticket event.
Distinct issues/items can create a new ticket. Same-turn retry caching and the durable pre-write journal
remain. No automatic cross-session identity/ticket reuse or retroactive deletion was introduced.

Original retrieval mixed verification messages, model-generated issue text and product identifiers,
which pulled in unrelated catalog/return sections. Generic escalation dependencies added DWM-5 but
omitted DWM-3. Queries now use the current customer request/topic. Damage queries favor damage policy,
avoid incidental catalog competition, and include DWM-3 and ESC policy dependencies. Broad retrieval
can still include irrelevant context; that context is no longer presented as evidence supporting the reply.

Result fields distinguish retrieved_sources, sources (all actual model context, including verified tool
facts and policy dependencies), and supporting_evidence. supporting_evidence_origin identifies model
citations versus controller-grounded statements. Model citations are not independent semantic proof.
The CLI prints separate labels and persists redacted result/tool traces, not raw verification messages.

## Offline checks

33 tests pass, including the reported status/verification/damage sequence, a deliberately incorrect model
escalation at verification, repeated requests, same-turn retries, failed writes, distinct issues/items,
language retention across numeric proof, and unsupported callback wording. Fixtures are test-only.

## Live checks

Configured model: gemini-3.5-flash-lite. The initial sandbox attempt failed on network access, made
no successful generation, and created no tickets. Its failure trace is retained at
outputs/damage-regression-20261029-131325.json.

The approved-network run used six real Gemini requests across separate English and Hinglish sessions:

- Status after verification: delivery reported, zero ticket creations.
- Damaged-TV replacement: one created=true ticket per session, each confirmed in tickets_created.csv.
- Repeated replacement request: same ticket reused, zero additional ticket creations.
- DWM-3 present in retrieved context and supporting evidence for both replacement answers.
- Replies inspected: English/Hinglish retained; no senior callback or contact-time promise.

Genuine complete results are in outputs/damage-regression-20261029-131615.json. This run added
TKTce3c0c3000334216b594bb109629506e (English) and TKT1b8ac0fcf1844f13a9794dd2cc5c2333 (Hinglish).
They are intentional regression-session tickets, not a rewrite of the original two. All original rows
were preserved. Final controller opening/callback wording and evidence-origin metadata were subsequently
checked offline; no extra live calls were needed for those deterministic changes.

Full practice answer evaluation and voice remain pending. Restart an already-running CLI to load this
fix. The old in-memory session is not recoverable from the old journal alone. The existing duplicate
records remain for audit; this toolset has no ticket-close operation.
