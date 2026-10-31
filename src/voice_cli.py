import json
import uuid
from pathlib import Path
from .speech import Gnani
from .voice_pipeline import VoicePipeline, batch, save_record


def run(args, config):
    if args.command == 'ui':
        print('Starting local UI: loading configuration (no API requests).', flush=True)
    speech = Gnani(max_requests=args.max_requests)
    args.language = args.language or speech.config.language
    client = None
    try:
        if args.command == 'retry-tts':
            if not args.record:
                raise ValueError('--record is required')
            result = VoicePipeline(None, speech).retry_tts(args.record)
        else:
            source = args.input
            destination = Path(args.output) / str(uuid.uuid4())
            if args.command == 'speech-smoke':
                destination.mkdir(parents=True)
                report = {'synthetic_input': not bool(source), 'status': 'running'}
                try:
                    if not source:
                        source = destination / 'synthetic-input.wav'
                        source.write_bytes(speech.synthesize('How long does a refund to ZentroMart Wallet take?', args.language))
                    report['input_tts'] = 'passed' if report['synthetic_input'] else 'not needed'
                except RuntimeError as error:
                    report.update(status='failed', stage='input_tts', error=str(error))
                    save_record(destination / 'smoke.json', report)
                    print(json.dumps(report, indent=2))
                    return 1
            if args.command in ('voice', 'batch') and not source:
                raise ValueError('--input is required')
            config.require_api()
            from .llm import Gemini
            from .retrieval import Index
            from .agent import Agent
            client = Gemini(config, max_requests=args.max_requests)
            if args.command == 'ui':
                print('Loading local retrieval index; waiting to bind HTTP port.', flush=True)
            index = Index(config)
            index.build()
            pipeline = VoicePipeline(Agent(config, client, 'rag', index), speech)
            if args.command == 'ui':
                from .voice_ui import serve
                print('Retrieval index ready; starting HTTP server.', flush=True)
                serve(pipeline, args.output, args.port)
                return 0
            if args.command == 'batch':
                result = batch(pipeline, source, args.output, args.manifest, args.language)
            else:
                result = pipeline.process(source, destination / 'turn' if args.command == 'speech-smoke' else destination,
                                          language=args.language)
                if args.command == 'speech-smoke':
                    report.update(status=result['status'], result=result, gemini_requests=client.requests,
                                  gnani_requests=speech.requests, human_recording_validated=bool(args.input))
                    save_record(destination / 'smoke.json', report)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result.get('status') == 'failed' or result.get('failures', 0) else 0
    finally:
        speech.close()
        if client:
            client.close()
