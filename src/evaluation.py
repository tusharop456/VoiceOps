"""Gold is consumed only by scoring, after Agent.respond has returned."""
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from .agent import SYSTEM, redact
from .dataset import rows


def groups(value):
    return [x.strip() for x in value.split(';') if x.strip()]


def normalize(value):
    text = ''.join(str(unicodedata.digit(c)) if c.isdigit() else c for c in value.lower())
    months = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
    hindi = ['जनवरी', 'फ़रवरी', 'मार्च', 'अप्रैल', 'मई', 'जून', 'जुलाई', 'अगस्त', 'सितंबर', 'अक्टूबर', 'नवंबर', 'दिसंबर']
    for index, month in enumerate(months):
        text = text.replace(hindi[index], month)
        text = re.sub(rf'\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{month}\s+(\d{{4}})\b',
                      lambda m: f'{m[2]}-{index+1:02d}-{int(m[1]):02d}', text)
    number_words = {'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
        'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'twelve': 12,
        'fourteen': 14, 'fifteen': 15, 'thirty': 30, 'forty-nine': 49}
    for word, number in number_words.items():
        text = re.sub(rf'\b{word}\b', str(number), text)
    return re.sub(r'\s+', ' ', text).strip()


def contains(reply, fact):
    reply, fact = normalize(reply), normalize(fact)
    return bool(re.search(r'(?<!\w)' + re.escape(fact) + r'(?!\w)', reply))


def tool_score(expected, actual):
    """Check genuine events and transient proof equality; redact before persistence."""
    wanted = []
    for expression in groups(expected):
        call = re.fullmatch(r'(lookup_order|create_ticket)\((.*)\)', expression)
        if not call:
            return {'match': False, 'reason': 'unparsed expected tool schema'}
        args = {}
        for part in call[2].split(',') if call[2].strip() else []:
            argument = re.fullmatch(r'\s*(\w+)\s*=\s*[\'\"]?([\w-]+)[\'\"]?\s*', part)
            if not argument:
                return {'match': False, 'reason': 'unparsed expected tool schema'}
            args[argument[1]] = argument[2]
        wanted.append((call[1], args))
    if len(wanted) != len(actual):
        return {'match': False, 'expected_count': len(wanted), 'actual_count': len(actual)}
    for (name, args), event in zip(wanted, actual):
        if name != event['name']:
            return {'match': False}
        for key, value in args.items():
            if key == 'verification_value':
                # Agent never exposes proof. Evaluator checks digest transiently, drops it below.
                if event.get('_proof_digest') != hashlib.sha256(value.encode()).hexdigest():
                    return {'match': False}
            elif str(event.get('arguments', {}).get(key)) != value:
                return {'match': False}
        if name == 'create_ticket' and event.get('created') is not True:
            return {'match': False, 'reason': 'ticket not created'}
    return {'match': True}


def score(gold, result):
    reply = result['reply']
    include = [any(contains(reply, alternative.strip()) for alternative in fact.split(' / ')) for fact in groups(gold.get('must_include', ''))]
    exclude = [not any(contains(reply, alt.strip()) for alt in fact.split(' / ')) for fact in groups(gold.get('must_not_include', ''))]
    accepted = groups(gold.get('acceptable_decisions', '')) or [gold['expected_decision']]
    expected = set(groups(gold.get('gold_evidence', '')))
    retrieved = {c['section_id'] for c in result['sources']}
    initial = {c['section_id'] for c in result.get('retrieved_sources',[])}
    supporting = {c['section_id'] for c in result.get('supporting_evidence',[])}
    return {'decision_match': result['decision'] in accepted,
        'include_proxy': all(include), 'exclude_proxy': all(exclude),
        'include_checks': include, 'exclude_checks': exclude,
        'retrieval_recall': len(expected & retrieved) / len(expected) if expected else None,
        'initial_retrieval_recall': len(expected & initial) / len(expected) if expected and result.get('retrieved_sources') else None,
        'supporting_section_recall': len(expected & supporting) / len(expected) if expected else None,
        'missing_evidence': sorted(expected - retrieved),
        'tools': tool_score(gold.get('expected_tool_calls', ''), result['tool_events']) if 'expected_tool_calls' in gold else None,
        'label': 'Heuristic proxies, NOT semantic correctness; manual multilingual review required.'}


