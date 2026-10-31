"""Gnani REST only. Raw transcripts stay transient; WAV validation is local."""
import io
import math
import os
import re
import time
import wave
from dataclasses import dataclass, field
from pathlib import Path
import requests
from .llm import retry_delay

SUPPORTED_AUDIO = {'.wav', '.flac', '.ogg', '.mp3'}
MAX_INPUT_BYTES = 20 * 1024 * 1024


def finalize_wav(blob):
    # Gnani returns a streaming RIFF header with unknown-length sentinels even
    # for a completed HTTP response. Fix only that exact PCM header, no new audio.
    if (blob[:4] == b'RIFF' and blob[4:8] == b'\xff' * 4 and
            blob[8:16] == b'WAVEfmt ' and blob[16:20] == b'\x10\x00\x00\x00' and
            blob[36:40] == b'data' and blob[40:44] == b'\xff' * 4):
        if len(blob) <= 44 or (len(blob) - 44) % 2:
            raise ValueError('Incomplete streaming PCM WAV')
        blob = blob[:4] + (len(blob) - 8).to_bytes(4, 'little') + blob[8:40] + (len(blob) - 44).to_bytes(4, 'little') + blob[44:]
    wav_info(blob)
    return blob


def wav_info(blob):
    try:
        with wave.open(io.BytesIO(blob), 'rb') as f:
            info = {'frames': f.getnframes(), 'sample_rate': f.getframerate(),
                    'channels': f.getnchannels(), 'sample_width': f.getsampwidth()}
            data = f.readframes(info['frames'])
            if len(data) != info['frames'] * info['channels'] * info['sample_width']:
                raise ValueError('Truncated WAV')
        info['seconds'] = info['frames'] / info['sample_rate']
        if info['frames'] == 0 or info['sample_width'] != 2 or info['channels'] != 1:
            raise ValueError('Expected nonempty mono 16-bit PCM WAV')
        return info
    except (wave.Error, EOFError, ZeroDivisionError):
        raise ValueError('Invalid PCM WAV audio') from None


