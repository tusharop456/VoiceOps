"""Reconcile genuine outputs/storage and verify frozen hashes; no provider calls."""
import csv,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def main():
    frozen=ROOT/'outputs/submission-20261030'
    old=json.loads((ROOT/'scratch/frozen-submission-hashes.json').read_text())
    audit={'frozen_unchanged':all((frozen/p).is_file() and hashlib.sha256((frozen/p).read_bytes()).hexdigest()==h for p,h in old.items()),'frozen_file_count':len(old)}
    audit['frozen_file_set_unchanged']={p.relative_to(frozen).as_posix() for p in frozen.rglob('*') if p.is_file()}==set(old)
    audit['frozen_unchanged']=audit['frozen_unchanged'] and audit['frozen_file_set_unchanged']
    root=ROOT/'outputs/revised-final-20261030'
    for arm in ('baseline','rag','conversations'):
        folder=root/arm
        records=[r for p in folder.glob('P*.json') if '.partial.' not in p.name for r in json.loads(p.read_text(encoding='utf-8'))]
        summary=json.loads((folder/'summary.json').read_text())
        events=[e for r in records for e in r['result']['tool_events'] if e['name']=='create_ticket' and e.get('created') is True]
        csv_path=folder/'tools/tickets_created.csv'
        tickets=list(csv.DictReader(csv_path.open(encoding='utf-8',newline=''))) if csv_path.exists() else []
        ids={r['ticket_id'] for r in tickets}
        invocations=[json.loads(line) for line in (folder/'invocations.jsonl').read_text().splitlines()]
        audit[arm]={'completed_units':summary['completed_units'],'total_units':summary['total_units'],
            'successful_ticket_events':len(events),'csv_records':len(tickets),'events_equal_csv':ids=={e['ticket_id'] for e in events},
            'request_attempts_total':sum(i['summary']['requests_this_invocation'] for i in invocations),'invocations':len(invocations),
            'flagged_turns':len(json.loads((folder/'manual_review.json').read_text(encoding='utf-8')))}
        meta=json.loads((folder/'manifest.json').read_text())
        audit[arm]['snapshot_source_matches']=hashlib.sha256(b''.join(p.read_bytes() for p in sorted((root/'source_snapshot/src').glob('*.py')))).hexdigest()==meta['code_hash']
    original=ROOT/'data/Capstone_Project_Dataset_FTTT_2026/tools/tickets_created.csv'
    before=json.loads((frozen/'original_ticket_storage_check.json').read_text())
    audit['original_ticket_csv_unchanged']=hashlib.sha256(original.read_bytes()).hexdigest()==before['sha256']
    (root/'audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    print(json.dumps(audit,indent=2))
    assert audit['frozen_unchanged'] and audit['original_ticket_csv_unchanged']
    assert all(audit[a]['events_equal_csv'] and audit[a]['snapshot_source_matches'] for a in ('baseline','rag','conversations'))

if __name__=='__main__':main()