def clean_result(result):
    # Do not store transient proof hashes (four-digit hashes are reversible by enumeration).
    return {**result, 'tool_events': [{k: v for k, v in e.items() if not k.startswith('_')} for e in result['tool_events']]}


def manifest(config, mode, variant, conversations, retriever=None):
    files = sorted(p for p in config.dataset.rglob('*') if p.suffix in ('.md', '.csv', '.py') and p.name != 'tickets_created.csv')
    dataset_hash = hashlib.sha256(b''.join(p.relative_to(config.dataset).as_posix().encode() + p.read_bytes() for p in files)).hexdigest()
    code_hash = hashlib.sha256(b''.join(p.read_bytes() for p in sorted(Path(__file__).parent.glob('*.py')))).hexdigest()
    return {'model': config.model, 'mode': mode, 'variant': variant, 'conversations': conversations,
        'dataset_hash': dataset_hash, 'code_hash': code_hash, 'temperature': 0, 'reference_date': '2026-10-20',
        'prompt_hash': hashlib.sha256(SYSTEM.encode()).hexdigest(),
        'request_interval_seconds': config.interval, 'timeout_seconds': config.timeout,
        'max_api_attempts': config.attempts,
        'comparison_protocol': 'shared_verified_lookup_ticket_and_calculator_tools; document retrieval differs',
        'embedding_model': config.embedding_model, 'embedding_revision': config.embedding_revision,
        'index_hash': getattr(retriever, 'fingerprint', None), 'scoring': 'heuristic-proxies-v2-context-and-citation-separation'}


