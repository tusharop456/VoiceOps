# VoiceOps: ZentroMart support agent

Public repository: https://github.com/tusharop456/VoiceOps

Local customer-support prototype: Gemini generation, multilingual local retrieval,
verified synthetic-order tools, deterministic calendar/money calculations and
Gnani STT/TTS. The fixed business reference date is 20 October 2026.

Final evaluation is complete: baseline 52/52, RAG 52/52, conversations 23/23
(96 turns). Decision-label match is 26.92%, 92.31%, 88.54%; required-term match
38.46%, 96.15%, 88.54%. These are heuristics, not semantic accuracy. See
docs/FINAL_RESULTS_REVIEW.md and docs/final_semantic_review.csv for definitions,
denominators and remaining errors. Frozen and revised protocols are kept separate.
Evaluated application code and original scores have been preserved.

Three saved final UI audio-input turns completed STT -> agent -> TTS with real
response WAVs. The source is reported as human microphone speech, but original
utterances and pronunciation were not independently evaluated. One transcript
misrecognized the brand as “Zepto Mart”. demo.mp4 is the user's original recording
copied without conversion: 42.83 seconds. Technical decode passed; sampled frames
show refund/Wallet/unsupported-midnight replies and playback. Calendar-date and
expanded-evidence coverage is not established; no subjective listening was done.
See PUBLICATION_CHECKS.md for release checks and limitations.

## Windows PowerShell setup (Python 3.12)

The supplied dataset is external and is deliberately absent from Git/ZIP.
Place the provided Capstone_Project_Dataset_FTTT_2026.zip beside run.py, then:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
.venv\Scripts\python.exe run.py extract
.venv\Scripts\python.exe run.py doctor
.venv\Scripts\python.exe run.py index
```

Set your own GEMINI_API_KEY and GNANI_API_KEY in local .env. Never publish it.
GEMINI_MODEL is explicitly gemini-3.5-flash-lite; speech defaults are
prisma-v3.0 STT, timbre-v3.0 TTS, Shivani voice. No alternate service fallback.
Extraction creates data/Capstone_Project_Dataset_FTTT_2026 and refuses overwrite.
If already extracted, skip extract and set DATASET_DIR in .env to the extracted
root containing kb/, practice/, tools/ and catalog tables (not its parent).
Absolute paths with spaces work as dotenv values. Do not copy dataset files into Git.
First index downloads pinned multilingual embedding weights (~470 MB); later
runs reuse the local cache. Set HF_HUB_OFFLINE=1 only after weights are cached.
No GPU or hosted embedding API is required. The lock-file environment was checked
on this Windows machine; independent-machine reproducibility remains untested.

## UI, microphone recording and audio-folder batch

```powershell
$env:REQUEST_INTERVAL_SECONDS='8'
.venv\Scripts\python.exe run.py ui --port 8770 --output outputs/ui --max-requests 20
```

Open http://127.0.0.1:8770. Record -> Stop -> Download recording saves your clip
without API calls. Send audio processes it; avoid sending the same clip again
through CLI unless deliberately testing a second invocation. UI records up to
28 seconds. Stop the server with Ctrl+C before starting another live process.

Exact independent-file audio-folder command, from the project root:

```powershell
New-Item -ItemType Directory -Force audio_inputs | Out-Null
# Put your own WAV/FLAC/OGG/MP3 clips in audio_inputs first.
.venv\Scripts\python.exe run.py batch --input audio_inputs --output outputs/audio-batch --language en-IN --max-requests 10
```

Each file starts an isolated conversation. For an ordered conversation, put a
CSV outside audio_inputs with file,conversation_id,turn,language columns
(language optional), then add --manifest conversations.csv. Turns must start
at 1 and be consecutive. Clips must be <=30 seconds and are normalized locally
to mono 16 kHz PCM16. Do not use real customer identifiers or proof-bearing audio.

Single human clip validation:

```powershell
.venv\Scripts\python.exe run.py speech-smoke --input audio_inputs/wallet.wav --language en-IN --output outputs/human-audio --max-requests 6
```

Without --input, speech-smoke uses synthetic speech, not a microphone test.
Successful turns save record.json, reply.txt, evidence.json and reply.wav;
failures preserve the actual failed stage and never fabricate audio. Batch
summary/exit code indicates failures/skips. Inspect and listen before replaying.
TTS-only retry, if necessary, does not repeat agent actions:

```powershell
.venv\Scripts\python.exe run.py retry-tts --record outputs/REPLACE_WITH_RUN/record.json --max-requests 2
```

Caps count attempts, including failures/retries: each process has separate Gemini
and Gnani budgets; STT/TTS share Gnani's cap. Deterministic turns may use no Gemini
request. Eight-second pacing and bounded retries do not replenish daily quota.
Stop on confirmed daily exhaustion; preserve partial results and ticket journals.
Finalization makes no new provider calls; actual earlier UI request totals are
not fully persisted, so no precise remaining-provider quota is claimed.

## Validation, artifacts and publication

report.pdf has four visually checked pages. sample_outputs includes genuine
selected final replies, completed benchmark summaries/manifests, and final speech
records/WAVs with source hashes and path-only portability changes. Historical
synthetic audio and quota failures are explicitly labelled. Samples are not a
representative accuracy benchmark. Raw/private runs remain outside publication.

Offline checks, if desired (no generation):

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Do not rerun completed evaluations to prepare the submission. Source snapshots,
gold-isolated evaluation and private audit inputs are retained locally. Maintainer
tools/build_report.py, tools/prepare_samples.py and tools/build_submission.py need
those private saved artifacts; they are not ordinary end-user runtime commands.

The publication allowlist excludes .env, .venv, dataset ZIP/copies, model caches,
raw recordings/logs and unrelated project files. .env.example has blank key values.
PUBLICATION_CHECKS.md and SUBMISSION_CHECKLIST.md document checks and outstanding
content acceptance. No submission form is sent automatically.
