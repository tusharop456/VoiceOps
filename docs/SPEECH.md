# Gnani speech integration

Official documentation verified 30 October 2026:
- STT: https://docs.gnani.ai/api/STT/speech-to-text
- TTS: https://docs.gnani.ai/api/TTS/tts-inference
- Model/voice compatibility: https://docs.gnani.ai/api/TTS/available-voices
- Browser recording primitive: https://developer.mozilla.org/en-US/docs/Web/API/AudioWorkletNode

REST is used directly with requests; no unofficial SDK or alternative speech service. Both endpoints
use X-API-Key-ID from GNANI_API_KEY, loaded only server-side from .env.

STT POST https://api.vachana.ai/stt/v3 sends multipart audio_file, explicit model=prisma-v3.0,
language_code and format=transcribe for formatted numbers. The documented limit is now 30 seconds,
not the older 60-second example. Hinglish input uses hi-IN,en-IN. Empty or truncated transcripts ask
for a new recording without calling the agent. This does not detect every plausible ASR misrecognition.

TTS POST https://api.vachana.ai/api/v1/tts/inference sends explicit timbre-v3.0, voice Shivani,
response language and WAV/linear_pcm/16000 Hz/one channel/two-byte samples. It returns binary audio.
The live service returned RIFF/data length 0xffffffff streaming sentinels. On a completed HTTP response,
the exact 44-byte PCM header is finalized using the received byte length; audio samples are unchanged.
Other malformed, empty, truncated or odd-byte PCM responses fail validation. There is no generated
placeholder WAV. This length repair cannot establish whether a server ended an utterance early.

Speech config can be changed via GNANI_STT_MODEL, GNANI_TTS_MODEL, GNANI_VOICE, GNANI_LANGUAGE,
GNANI_TIMEOUT_SECONDS. Explicit documented models only; no silent fallback. Requests have timeouts,
a hard attempt budget, and at most one transient HTTP retry. Authentication/access/credit errors are
reported with status, never the request headers or raw response body.

VoicePipeline saves the completed, redacted agent result before calling TTS. TTS failure retains the
text/evidence. retry-tts reads that result, so it cannot create a second ticket. Agent/tool failures
are not automatically replayed. Original ticket journal and CSV stay intact. Input audio is transient
unless the caller already owns a source file; the optional UI download is explicitly user-triggered.
Output WAVs contain only the agent's final proof-redacted response. Evidence separates retrieved context,
model context, and cited/controller supporting evidence; model citations still need semantic review.

The HTTP server binds only 127.0.0.1, rejects foreign Host/Origin, uses random session/job IDs and processes
agent turns serially behind a lock, while threaded HTTP keeps assets and session setup responsive to
idle browser connections and slow agent requests. Idle sockets time out after 15 seconds; a concurrent
turn receives 503 instead of running tools in parallel. UI jobs persist locally, but session state is in
memory. Restarting the server starts a
new conversation. Do not run multiple processes against the same ticket journal. Each UI run has a
finite request budget (default 20 attempts per provider); exhausted budgets are reported, never bypassed.

### What --max-requests counts

The UI creates one Gemini client and one Gnani client for its whole process. With --max-requests 20,
Gemini has 20 attempts and Gnani separately has 20 attempts shared by STT and TTS. All browser sessions
share those counters. New conversation does not reset them. Each attempted request increments before
network I/O; failed calls and retries count. Gemini SDK internal retries are disabled. One turn may need
multiple Gemini generations (for example calculator follow-ups); a voice turn normally needs one STT
and one TTS attempt. Deterministic verification turns may need no Gemini call. This is not a token limit,
20 turns, or the provider's billing/quota balance. Configured caps remain unchanged.

At exhaustion the next adapter call raises before sending another provider request. It does not kill
the server. The pipeline persists a failed stage and displays the error. If TTS exhausted after the agent
answered, text/evidence survive and Retry audio only never invokes agent/tools. That retry will still
fail without sending a request while the same process budget remains exhausted. A new explicit budget
requires an operator-managed new process/CLI invocation; restart loses in-memory conversation state.
The limit is checked per provider call, not as an atomic reservation for an entire turn: a voice turn
can consume STT before discovering Gemini is exhausted, or generate an answer before TTS is exhausted.
Provider HTTP 429 quota/rate errors are separately labelled and bounded retries consume local attempts.

UI Processing state is set before audio conversion starts; recording, upload, text, language, new
conversation and audio-retry controls are disabled until completion. A double click cannot submit a
second turn during conversion or processing. A concurrent request from another client receives 503
and a clear “submission was not processed” message; no agent action is queued or replayed automatically.
Offline tests/ui_busy.cjs exercises these states with a fake DOM/network and no provider calls.

## Observed live checks

- First synthetic smoke failed WAV validation; that failure is preserved in outputs/20261030-speech-smoke.
- Header diagnosis: HTTP 200 audio/wav, PCM16 mono 16 kHz with streaming-length sentinels.
- Corrected smoke: 74041bef-ed10-4764-b51b-bea2b107de24, one Gemini and three Gnani requests.
  Input 2.64 seconds; transcript “How long does a refund to Zentromat wallet take?” (brand spelling error).
  Agent cited REF-2 and answered instant/within two hours. Output 11.2 seconds, PCM16 mono16k, nonzero RMS.
  This is real API output from synthetic speech, not a human microphone accuracy test.
- Live batch 6595fce8-7dc1-4c2d-967b-8ad5029f4dbb: corrupt.wav failed locally; wallet.wav passed through
  real STT/agent/TTS afterwards. Exit 1 intentionally signals the one failed input.
- Sandboxed UI initially could not reach Gemini; failure is saved under outputs/ui. Network-enabled
  UI check is tracked in PROJECT_STATUS.md. No success is claimed for the failed request.
- Final UI check (outputs/ui-final) displayed the wallet timeline, real synthesized audio loaded and
  browser Play changed to Pause. This verifies playback operation, not subjective pronunciation quality.

Human recording instructions: start run.py ui; use the URL printed by the server. Click Record, allow
microphone access yourself, say “How long does a refund to ZentroMart Wallet take?”, then Stop and Send
audio. Aim for 5–10 seconds in a quiet room. To use CLI, download/save it as audio_inputs/wallet.wav and
run `python run.py speech-smoke --input audio_inputs/wallet.wav`. No human clip has yet been supplied.
Hindi/Hinglish speech quality, noisy audio, spoken order verification and hardware playback listening
remain untested live. English/Hinglish text damage regressions from the earlier checkpoint remain valid;
their offline regression tests were rerun after adding speech.
