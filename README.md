# VoiceOps

A voice and text support prototype for the fictional retailer ZentroMart. A customer can ask about refund policy, verify a synthetic order and request a handoff without starting a new conversation. Python controls access to tools and calculations. Gemini drafts replies from the available evidence.

[43-second recording](demo.mp4) · [Download MP4](https://raw.githubusercontent.com/tusharop456/VoiceOps/9958bff18627af2e298ab7e271437f718d877290/demo.mp4) · [Evaluation review](docs/FINAL_RESULTS_REVIEW.md) · [Project report](report.pdf)

[![Historical VoiceOps conversation with refund guidance, audio playback and a declined midnight delivery guarantee](docs/assets/frame-37.webp)](demo.mp4)

**[Watch the original connected demo](demo.mp4)** · [Offline order verification (24 seconds)](docs/assets/walkthrough.mp4) · [Animated preview](docs/assets/preview.gif)

The historical recording shows how a follow-up changes the refund explanation. The separate offline example runs the public fixture through the order adapter. Missing and incorrect proofs produce the same denial. A correct proof returns the product and shipping status without customer identifiers.

<details>
<summary>Recording frames and offline CLI results</summary>

**Original recording** · Cropped frames from [demo.mp4](demo.mp4) at 2 and 12 seconds.

![Audio input and refund question](docs/assets/frame-2.webp)
![Wallet follow-up and response playback](docs/assets/frame-12.webp)

**Offline documentation demo** · An external script formatted JSON from `python -S run.py demo` using fictional orders. No provider or benchmark ran.

![Missing proof](docs/assets/missing.png)
![Incorrect proof](docs/assets/incorrect.png)
![Filtered order result](docs/assets/verified.png)

</details>

### Connected application

```mermaid
flowchart TD
  A[Audio] --> B[Gnani speech recognition]
  B --> C[Local session controller]
  T[Text] --> C
  C --> D[Order verification and field filtering]
  C --> E[Policy calculations]
  C -->|RAG only| F[Local retrieval]
  D --> G[Prepared context]
  E --> G
  F --> G
  G --> H[Gemini generation]
  H --> I[Local response checks]
  I -->|Authorized action| J[Ticket tool and journal]
  J --> K[Reply]
  I --> K
  K -->|Voice turn| L[Gnani speech synthesis]
```

The offline fixture exercises the order lookup and filtering path only. Gemini and Gnani are external services.

## What changed with retrieval?

The revised evaluation compares two configurations on the same 52 practice questions. Both had tool access. The retrieval-augmented generation (RAG) path adds local document retrieval and supporting policy context.

![Accepted decision labels on 52 practice questions. Baseline 14 of 52 and RAG 48 of 52.](docs/assets/evaluation.png)

| Single-question result | [Baseline](sample_outputs/benchmarks/revised_final/baseline/summary.json) | [RAG](sample_outputs/benchmarks/revised_final/rag/summary.json) |
| --- | ---: | ---: |
| Accepted decision label | 14/52 (26.92%) | 48/52 (92.31%) |
| Required terms present | 20/52 (38.46%) | 50/52 (96.15%) |
| Forbidden terms absent | 52/52 | 52/52 |

The [scorer](src/evaluation.py) checks whether the returned decision belongs to the accepted set for that question. A correct label can accompany incomplete advice. Keyword checks can miss paraphrases. These results describe the saved runs and cannot establish factual accuracy, speech quality, performance on new customers or how much each component contributed.

**Separate conversation evaluation.** Across [23 RAG conversations](sample_outputs/benchmarks/revised_final/conversations/summary.json), 85 of 96 turns matched a decision label (88.54%) and 92 of 96 matched the expected tools. Turns share context, so these counts stay separate from the 52 independent questions.

Read the [semantic review](docs/final_semantic_review.csv) for remaining errors. The earlier frozen runs use a different protocol. The recording demonstrates interaction and playback. It does not evaluate pronunciation or transcription accuracy.

## How an order question is handled

1. **Input.** Text goes to the controller. For speech, the [audio pipeline](src/voice_pipeline.py) normalizes a clip locally, then sends it to Gnani for transcription.
2. **Verification.** The [agent](src/agent.py) tracks the pending question and verification attempts by session. The [tool adapter](src/tool_adapter.py) removes customer identifiers, contact fields and delivery PIN from the returned order before it enters model context.
3. **Grounding.** [Sentence Transformers and NumPy](src/retrieval.py) rank local policy and catalog passages. [Policy code](src/policy.py) handles dates, monetary calculations and handoff rules using a fixed business reference date of 20 October 2026.
4. **Response.** Gemini receives the prepared context. Response checks and controller rules constrain the reply. The ticket journal tracks previous attempts to reduce duplicate actions. An uncertain ticket write needs reconciliation before retrying.
5. **Playback.** Gnani synthesizes the reply for audio turns. Successful runs save text, evidence, a record and a WAV. Inspect the failed stage before retrying. A synthesis retry can reuse an existing reply.

[Architecture](docs/ARCHITECTURE.md) · [Speech details](docs/SPEECH.md) · [Failure analysis](docs/FAILURE_REVIEW.md)

## Quickstart by access level

### 1. Public checkout, no service keys

Run this read-only example with Python 3.12 from the repository root. It uses only the standard library.

```sh
python run.py demo
python run.py demo --order 90000001 --proof 0042
python -m unittest tests.test_demo -v
```

The first lookup returns `verified: false`. Wrong proofs and unknown orders give the same result. The second returns the shipped Cloudberry mug. The [fictional records](demo/orders.json) use a [fixture tool](demo/tools/tools.py) and the application's [field filter](src/tool_adapter.py). Use only the public example values. This path runs no retrieval, speech, model, ticket creation or benchmark scoring.

For the remaining checks, use PowerShell. Installation needs package downloads. The speech fixture suite uses generated audio, mocked providers and a loopback UI server.

```powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements-lock.txt
& $python -m unittest discover -s tests -v
```

Discovery reports skips for integration cases when the external dataset directory is absent. An incomplete directory can still fail those tests. Review the supplied Python tools before running them. The synthetic example and public checks do not reproduce the historical decision-label scores.

### 2. With the authorized dataset

The external archive is excluded from Git. Only use a trusted copy because the adapter imports Python code from the dataset. Place `Capstone_Project_Dataset_FTTT_2026.zip` beside [run.py](run.py). Continue in the same shell.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
& $python run.py extract
& $python run.py doctor
New-Item -ItemType Directory -Force scratch | Out-Null
& $python -m unittest discover -s tests -v
```

Extraction refuses to overwrite existing data. If already extracted, skip extraction and point `DATASET_DIR` in `.env` at the directory containing `kb/`, `practice/`, `tools/` and `data/`. The doctor command checks local state. It cannot validate provider credentials.

Run `& $python run.py index` to build the local index. The first run downloads the pinned multilingual embedding model. Set `HF_HUB_OFFLINE=1` only after caching the weights. Indexing does not require a hosted embedding service.

### 3. Optional live services

**These commands can consume quota.** Configure `GEMINI_API_KEY` and `GEMINI_MODEL` for generated text. The voice UI also uses `GNANI_API_KEY`. Review the [configuration template](.env.example) for model, language, pacing and timeout settings. Model availability depends on the provider.

```powershell
& $python run.py chat --mode rag --max-requests 5
```

For the voice UI, run the following separately and open `http://127.0.0.1:8770`. Use Ctrl+C to stop it.

```powershell
$env:REQUEST_INTERVAL_SECONDS = '8'
& $python run.py ui --port 8770 --output outputs/ui --max-requests 20
```

Try “When should a wallet refund arrive?” with synthetic information. Recording and downloading a clip locally is distinct from sending it for processing. The UI records up to 28 seconds.

<details>
<summary>Audio batch processing and retries</summary>

Use your own synthetic WAV, FLAC, OGG or MP3 files of up to 30 seconds in `audio_inputs/`. The pipeline converts them to mono 16 kHz PCM16.

```powershell
& $python run.py batch --input audio_inputs --output outputs/audio-batch --language en-IN --max-requests 10
```

Files start independent conversations. For ordered turns, add `--manifest conversations.csv` with columns `file,conversation_id,turn,language`. Keep the CSV outside the input folder. Language is optional and turns start at 1 without gaps.

Use `run.py speech-smoke --help` for single-clip checks and `run.py retry-tts --help` for synthesis recovery. A smoke run without input uses synthetic speech. Gemini and Gnani have separate attempt budgets. Speech recognition and synthesis share the Gnani budget. Retries count and local caps cannot restore provider quota.

</details>

## Data handling and reproducibility

The [package manifest](PACKAGE_MANIFEST.json) describes the original submission snapshot. Its README checksum belongs to that historical file. For the exact text and the original batch commands, see the [submission README](https://github.com/tusharop456/VoiceOps/blob/9958bff18627af2e298ab7e271437f718d877290/README.md).

Use synthetic orders and avoid real identifiers in free text or audio. Field filtering cannot remove every detail a caller says. Transcription, generation and synthesis can send data to external services. Keep credentials, recordings, tickets, private datasets and output folders outside version control.

[Published samples](sample_outputs/README.md) are selected artifacts. Rebuilding historical submissions requires additional private inputs. See [publication checks](PUBLICATION_CHECKS.md) and the [submission checklist](SUBMISSION_CHECKLIST.md). The repository does not include a project license. Confirm permission before redistribution.
