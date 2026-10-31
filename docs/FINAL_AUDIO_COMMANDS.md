# Final UI and one human microphone validation

PowerShell, from the project directory. These are separate explicit budgets;
do not leave another UI/test process consuming provider capacity.

```powershell
Set-Location C:\Users\acer\Desktop\VoiceOps
$env:HF_HUB_OFFLINE='1'
$env:GEMINI_MODEL='gemini-3.5-flash-lite'
$env:REQUEST_INTERVAL_SECONDS='8'
$env:REQUEST_TIMEOUT_SECONDS='45'
$env:MAX_API_ATTEMPTS='3'
.venv\Scripts\python.exe run.py ui --port 8770 --output outputs/final-human-demo-ui --max-requests 20
```

Open http://127.0.0.1:8770. Choose English; click Record and grant microphone
access. Say, over 5-10 seconds in a quiet room: “How long does a refund to
ZentroMart Wallet take?” Click Stop, then Download recording. Recording/download
alone makes no provider calls. Save as C:\Users\acer\Desktop\VoiceOps\audio_inputs\wallet.wav
(create the folder with the command below). Do not click Send audio if you will
validate with CLI; that would process the same sample twice. Stop the UI with
Ctrl+C before the CLI step.

```powershell
New-Item -ItemType Directory -Force audio_inputs | Out-Null
# If downloaded to the default Downloads folder, first verify the correct recording:
Get-Item "$env:USERPROFILE\Downloads\wallet.wav"
Copy-Item -LiteralPath "$env:USERPROFILE\Downloads\wallet.wav" -Destination audio_inputs/wallet.wav
.venv\Scripts\python.exe run.py speech-smoke --input audio_inputs/wallet.wav --language en-IN --output outputs/final-human-audio-20261031 --max-requests 6
```

The final command uses the real supplied human file: Gnani STT -> RAG agent ->
Gnani TTS, saving a UUID subdirectory with smoke.json, the redacted turn record
and genuine response WAV. Check the transcript against what you actually said,
the REF-2 wallet answer (instant/within two hours), citations and audible output.
One sample cannot establish broad ASR/noise/pronunciation accuracy.

The UI's cap is 20 Gemini attempts and separately 20 Gnani attempts (STT/TTS
share the latter). CLI cap is separately six attempts per provider. Together
these reserve at most 26 Gemini attempts locally; failed requests/retries count.
Launch/record/download do not themselves send generation requests. Actual calls
depend on submissions and bounded follow-ups. The preserved application uses
bounded 429 retries; if daily exhaustion is confirmed, stop the process and save
the records immediately rather than resubmitting. This review did not execute
any of these commands or spend the 50-request audio/demo reserve.
