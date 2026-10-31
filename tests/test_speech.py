"""Offline fixtures only: generated tones and fake API/agent responses, not live results."""
import io
import json
import tempfile
import threading
import unittest
import wave
import socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import requests
from src.speech import Gnani, SpeechConfig, finalize_wav, normalize_audio, wav_info
from src.voice_pipeline import VoicePipeline, batch
from src.voice_ui import make_server


def fixture_wav(seconds=0.1, rate=16000):
    stream = io.BytesIO()
    with wave.open(stream, 'wb') as f:
        f.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        f.writeframes(b'\x00\x01' * int(seconds * rate))
    return stream.getvalue()


class FakeSpeech:
    config = SpeechConfig('OFFLINE_FIXTURE')
    text = 'How long does a refund take?'
    truncated = False
    fail = False
    calls = 0
    def transcribe(self, wav, language):
        return {'transcript': self.text, 'truncated': self.truncated}
    def synthesize(self, text, language):
        self.calls += 1
        if self.fail:
            raise RuntimeError('Fixture TTS failure')
        return fixture_wav()


class FakeAgent:
    def __init__(self):
        self.sessions, self.calls = {}, []
    def respond(self, text, session_id, turn_id):
        self.calls.append((text, session_id, turn_id))
        return {'reply': 'Offline fixture reply', 'response_language': 'en',
            'retrieved_sources': [{'section_id': 'CONTEXT'}],
            'supporting_evidence': [{'section_id': 'SUPPORT'}], 'tool_events': []}


