"""Real, cached local embeddings. No LLM, no gold practice data, no synthetic answers."""
import json
import os
import sys
from src.config import Config
from src.retrieval import Index


def main():
    os.environ['HF_HUB_OFFLINE'] = '1'
    sys.stdout.reconfigure(encoding='utf-8')
    index = Index(Config.load())
    print(json.dumps({'records': index.build(), 'fingerprint': index.fingerprint}))
    cases = [
        ('How long does a UPI refund take?', {'REF-2'}),
        ('Electronics return window after August 2026', {'RET-3', 'RET-2'}),
        ('Mera wallet refund kab milega?', {'REF-2'}),
        ('रिफंड कितने दिनों में आएगा?', {'REF-2'}),
        ('SKU ELE-0012 warranty', {'products.csv:ELE-0012', 'WAR-2', 'MKS-3'}),
    ]
    failures = []
    for query, expected in cases:
        result = index.search(query)
        ids = {c['section_id'] for c in result}
        passed = expected <= ids and all(c['status'] != 'superseded' for c in result)
        print(json.dumps({'query': query, 'pass': passed, 'source_ids': sorted(ids)}, ensure_ascii=False))
        if not passed:
            failures.append(query)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
