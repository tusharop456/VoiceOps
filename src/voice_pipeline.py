"""One shared agent; checkpoint its answer before TTS so audio retries cannot repeat tools."""
import hashlib
import json
import uuid
from pathlib import Path
from .agent import digits, redact
from .evaluation import clean_result
from .speech import normalize_audio, speech_text, wav_info


def save_record(path, record):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


class VoicePipeline:
    def __init__(self, agent, speech):
        self.agent, self.speech = agent, speech

    def process(self, source, output, session_id=None, turn_id=None, language='en-IN', text=None):
        folder = Path(output).resolve()
        folder.mkdir(parents=True, exist_ok=False)
        path = folder / 'record.json'
        sid, tid = session_id or str(uuid.uuid4()), turn_id or str(uuid.uuid4())
        record = {'session_id': sid, 'turn_id': tid, 'status': 'running', 'stage': 'input',
                  'input_kind': 'text' if text is not None else 'audio', 'language': language,
                  'stt_model': self.speech.config.stt_model, 'tts_model': self.speech.config.tts_model,
                  'tts_voice': self.speech.config.voice, 'audio_path': None, 'record_path': str(path)}
        save_record(path, record)
        try:
            if text is None:
                wav = normalize_audio(source)
                record['input_audio'] = wav_info(wav)
                record['input_sha256'] = hashlib.sha256(wav).hexdigest()
                record['stage'] = 'stt'
                save_record(path, record)
                heard = self.speech.transcribe(wav, language)
                text = heard['transcript']
                record['stt_model_returned'] = heard.get('model')
                if heard.get('truncated'):
                    text = ''  # incomplete commands must not trigger tools
            else:
                if len(text) > 10000:
                    raise ValueError('Keep each text turn under 10000 characters.')
            session = self.agent.sessions.get(sid)
            proof_turn = bool(session and session.order_id and not session.order)
            if not text.strip():
                record['transcript'] = '[empty or incomplete transcript]'
                reply = ('कृपया छोटा वाक्य स्पष्ट बोलकर फिर रिकॉर्ड करें।' if language == 'hi-IN'
                         else "I couldn't hear a complete message. Please record a short, clear sentence again.")
                record['agent_result'] = {'reply': reply, 'decision': 'clarify', 'sources': [],
                    'retrieved_sources': [], 'supporting_evidence': [], 'tool_events': [],
                    'response_language': 'hi' if language == 'hi-IN' else 'en', 'recovery': True}
                record['needs_clarification'] = True
            else:
                record['stage'] = 'agent_started'
                save_record(path, record)
                result = self.agent.respond(text, session_id=sid, turn_id=tid)
                record['agent_result'] = clean_result(result)
                secrets = getattr(self.agent.sessions.get(sid), 'secrets', ())
                record['transcript'] = '[verification turn redacted]' if proof_turn else redact(digits(text), secrets)
            record['stage'] = 'agent_complete'
            # No raw transcript/audio is persisted. The final agent reply is already proof-redacted.
            result = record['agent_result']
            record['tts_language'] = {'en': 'en-IN', 'hi': 'hi-IN', 'hi-en': 'hi-en'}.get(result.get('response_language'), language)
            (folder / 'reply.txt').write_text(result['reply'], encoding='utf-8')
            (folder / 'evidence.json').write_text(json.dumps({
                'retrieved_context': result.get('retrieved_sources', []),
                'model_context': result.get('sources', []),
                'supporting_evidence': result.get('supporting_evidence', []),
                'supporting_evidence_origin': result.get('supporting_evidence_origin'),
                'tool_events': result.get('tool_events', [])}, ensure_ascii=False, indent=2), encoding='utf-8')
            save_record(path, record)
            return self.retry_tts(path)
        except Exception as error:
            record['status'] = 'failed'
            record['error'] = str(error) if isinstance(error, (RuntimeError, ValueError)) else type(error).__name__
            save_record(path, record)
            return record

    def retry_tts(self, record_path):
        """Reads a completed reply; deliberately has no call to Agent.respond or STT."""
        path = Path(record_path).resolve()
        record = json.loads(path.read_text(encoding='utf-8'))
        if not record.get('agent_result') or record['stage'] not in ('agent_complete', 'tts', 'complete'):
            raise ValueError('No completed agent reply is available for a TTS-only retry.')
        if record['stage'] == 'complete' and record.get('audio_path') and Path(record['audio_path']).exists():
            wav_info(Path(record['audio_path']).read_bytes())
            return record
        record['stage'] = 'tts'
        save_record(path, record)
        try:
            audio = self.speech.synthesize(speech_text(record['agent_result']['reply']), record['tts_language'])
            info = wav_info(audio)
            audio_path = path.parent / 'reply.wav'
            temporary = audio_path.with_suffix('.tmp')
            temporary.write_bytes(audio)
            temporary.replace(audio_path)
            record.update(status='needs_clarification' if record.get('needs_clarification') else 'ok',
                          stage='complete', audio_path=str(audio_path), output_audio=info)
            record.pop('error', None)
        except Exception as error:
            record.update(status='failed', error=str(error) if isinstance(error, (RuntimeError, ValueError)) else type(error).__name__)
        save_record(path, record)
        return record


def batch(pipeline, input_dir, output_dir, manifest=None, language='en-IN'):
    import csv
    source, destination = Path(input_dir).resolve(), Path(output_dir).resolve()
    if not source.is_dir():
        raise ValueError('Input audio folder does not exist.')
    entries = []
    if manifest:
        with Path(manifest).open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                file = (source / row['file']).resolve()
                if not file.is_relative_to(source) or not file.is_file():
                    raise ValueError('Manifest file must exist inside the input folder.')
                entries.append((file, row['conversation_id'], int(row['turn']), row.get('language') or language))
        entries.sort(key=lambda x: (x[1], x[2]))
        counts = {}
        for _, conversation, turn, _ in entries:
            counts[conversation] = counts.get(conversation, 0) + 1
            if not conversation or turn != counts[conversation]:
                raise ValueError('Each manifest conversation needs unique consecutive turns starting at 1.')
    else:
        entries = [(p, str(uuid.uuid4()), 1, language) for p in sorted(source.iterdir()) if p.is_file()]
    destination.mkdir(parents=True, exist_ok=True)
    run_id = str(uuid.uuid4())
    report = {'run_id': run_id, 'manifest_used': bool(manifest), 'files': []}
    blocked = set()
    for number, (file, conversation, turn, lang) in enumerate(entries, 1):
        folder = destination / f'{run_id}-{number:04d}'
        if conversation in blocked:
            folder.mkdir()
            record = {'status': 'skipped', 'stage': 'input', 'error': 'Earlier conversation turn failed; review before continuing.'}
            save_record(folder / 'record.json', record)
        else:
            record = pipeline.process(file, folder, f'{run_id}:{conversation}', str(turn), lang)
            if record['status'] == 'failed':
                blocked.add(conversation)
        report['files'].append({'input_index': number, 'input_file': redact(file.name),
            'conversation_id': conversation, 'turn': turn, 'status': record['status'],
            'record_path': str(folder / 'record.json')})
    report['successes'] = sum(r['status'] in ('ok', 'needs_clarification') for r in report['files'])
    report['failures'] = len(entries) - report['successes']
    save_record(destination / f'{run_id}-batch.json', report)
    return report