def normalize_audio(source):
    """Decode locally, constrain length, mix mono, resample to 16 kHz PCM; no STT here."""
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    if isinstance(source, (str, Path)):
        path = Path(source)
        if path.suffix.lower() not in SUPPORTED_AUDIO:
            raise ValueError('Unsupported audio format; use WAV, FLAC, OGG or MP3.')
        if path.stat().st_size > MAX_INPUT_BYTES:
            raise ValueError('Audio file exceeds 20 MiB limit')
        blob = path.read_bytes()
    else:
        blob = bytes(source)
    if len(blob) > MAX_INPUT_BYTES:
        raise ValueError('Audio file exceeds 20 MiB limit')
    try:
        with sf.SoundFile(io.BytesIO(blob)) as handle:
            rate, frames = handle.samplerate, handle.frames
            if frames <= 0 or frames / rate > 30:
                raise ValueError('Record between 1 and 30 seconds per turn.')
            samples = handle.read(dtype='float32', always_2d=True).mean(axis=1)
    except (sf.LibsndfileError, RuntimeError):
        raise ValueError('Audio could not be decoded; export a PCM WAV.') from None
    if not np.isfinite(samples).all():
        raise ValueError('Audio contains invalid samples')
    divisor = math.gcd(rate, 16000)
    if rate != 16000:
        samples = resample_poly(samples, 16000 // divisor, rate // divisor)
    output = io.BytesIO()
    sf.write(output, samples, 16000, subtype='PCM_16', format='WAV')
    return output.getvalue()


@dataclass
class SpeechConfig:
    key: str = field(repr=False)
    stt_model: str = 'prisma-v3.0'
    tts_model: str = 'timbre-v3.0'
    voice: str = 'Shivani'
    language: str = 'en-IN'
    timeout: float = 60

    @classmethod
    def load(cls):
        from .config import Config
        Config.load()  # loads .env, never prints it
        return cls(os.getenv('GNANI_API_KEY', ''), os.getenv('GNANI_STT_MODEL', 'prisma-v3.0'),
            os.getenv('GNANI_TTS_MODEL', 'timbre-v3.0'), os.getenv('GNANI_VOICE', 'Shivani'),
            os.getenv('GNANI_LANGUAGE', 'en-IN'), float(os.getenv('GNANI_TIMEOUT_SECONDS', '60')))


class Gnani:
    BASE = 'https://api.vachana.ai'

    def __init__(self, config=None, max_requests=100):
        self.config = config or SpeechConfig.load()
        if not self.config.key:
            raise RuntimeError('NOT RUN: set GNANI_API_KEY in your local .env.')
        if self.config.stt_model != 'prisma-v3.0':
            raise ValueError('This REST adapter requires explicit prisma-v3.0 STT; no silent model fallback.')
        if self.config.tts_model not in ('timbre-v2.5', 'timbre-v3.0') or not self.config.voice:
            raise ValueError('Configure an explicit supported Gnani TTS model and matching voice.')
        self.http = requests.Session()
        self.requests = 0
        self.max_requests = max_requests

    def close(self):
        self.http.close()

    def _post(self, service, route, **kwargs):
        for attempt in range(2):
            if self.requests >= self.max_requests:
                raise RuntimeError(f'Gnani local request budget exhausted ({self.requests}/{self.max_requests} attempts, shared by STT and TTS). No further Gnani requests will be sent in this process. Retain the saved reply for a TTS-only retry with an explicit new budget.')
            self.requests += 1
            try:
                response = self.http.post(self.BASE + route, headers={'X-API-Key-ID': self.config.key},
                    timeout=(10, self.config.timeout), allow_redirects=False, **kwargs)
            except requests.RequestException:
                raise RuntimeError(f'Gnani {service} network/timeout failure; no fallback used.') from None
            if response.status_code == 200:
                return response
            if response.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                delay = retry_delay(response.headers, 2)
                response.close()
                if delay <= 30:
                    time.sleep(delay)
                    continue
            code = response.status_code
            response.close()
            reason = {401: 'invalid/missing key', 402: 'credit required', 403: 'access/scope denied',
                      400: 'invalid model, voice or request', 429: 'rate limited'}.get(code, 'service error')
            raise RuntimeError(f'Gnani {service} HTTP {code}: {reason}; no fallback used.')

    def transcribe(self, pcm_wav, language=None):
        info = wav_info(pcm_wav)
        if info['seconds'] > 30:
            raise ValueError('Gnani REST STT accepts at most 30 seconds.')
        language = language or self.config.language
        language = 'hi-IN,en-IN' if language == 'hi-en' else language
        response = self._post('STT', '/stt/v3', files={'audio_file': ('clip.wav', pcm_wav, 'audio/wav')},
            data={'model': self.config.stt_model, 'language_code': language,
                  'format': 'transcribe'})
        try:
            value = response.json()
            if value.get('success') is not True or not isinstance(value.get('transcript'), str):
                raise ValueError()
            return {'transcript': value['transcript'], 'truncated': bool(value.get('truncated')),
                    'model': value.get('model'), 'detected_language': value.get('detected_language_code')}
        except (ValueError, AttributeError):
            raise RuntimeError('Gnani STT returned an invalid response.') from None
        finally:
            response.close()

    def synthesize(self, text, language='en-IN'):
        if not text.strip() or len(text) > 5000:
            raise ValueError('TTS text must contain 1 to 5000 characters.')
        response = self._post('TTS', '/api/v1/tts/inference', json={
            'text': text, 'model': self.config.tts_model, 'voice': self.config.voice,
            'language': language, 'speed': 1.0, 'audio_config': {'container': 'wav',
                'encoding': 'linear_pcm', 'sample_rate': 16000, 'num_channels': 1, 'sample_width': 2}})
        try:
            blob = response.content
            if len(blob) > 30 * 1024 * 1024:
                raise ValueError('TTS audio exceeds output size limit')
            return finalize_wav(blob)
        except ValueError:
            raise RuntimeError('Gnani TTS did not return a complete playable PCM WAV.') from None
        finally:
            response.close()


def speech_text(reply):
    # Text remains unchanged in reply.txt; only the spoken presentation expands IDs.
    text = re.sub(r'\bTKT([a-fA-F0-9]+)\b', lambda m: 'ticket ' + ' '.join(m[1]), reply)
    return re.sub(r'(?<!\d)(\d{4})(\d{4})(?!\d)', r'\1 \2', text)
