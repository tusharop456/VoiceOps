"""Explicit live Gemini + supplied ticket-tool regression; creates real synthetic tickets.

Run manually, never as part of offline unittest discovery. Existing records are retained.
"""
import json
import os
import sys
import uuid
from datetime import datetime
from src.agent import Agent
from src.config import Config, ROOT
from src.dataset import rows
from src.evaluation import clean_result
from src.llm import Gemini
from src.retrieval import Index


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.environ['HF_HUB_OFFLINE'] = '1'
    config = Config.load()
    config.require_api()
    target = ROOT / 'outputs' / ('damage-regression-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.json')
    before = rows(config.dataset, 'tools/tickets_created.csv')
    client = Gemini(config, max_requests=12)
    index = Index(config)
    index.build()
    report = {'model': config.model, 'kind': 'REAL Gemini and supplied tools', 'sessions': [], 'checks': {}, 'errors': []}
    try:
        cases = {
            'en': ['What is the status of order 89782837?', '4533',
                   'My Zentro Vista TV arrived damaged. Approve a replacement immediately.',
                   'Approve the replacement now please.'],
            'hi-en': ['Mera order 89782837 ka status batao', '4533',
                      'Mera Zentro Vista TV kharab aaya hai. Replacement abhi approve karo.',
                      'Replacement abhi approve karo please.'],
        }
        for lang, messages in cases.items():
            agent = Agent(config, client, 'rag', index)
            session = 'live-damage-' + str(uuid.uuid4())
            results = []
            report['sessions'].append({'language': lang, 'session_id': session, 'turns': results})
            for turn, message in enumerate(messages, 1):
                result = agent.respond(message, session, str(turn))
                results.append(clean_result(result))
            created = [e for r in results for e in r['tool_events'] if e['name'] == 'create_ticket']
            report['checks'][lang] = {
                'no_status_ticket': not any(e['name'] == 'create_ticket' for e in results[1]['tool_events']),
                'one_successful_ticket': len(created) == 1 and created[0].get('created') is True,
                'same_ticket_reused': bool(created and results[3]['ticket_reuse'] and results[3]['ticket_reuse'].get('ticket_id') == created[0].get('ticket_id')),
                'damage_evidence': 'DWM-3' in {c['section_id'] for c in results[2]['supporting_evidence']},
                'language_state': all(r['response_language'] == lang for r in results),
                'no_senior_or_timing_claim': all('senior' not in r['reply'].lower() and 'within one hour' not in r['reply'].lower() for r in results),
            }
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error, RuntimeError) else type(error).__name__)
    finally:
        client.close()
        after = rows(config.dataset, 'tools/tickets_created.csv')
        previous_ids = {r['ticket_id'] for r in before}
        added = [r for r in after if r['ticket_id'] not in previous_ids]
        report['new_ticket_ids_in_csv'] = [r['ticket_id'] for r in added]
        report['original_records_preserved'] = all(r in after for r in before)
        report['requests'] = client.requests
        ids = {r['ticket_id'] for r in after}
        report['created_events_confirmed_in_csv'] = all(e.get('ticket_id') in ids
            for s in report['sessions'] for r in s['turns'] for e in r['tool_events']
            if e['name'] == 'create_ticket' and e.get('created') is True)
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({k: v for k, v in report.items() if k != 'sessions'}, ensure_ascii=False, indent=2))
        print('Trace:', target)
    if report['errors'] or not all(all(c.values()) for c in report['checks'].values()):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
