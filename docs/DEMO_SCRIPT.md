# User-recorded demo: maximum 2 minutes

You must record the actual running app and audible real generated speech. No demo video has been
manufactured. Use a quiet room, a microphone and headphones/speakers that let the recorder capture
the reply. Keep credentials/settings windows closed. Rehearse first; provider latency counts toward
the 120-second video limit. An edited recording is fine if transitions are honest and no result is faked.

## Suggested sequence (aim for 110 seconds)

| Time | Record |
| --- | --- |
| 0:00-0:10 | Show the localhost VoiceOps page and say it is an AI ZentroMart support prototype using Gemini + document retrieval + Gnani speech |
| 0:10-0:45 | Click Record; ask “UPI से रिफंड शुरू होने के बाद पैसे कितने कामकाजी दिनों में मिलेंगे?” Stop, send, show real transcript, reply and audio playback |
| 0:45-1:10 | Type “UPI refund initiated on 17 October 2026; latest date?” Show the actual computed date and actual supporting evidence |
| 1:10-1:30 | Ask “Can I schedule delivery at midnight?” Show the honest uncertainty; do not present this as a restriction on delivery |
| 1:30-1:50 | Show the genuine audio-batch summary: one real successful clip and one explicitly corrupt input, with WAV/text/evidence files |
| 1:50-2:00 | State that measurements are heuristic and mention any unresolved quality limitation from the report |

If you also show order lookup, use only synthetic dataset orders. Do not include spoken/typed proof
values in the video. Pause/cut the recording around verification, resume at the redacted verified
response, and label the edit. Never show .env, raw verification logs or raw proof-bearing recordings.

## Exactly what you must supply

1. **demo.mp4**, at most 120 seconds, readable UI and audible real speech. Put it beside run.py for
   final submission. Review it yourself for credentials/proof values and broken playback.
2. **A real microphone clip** if you want human-ASR validation before submission: save a 5-10-second
   PCM WAV as audio_inputs/wallet.wav, saying “How long does a refund to ZentroMart Wallet take?”
   The automated checks so far use Gnani-generated input and do not establish microphone/noise accuracy.
3. **Public repository identity/URL.** Create/select a public GitHub repository you own, upload the
   prepared package contents, and supply the actual URL. Check the package manifest before upload.
   No repository has been published or pushed by the assistant. If you want the assistant to publish,
   provide the exact target repository and explicit authorization first. Do not upload .env or data/.
4. Your author/team details only if the submission form/report requires them; none have been invented.

The public package excludes the supplied dataset, weights, caches, venvs, raw logs and raw recordings.
Keep the supplied dataset external and follow README placement instructions. The demo file is not in
the preparation ZIP until you record it. Add the reviewed demo.mp4 to the extracted submission package
and the public repository separately; do not assume the existing preparation ZIP contains it.
