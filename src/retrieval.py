import hashlib
import json
import re
from pathlib import Path
from .config import ROOT
from .dataset import rows

AUTHORITY = {'policy': 0, 'agent_guide': 1, 'help': 2, 'faq': 3, 'marketing': 4, 'meta': 0}


def ingest(root):
    chunks = []
    for path in sorted((Path(root) / 'kb').glob('*.md')):
        raw = path.read_text(encoding='utf-8')
        _, header, body = raw.split('---', 2)
        meta = dict(line.split(':', 1) for line in header.strip().splitlines())
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        parts = re.split(r'(?m)^## \[([^\]]+)\] ', body)
        for i in range(1, len(parts), 2):
            chunks.append({**meta, 'filename': path.name, 'section_id': parts[i],
                           'authority': AUTHORITY[meta['doc_type']], 'text': parts[i+1].strip()})
            if meta['status'] == 'superseded':
                chunks[-1]['legacy_scope'] = 'Only electronics return window for deliveries before 2026-08-01, authorized by RET-3; other historical rules do not apply.'
    for row in rows(root, 'data/products.csv'):
        chunks.append({'section_id': 'products.csv:' + row['sku'], 'filename': 'products.csv',
                       'doc_id': row['sku'], 'version': 'dataset-2026-10-20', 'status': 'current',
                       'effective_from': '2026-10-20', 'doc_type': 'catalog', 'authority': 0,
                       'text': json.dumps(row, ensure_ascii=False)})
    return chunks


def permitted(chunk, legacy=False):
    if chunk['status'] != 'superseded':
        return True
    # RET-3 permits the old electronics window, not the old free pickup rule.
    return legacy and chunk['section_id'] == 'RETv3-2'