def evaluate(config, agent, output, limit=None, conversations=False, variant='question', resume=False):
    if conversations and variant != 'question':
        raise ValueError('Conversations contain customer_message, not an ASR column.')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    meta = manifest(config, agent.mode, variant, conversations, agent.retriever)
    meta_path = output / 'manifest.json'
    if meta_path.exists():
        if not resume:
            raise RuntimeError('Evaluation directory already exists; choose a new output or --resume.')
        if json.loads(meta_path.read_text()) != meta:
            raise RuntimeError('Resume conditions differ; use a new output directory.')
    else:
        meta_path.write_text(json.dumps(meta, indent=2), encoding='utf-8')
    dataset_rows = rows(config.dataset, 'practice/conversations.csv' if conversations else 'practice/questions.csv')
    units = defaultdict(list)
    for row in dataset_rows:
        units[row['conversation_id'] if conversations else row['id']].append(row)
    completed = 0
    failures = []
    run_id = hashlib.sha256(str(output.resolve()).encode()).hexdigest()[:16]
    for identity, unit in units.items():
        target = output / f'{identity}.json'
        if target.exists():
            continue
        if limit is not None and completed >= limit:
            break
        if conversations:
            unit.sort(key=lambda row: int(row['turn']))
        session_id = f'eval:{run_id}:{identity}'
        agent.sessions.pop(session_id, None)
        results = []
        try:
            for row in unit:
                # This whitelist is the only evaluator-to-agent input path.
                message = row['customer_message'] if conversations else row[variant]
                turn = row.get('turn', '1')
                result = agent.respond(message, session_id=session_id, turn_id=turn)
                checks = score(row, result)  # Gold first read here, after generation.
                safe = clean_result(result)
                # No source messages or gold/proof-bearing tool specifications persisted.
                results.append({'id': identity, 'turn': turn, 'result': safe, 'checks': checks})
            tmp = target.with_suffix('.tmp')
            tmp.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
            tmp.replace(target)
            completed += 1
        except (RuntimeError, ValueError) as error:
            # Completed units remain resumable; incomplete unit is replayed with ticket idempotency.
            failures.append({'unit': identity, 'error': str(error), 'completed_turns_saved': len(results)})
            (output / f'{identity}.partial.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
            if any(word in str(error).lower() for word in ('budget', 'quota', 'network', 'retry after', 'authentication')):
                break
        finally:
            agent.sessions.pop(session_id, None)
    if failures:
        (output / 'run_failure.json').write_text(json.dumps(failures, indent=2), encoding='utf-8')
    all_results = []
    for identity in units:
        p = output / f'{identity}.json'
        if p.exists():
            all_results.extend(json.loads(p.read_text(encoding='utf-8')))
    report = summarize(all_results)
    report.update({'completed_units': sum((output / f'{identity}.json').exists() for identity in units),
                   'total_units': len(units), 'failures_this_invocation': failures,
                   'requests_this_invocation': getattr(agent.llm, 'requests', None)})
    (output / 'summary.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    with (output / 'invocations.jsonl').open('a', encoding='utf-8') as log:
        log.write(json.dumps({'timestamp': datetime.now().isoformat(), 'max_requests': getattr(agent.llm,'max_requests',None),
            'summary':report, 'ticket_storage':str(agent.tools.journal) if hasattr(agent,'tools') else None})+'\n')
    review = [r for r in all_results if not r['checks']['decision_match'] or not r['checks']['include_proxy']
              or not r['checks']['exclude_proxy'] or r['checks']['missing_evidence']
              or (r['checks']['tools'] and not r['checks']['tools']['match'])]
    (output / 'manual_review.json').write_text(json.dumps(review, ensure_ascii=False, indent=2), encoding='utf-8')
    return report


def summarize(records):
    result = {'turns': len(records), 'label': 'Practice heuristic proxies; not semantic correctness or speech validation.'}
    for key in ('decision_match', 'include_proxy', 'exclude_proxy', 'retrieval_recall','initial_retrieval_recall','supporting_section_recall'):
        values = [r['checks'][key] for r in records if r['checks'].get(key) is not None]
        result[key] = sum(values) / len(values) if values else None
        result[key+'_denominator'] = len(values)
    tools = [r['checks']['tools']['match'] for r in records if r['checks']['tools'] is not None]
    result['tool_match'] = sum(tools) / len(tools) if tools else None
    return result


def compare(left, right):
    left, right = Path(left), Path(right)
    a, b = [json.loads((p / 'manifest.json').read_text()) for p in (left, right)]
    ignored = {'mode', 'index_hash'}
    if {k: v for k, v in a.items() if k not in ignored} != {k: v for k, v in b.items() if k not in ignored}:
        raise RuntimeError('Comparison rejected: model, dataset, variant or test conditions differ.')
    if {a['mode'], b['mode']} != {'baseline', 'rag'}:
        raise RuntimeError('Comparison requires baseline and RAG.')
    pattern = 'PC*.json' if a['conversations'] else 'PQ*.json'
    left_ids, right_ids = [{p.name for p in root.glob(pattern) if '.partial.' not in p.name} for root in (left, right)]
    if left_ids != right_ids or not left_ids:
        raise RuntimeError('Comparison requires identical nonempty evaluated question/conversation sets.')
    return {a['mode']: json.loads((left / 'summary.json').read_text()),
            b['mode']: json.loads((right / 'summary.json').read_text())}


def evaluate_retrieval(config, index, output, variant='question'):
    """Real retrieval-only measurements. No generation or agent-quality claims."""
    target = Path(output)
    if target.exists():
        raise RuntimeError('Retrieval output already exists; use a new file.')
    records = []
    for row in rows(config.dataset, 'practice/questions.csv'):
        sources = index.search(row[variant])
        expected = set(groups(row['gold_evidence']))
        actual = {c['section_id'] for c in sources}
        records.append({'id': row['id'], 'source_ids': sorted(actual),
            'recall': len(actual & expected) / len(expected) if expected else None,
            'precision': len(actual & expected) / max(1, len(actual)) if expected else None,
            'missing_evidence': sorted(expected - actual)})
    measured = [r for r in records if r['recall'] is not None]
    result = {'label': 'Real local retrieval only; NOT answer accuracy, baseline/RAG comparison, or speech validation.',
        'variant': variant, 'questions': len(records), 'questions_with_gold_evidence': len(measured),
        'mean_section_recall': sum(r['recall'] for r in measured) / len(measured) if measured else None,
        'mean_section_precision': sum(r['precision'] for r in measured) / len(measured) if measured else None,
        'index_fingerprint': index.fingerprint,
        'embedding_model': config.embedding_model, 'embedding_revision': config.embedding_revision,
        'records': records}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return {k: v for k, v in result.items() if k != 'records'}