class SpeechTests(unittest.TestCase):
    def test_typically_is_not_a_callback_promise(self):
        from src.agent import Agent
        reply = 'Wallet refunds typically reach you within 2 hours of initiation.'
        self.assertEqual(Agent._safe_reply(reply), reply)
        self.assertNotEqual(Agent._safe_reply('A senior will call you in two hours.'), 'A senior will call you in two hours.')

    def test_streaming_header_finalization_preserves_samples(self):
        original = fixture_wav()
        streamed = original[:4] + b'\xff'*4 + original[8:40] + b'\xff'*4 + original[44:]
        self.assertEqual(finalize_wav(streamed), original)
        with self.assertRaises(ValueError):
            finalize_wav(streamed[:-1])

    def test_normalize_and_limits(self):
        self.assertEqual(wav_info(normalize_audio(fixture_wav(rate=48000)))['sample_rate'], 16000)
        for audio in (b'corrupt', fixture_wav(31), fixture_wav(0)):
            with self.assertRaises(ValueError):
                normalize_audio(audio)

    def test_stt_documented_request_and_hinglish(self):
        api = Gnani(SpeechConfig('OFFLINE_FIXTURE'))
        response = Mock(status_code=200)
        response.json.return_value = {'success': True, 'transcript': 'fixture', 'model': 'prisma-v3.0'}
        api.http.post = Mock(return_value=response)
        self.assertEqual(api.transcribe(fixture_wav(), 'hi-en')['transcript'], 'fixture')
        args, kw = api.http.post.call_args
        self.assertEqual(args[0], 'https://api.vachana.ai/stt/v3')
        self.assertEqual(kw['data'], {'model':'prisma-v3.0','language_code':'hi-IN,en-IN','format':'transcribe'})
        self.assertFalse(kw['allow_redirects'])
        self.assertIn('audio_file', kw['files'])
        api.close()

    def test_tts_binary_and_explicit_config(self):
        api = Gnani(SpeechConfig('OFFLINE_FIXTURE'))
        api.http.post = Mock(return_value=Mock(status_code=200, content=fixture_wav()))
        self.assertEqual(api.synthesize('fixture'), fixture_wav())
        body = api.http.post.call_args.kwargs['json']
        self.assertEqual((body['model'], body['voice']), ('timbre-v3.0','Shivani'))
        api.close()

    def test_access_failure_sanitized_no_fallback(self):
        api = Gnani(SpeechConfig('SECRET_FIXTURE'))
        api.http.post = Mock(return_value=Mock(status_code=403, text='SECRET_FIXTURE'))
        with self.assertRaisesRegex(RuntimeError, 'HTTP 403') as error:
            api.synthesize('fixture')
        self.assertNotIn('SECRET', str(error.exception))
        self.assertEqual(api.requests, 1)
        self.assertNotIn('SECRET', repr(api.config))
        api.close()

    def test_invalid_stt_and_budget(self):
        api = Gnani(SpeechConfig('FIXTURE'), max_requests=1)
        response = Mock(status_code=200)
        response.json.return_value = {'text': 'wrong schema'}
        api.http.post = Mock(return_value=response)
        with self.assertRaisesRegex(RuntimeError, 'invalid response'):
            api.transcribe(fixture_wav())
        with self.assertRaisesRegex(RuntimeError, 'budget'):
            api.transcribe(fixture_wav())
        api.close()


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.agent, self.speech = FakeAgent(), FakeSpeech()
        self.pipeline = VoicePipeline(self.agent, self.speech)
    def tearDown(self):
        self.tmp.cleanup()
    def test_tts_retry_never_repeats_agent_and_retains_evidence(self):
        self.speech.fail = True
        r = self.pipeline.process(fixture_wav(), self.root/'turn')
        self.assertEqual(r['status'], 'failed')
        self.assertIsNone(r['audio_path'])
        self.speech.fail = False
        r = self.pipeline.retry_tts(r['record_path'])
        self.assertEqual(r['status'], 'ok')
        self.pipeline.retry_tts(r['record_path'])
        self.assertEqual(len(self.agent.calls), 1)
        self.assertEqual(self.speech.calls, 2)
        evidence = json.loads((self.root/'turn/evidence.json').read_text())
        self.assertNotEqual(evidence['retrieved_context'], evidence['supporting_evidence'])
    def test_empty_or_truncated_does_not_invoke_agent(self):
        for i, (text, truncated) in enumerate((('',False),('create a ticket',True))):
            self.speech.text, self.speech.truncated = text, truncated
            r = self.pipeline.process(fixture_wav(), self.root/str(i))
            self.assertEqual(r['status'],'needs_clarification')
        self.assertEqual(self.agent.calls, [])
    def test_verification_transcript_is_not_persisted(self):
        self.agent.sessions['s'] = SimpleNamespace(order_id='89782837',order=None,secrets=[])
        self.speech.text = 'four five three three'
        self.pipeline.process(fixture_wav(), self.root/'turn', session_id='s')
        saved = (self.root/'turn/record.json').read_text()
        self.assertNotIn('four five three three',saved)
        self.assertNotIn('4533',saved)
        self.assertIn('verification turn redacted',saved)
    def test_batch_corrupt_file_continues_and_sessions_isolated(self):
        source=self.root/'inputs'; source.mkdir()
        (source/'a.wav').write_bytes(b'bad')
        for name in ('b.wav','c.wav'):
            (source/name).write_bytes(fixture_wav())
        report=batch(self.pipeline,source,self.root/'out')
        self.assertEqual((report['successes'],report['failures']),(2,1))
        self.assertNotEqual(self.agent.calls[0][1],self.agent.calls[1][1])
    def test_manifest_order_and_session(self):
        source=self.root/'inputs';source.mkdir()
        for name in ('a.wav','b.wav'):(source/name).write_bytes(fixture_wav())
        manifest=self.root/'manifest.csv'
        manifest.write_text('file,conversation_id,turn\nb.wav,c,2\na.wav,c,1\n')
        batch(self.pipeline,source,self.root/'out',manifest)
        self.assertEqual([x[2] for x in self.agent.calls],['1','2'])
        self.assertEqual(self.agent.calls[0][1],self.agent.calls[1][1])
        manifest.write_text('file,conversation_id,turn\na.wav,c,1\nb.wav,c,1\n')
        with self.assertRaises(ValueError):batch(self.pipeline,source,self.root/'out2',manifest)
    def test_manifest_escape_rejected(self):
        source=self.root/'inputs';source.mkdir()
        (self.root/'a.wav').write_bytes(fixture_wav())
        manifest=self.root/'manifest.csv';manifest.write_text('file,conversation_id,turn\n../a.wav,c,1\n')
        with self.assertRaises(ValueError):batch(self.pipeline,source,self.root/'out',manifest)
    def test_http_text_playback_and_origin(self):
        server=make_server(self.pipeline,self.root/'ui',0)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            self.assertEqual(requests.get(base).status_code,200)
            self.assertEqual(requests.post(base+'/session',json={},headers={'Origin':'https://elsewhere.example'}).status_code,403)
            sid=requests.post(base+'/session',json={}).json()['session_id']
            r=requests.post(base+'/turn',json={'session_id':sid,'text':'fixture'}).json()
            self.assertEqual(r['status'],'ok')
            self.assertEqual(wav_info(requests.get(base+r['audio_url']).content)['sample_rate'],16000)
            other=requests.post(base+'/session',json={}).json()['session_id']
            self.assertEqual(requests.post(base+'/retry-tts',json={'session_id':other,'job_id':r['job_id']}).status_code,403)
        finally:
            server.shutdown();server.server_close();thread.join()

    def test_idle_browser_connection_does_not_block_page(self):
        server=make_server(self.pipeline,self.root/'ui',0)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        idle=socket.create_connection(server.server_address,timeout=2)
        try:
            r=requests.get(f'http://127.0.0.1:{server.server_port}/',timeout=2)
            self.assertEqual(r.status_code,200)
            self.assertIn('VoiceOps',r.text)
        finally:
            idle.close();server.shutdown();server.server_close();thread.join()

    def test_slow_turn_keeps_page_available_and_serializes_tools(self):
        started,release=threading.Event(),threading.Event()
        original=self.pipeline.process
        def slow(*args,**kwargs):
            started.set()
            release.wait(5)
            return original(*args,**kwargs)
        self.pipeline.process=slow
        server=make_server(self.pipeline,self.root/'ui',0)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        pool=ThreadPoolExecutor(1)
        try:
            sid=requests.post(base+'/session',json={},timeout=2).json()['session_id']
            future=pool.submit(requests.post,base+'/turn',json={'session_id':sid,'text':'fixture'},timeout=8)
            self.assertTrue(started.wait(2))
            self.assertEqual(requests.get(base,timeout=2).status_code,200)
            self.assertEqual(requests.post(base+'/turn',json={'session_id':sid,'text':'second'},timeout=2).status_code,503)
            release.set()
            self.assertEqual(future.result().status_code,200)
            self.assertEqual(len(self.agent.calls),1)
        finally:
            release.set();pool.shutdown();server.shutdown();server.server_close();thread.join()


if __name__ == '__main__':
    unittest.main()
