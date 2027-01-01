import argparse
import importlib.metadata
import json
import sys
import uuid
from pathlib import Path
from src.config import Config, ROOT


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='VoiceOps support agent. Use demo for an offline order lookup.')
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('speech-smoke', 'voice', 'batch', 'ui', 'retry-tts'):
        speech = sub.add_parser(command)
        speech.add_argument('--input')
        speech.add_argument('--output', default='outputs/voice')
        speech.add_argument('--manifest')
        speech.add_argument('--record')
        speech.add_argument('--language', choices=['en-IN', 'hi-IN', 'hi-en'])
        speech.add_argument('--port', type=int, default=8770)
        speech.add_argument('--max-requests', type=int, default=20)
    demo = sub.add_parser('demo', help='Offline synthetic lookup only (no API or benchmark)')
    demo.add_argument('--order', default='90000001')
    demo.add_argument('--proof', help='Fictional demo proof only')
    sub.add_parser('doctor')
    sub.add_parser('extract')
    sub.add_parser('validate')
    sub.add_parser('list-models')
    sub.add_parser('check-llm')
    sub.add_parser('index')
    retrieval_eval = sub.add_parser('evaluate-retrieval')
    retrieval_eval.add_argument('--variant', choices=['question', 'asr_text'], default='question')
    retrieval_eval.add_argument('--output', required=True)
    chat = sub.add_parser('chat')
    chat.add_argument('--mode', choices=['baseline', 'rag'], default='rag')
    chat.add_argument('--max-requests', type=int, default=50)
    evaluate = sub.add_parser('evaluate')
    evaluate.add_argument('--mode', choices=['baseline', 'rag'], required=True)
    evaluate.add_argument('--limit', type=int, help='Number of new questions or complete conversations')
    evaluate.add_argument('--conversations', action='store_true')
    evaluate.add_argument('--variant', choices=['question', 'asr_text'], default='question')
    evaluate.add_argument('--max-requests', type=int, default=20, help='Hard HTTP attempt budget, including retries')
    evaluate.add_argument('--output', required=True)
    evaluate.add_argument('--resume', action='store_true')
    compare = sub.add_parser('compare')
    compare.add_argument('baseline')
    compare.add_argument('rag')
    args = parser.parse_args()
    if args.command == 'demo':
        from src.tool_adapter import ToolAdapter
        result = ToolAdapter(ROOT / 'demo').lookup(args.order, args.proof)
        print(json.dumps({'synthetic': True, **result}))
        return 0
    config = Config.load()
    if args.command in ('index', 'evaluate-retrieval', 'chat', 'evaluate', 'voice', 'batch', 'ui', 'speech-smoke'):
        if not (config.dataset / 'tools/tools.py').is_file():
            parser.error('External dataset missing or incomplete. Check DATASET_DIR or run python run.py demo.')

    if args.command in ('speech-smoke', 'voice', 'batch', 'ui', 'retry-tts'):
        from src.voice_cli import run
        return run(args, config)
    from src.dataset import extract, validate
    if args.command == 'extract':
        archive = ROOT / 'Capstone_Project_Dataset_FTTT_2026.zip'
        if not archive.is_file():
            parser.error(f'Missing external {archive.name}. For a public example run python run.py demo.')
        extract(archive, ROOT / 'data')
        return
    if args.command in ('validate', 'doctor'):
        validate(config.dataset)
        if args.command == 'doctor':
            for name in ('google-genai', 'sentence-transformers', 'numpy', 'python-dotenv'):
                try:
                    print(f'{name}: {importlib.metadata.version(name)}')
                except importlib.metadata.PackageNotFoundError:
                    print(f'{name}: MISSING')
            print('Gemini key: ' + ('configured (not validated)' if config.key else 'MISSING; live checks NOT RUN'))
            print('Gemini model: ' + (config.model or 'NOT SELECTED'))
            from src.retrieval import Index
            index = Index(config)
            print('Embedding vectors: ' + ('cached (use index to validate)' if (index.cache / 'vectors.npy').exists() else 'NOT BUILT'))
            from src.speech import SpeechConfig
            print('Gnani key: ' + ('configured (not validated by doctor)' if SpeechConfig.load().key else 'MISSING'))
            print('Reference date: 2026-10-20; use speech-smoke to validate speech APIs.')
        return
    if args.command == 'compare':
        from src.evaluation import compare
        print(json.dumps(compare(args.baseline, args.rag), indent=2))
        return
    from src.retrieval import Index
    if args.command == 'index':
        index = Index(config)
        print(f'Indexed {index.build()} section/catalog records. Cache: {index.fingerprint}')
        return
    if args.command == 'evaluate-retrieval':
        from src.evaluation import evaluate_retrieval
        index = Index(config)
        index.build()
        print(json.dumps(evaluate_retrieval(config, index, args.output, args.variant), indent=2))
        return
    config.require_api(model=args.command != 'list-models')
    from src.llm import Gemini
    client = Gemini(config, max_requests=getattr(args, 'max_requests', 3))
    try:
        if args.command == 'list-models':
            print(json.dumps({'visible_models': client.models(), 'generation_status': 'NOT TESTED'}, indent=2))
        elif args.command == 'check-llm':
            result = client.generate('Reply with JSON {"ok": true}.', {'message': 'API connectivity smoke test'})
            if result.get('ok') is not True:
                raise RuntimeError('Generation returned but smoke response was invalid.')
            print(json.dumps({'model': config.model, 'generation': 'PASS', 'requests': client.requests}))
        else:
            from src.agent import Agent
            index = Index(config) if args.mode == 'rag' else None
            if index:
                index.build()
            tools = None
            if args.command == 'evaluate':
                from src.tool_adapter import ToolAdapter
                storage = Path(args.output).resolve() / 'tools'
                tools = ToolAdapter(config.dataset, storage / 'ticket_journal.json', storage / 'tickets_created.csv')
            agent = Agent(config, client, args.mode, index, tools)
            if args.command == 'chat':
                session = str(uuid.uuid4())
                trace = ROOT / 'outputs' / f'chat-{session}.jsonl'
                trace.parent.mkdir(parents=True, exist_ok=True)
                print('Text chat. /new resets session; /quit exits. Redacted result/tool traces: ' + str(trace))
                while True:
                    message = input('You: ')
                    if message == '/quit':
                        break
                    if message == '/new':
                        agent.sessions.clear()
                        session = str(uuid.uuid4())
                        continue
                    result = agent.respond(message, session)
                    print(result['reply'])
                    print('Retrieved context: ' + ', '.join(c['section_id'] for c in result['retrieved_sources']))
                    print('Supporting evidence: ' + ', '.join(c['section_id'] for c in result['supporting_evidence']))
                    from src.evaluation import clean_result
                    with trace.open('a', encoding='utf-8') as handle:
                        handle.write(json.dumps({'session_id': session, **clean_result(result)}, ensure_ascii=False) + '\n')
            else:
                from src.evaluation import evaluate
                result = evaluate(config, agent, args.output, args.limit, args.conversations, args.variant, args.resume)
                print(json.dumps(result, indent=2))
                if result['failures_this_invocation']:
                    return 1
    finally:
        client.close()
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (RuntimeError, ValueError, ImportError, OSError) as error:
        # Expected application errors are curated; network errors must not expose request bodies.
        print(str(error) if isinstance(error, (RuntimeError, ValueError)) else f'{type(error).__name__}: check dependencies, dataset and local file access.', file=sys.stderr)
        raise SystemExit(1)