class Index:
    def __init__(self, config):
        self.config = config
        self.chunks = ingest(config.dataset)
        signature = json.dumps([self.chunks, config.embedding_model, config.embedding_revision, 2], sort_keys=True)
        self.fingerprint = hashlib.sha256(signature.encode()).hexdigest()
        self.cache = ROOT / '.cache' / self.fingerprint
        self.encoder = None

    def model(self):
        if self.encoder is None:
            from sentence_transformers import SentenceTransformer
            self.encoder = SentenceTransformer(self.config.embedding_model,
                revision=self.config.embedding_revision, cache_folder=str(ROOT / '.cache/models'),
                device='cpu', trust_remote_code=False)
        return self.encoder

    def encode_chunks(self):
        import numpy as np
        model = self.model()
        vectors = []
        # Pool token-sized segments so long policy tables aren't silently truncated.
        for chunk in self.chunks:
            tokens = model.tokenizer.encode(chunk['text'], add_special_tokens=False, verbose=False)
            width = model.max_seq_length - 8
            segments = [model.tokenizer.decode(tokens[i:i+width]) for i in range(0, len(tokens), width)] or ['']
            vector = model.encode(segments, normalize_embeddings=True).mean(axis=0)
            vectors.append(vector / max(float(np.linalg.norm(vector)), 1e-12))
        return np.array(vectors)

    def build(self):
        import numpy as np
        self.cache.mkdir(parents=True, exist_ok=True)
        path = self.cache / 'vectors.npy'
        if not path.exists():
            matrix = self.encode_chunks()
            with (self.cache / 'vectors.tmp').open('wb') as f:
                np.save(f, matrix)
            (self.cache / 'vectors.tmp').replace(path)
            (self.cache / 'chunks.json').write_text(json.dumps(self.chunks, ensure_ascii=False, indent=2), encoding='utf-8')
        self.matrix = np.load(path, allow_pickle=False)
        if self.matrix.shape[0] != len(self.chunks):
            raise RuntimeError('Invalid index cache; rebuild it.')
        return len(self.chunks)

    def search(self, query, legacy=False, k=10):
        import numpy as np
        if not hasattr(self, 'matrix'):
            self.build()
        vector = self.model().encode([query], normalize_embeddings=True)[0]
        scores = self.matrix @ vector
        terms = set(re.findall(r'\w+', query.lower()))
        damage_query = bool(re.search(r'damag|defect|broken|crack|torn|wrong item|kharab|toot|खराब|टूट', query, re.I))
        for i, chunk in enumerate(self.chunks):
            words = set(re.findall(r'\w+', chunk['text'].lower()))
            scores[i] += .15 * len(terms & words) / max(1, len(terms))
            if damage_query and chunk['section_id'].startswith('DWM-'):
                scores[i] += .25
        ranked = [int(i) for i in np.argsort(-scores) if permitted(self.chunks[i], legacy)
                  and not (damage_query and self.chunks[i]['doc_type'] == 'catalog')][:k]
        selected = {self.chunks[i]['section_id']: self.chunks[i] for i in ranked}
        # Exact public SKU references are deterministic anchors, not guessed product matches.
        skus = set(re.findall(r'\b[A-Z]{3}-\d{4}\b', query.upper()))
        for chunk in self.chunks:
            if chunk['filename'] == 'products.csv' and chunk['doc_id'] in skus:
                selected[chunk['section_id']] = chunk
        if skus:
            selected = {sid: c for sid, c in selected.items() if c['filename'] != 'products.csv' or c['doc_id'] in skus}
        # Include authoritative policy dependencies when a lower-authority shortcut is found.
        dependencies = {'FAQ-1': ['REF-2'], 'FAQ-3': ['DEL-2'], 'FAQH-4': ['PLS-2'],
                        'MKT-1': ['PLS-1', 'PLS-2'], 'WAR-2': ['MKS-3'],
                        'RET-2': ['RET-3', 'RET-8'], 'RETv3-2': ['RET-3', 'RET-6']}
        needed = {'KB-00.1'}
        # Intent dependencies are public policy, never practice IDs or reference answers.
        for pattern, section_ids in (
            (r'refund|रिफ[़]?ंड', ('REF-1','REF-2','REF-3','REF-4','REF-6','KB-00.3')),
            (r'deliver|courier|not.{0,15}home|घर|डिलीवरी|voucher|compensat|वाउचर', ('DEL-1','DEL-2','DEL-3','DEL-4','DEL-5','DEL-6','TRK-1','TRK-2','TRK-3')),
            (r'cancel|कैंसिल', ('CAN-1','CAN-2','CAN-3','CAN-4','REF-1')),
            (r'return|pickup|torn|वापस|पिकअप', ('RET-2','RET-3','RET-4','RET-6','RET-7','RET-8','DWM-2','REF-4')),
        ):
            if re.search(pattern, query, re.I):
                needed.update(s for s in section_ids if any(c['section_id']==s for c in self.chunks))
        if damage_query:
            needed.update(('DWM-1', 'DWM-2', 'DWM-3', 'ESC-1', 'ESC-2', 'ESC-4'))
        if any(c['filename'] == 'products.csv' for c in selected.values()):
            needed.update(('WAR-1', 'WAR-2', 'MKS-3', 'RET-2', 'RET-3'))
        for sid in selected:
            needed.update(dependencies.get(sid, []))
        for chunk in self.chunks:
            if chunk['section_id'] in needed:
                selected[chunk['section_id']] = chunk
        pincodes = set(re.findall(r'(?<!\d)\d{6}(?!\d)', query))
        if pincodes:
            for row in rows(self.config.dataset, 'data/pincodes.csv'):
                if row['pincode'] in pincodes:
                    sid = 'pincodes.csv:' + row['pincode']
                    selected[sid] = {'section_id': sid, 'filename': 'pincodes.csv', 'doc_id': row['pincode'],
                        'version': 'dataset-2026-10-20', 'status': 'current', 'effective_from': '2026-10-20',
                        'doc_type': 'reference', 'authority': 0, 'text': json.dumps(row)}
        return sorted(selected.values(), key=lambda c: c['authority'])
