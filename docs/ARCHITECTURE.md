# Stage A architecture and evidence boundaries

The CLI constructs one Gemini client and one Agent. Agent sessions hold order ID, sanitized verified
order, selected item, issue, pending question and short conversation history. Initial order lookup
always invokes the supplied tool without proof, which returns the same verification requirement for
existing and nonexistent orders. Proof comes only from customer text; a second failure locks that order
within the session. Switching orders clears verification and prior order history. Proof is never passed
to Gemini; the adapter also removes pincode and unnecessary personal fields from verified results.

The agent performs verification and writes tickets through a controlled adapter. Gemini never receives
an executable tool binding or direct access to CSV files. Structured model escalation requests can only
create a support ticket; they cannot modify orders. Ticket summaries are redacted. A journal entry is
written before the supplied call, so a crash after writing a ticket cannot cause a blind duplicate on
resume. An uncertain result requires reconciliation. This CLI is intentionally single-process; do not
run concurrent evaluations against the same ticket journal/output folder.

Damage-incident fix (29 October): current_request/current_topic come from customer messages, not stored
damage flags or model issue summaries. Numeric verification retains the active request and language.
Status generation sees only status/timeline fields, and unsupported status escalation is blocked.
Session issue/item ticket outcomes are reused across turns, with durable issue keys also protecting
replayed units. Distinct issues/items have distinct keys. Controller handover text is localized and
grounded in DWM-3/ESC policy without invented senior callbacks or timing. Context and supporting evidence
are separate result fields, with model-cited versus controller evidence attribution. See DAMAGE_INCIDENT.md.

Policy calculations use the 2026-10-20 reference date, Monday-Saturday excluding holidays.csv, calendar
days for returns, and Decimal half-up rounding for money. Return/refund parameters are compiled from
the supplied policy sections rather than question IDs. Calculated facts are added to verified-order
context. For general date/money questions the model can request allowlisted pure calculations; the
computed result is supplied for a final generation request. Inputs still require grounding and manual
review; the language model is not a semantic proof engine.

The index covers only kb/*.md and public product catalog rows, never support logs, private customer/
order tables or gold practice columns. Each section retains filename, doc_id, doc_type, status, version,
effective_from, authority and section ID. Larger sections are encoded in token-sized segments and
pooled to avoid silent truncation. Query embeddings use the same real multilingual model. NumPy cosine
scores are blended with a small lexical component; authoritative dependencies accompany FAQ/marketing
shortcuts. Superseded RETv3-2 is permitted only with a verified pre-cutover delivery and RET-3 scope;
the old free-pickup rule is never enabled. Current RET-3 itself describes the legacy window for general
questions. Source records are the exact context sent to generation, not model-invented citations.

Baseline uses the same Gemini model, system safety rules, sessions and tools but receives no document
retrieval or policy calculations. This isolates the grounding addition while retaining verification
safety. Comparison requires the same question variant, exact dataset/code/prompt hashes and matched
completed question/conversation sets. Fake models exist only in tests.

## Official references checked on 29 October 2026

- Google SDK: https://googleapis.github.io/python-genai/
- Gemini model list API: https://ai.google.dev/api/models
- Gemini candidate ID: https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite
- Free-tier pricing listing: https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite
- Retry/error guidance: https://ai.google.dev/gemini-api/docs/troubleshooting
- Embedding model card: https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
- Multilingual model documentation: https://github.com/huggingface/sentence-transformers/tree/main/examples/sentence_transformer/training/multilingual

The candidate Gemini ID is documented, but visibility, free quota and successful generation must be
checked for the user's account. The selected sentence-transformers model supports 50 languages and
384-dimensional sentence embeddings. Model weights are local after the first download.
The default immutable revision is e8f8c211226b894fcb81acc59f3b34ba3efd5f42, confirmed through the
model publisher's Hugging Face API. The candidate text model is listed with free-tier input/output;
this does not establish availability or remaining quota for a particular account.

## Limitations requiring live/manual validation

Offline tests demonstrate boundaries and deterministic helpers, not natural-language quality. Correct
Hindi/Hinglish interpretation, safety/refusal paraphrases, evidence faithfulness and all escalation
triggers need real practice evaluation and manual review. Safety checks reject common false action
claims, but regex filters alone cannot prove all multilingual claims safe. Retrieval smoke checks are
not full capstone scores. Stage B adds src/speech.py (Gnani REST), voice_pipeline.py (shared agent,
redacted checkpoint before synthesis), voice_cli.py and voice_ui.py. The localhost UI records PCM through
AudioWorklet; it does not use browser speech services. See SPEECH.md and PROJECT_STATUS.md for live checks.
