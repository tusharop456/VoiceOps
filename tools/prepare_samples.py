"""Curate portable excerpts from genuine saved responses; never edit original runs."""
import hashlib,json,shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    target=ROOT/'sample_outputs';target.mkdir(exist_ok=True)
    revised=ROOT/'outputs/revised-final-20261030'
    provenance=[]
    for identity in ('PQ0008','PQ0009','PQ0013'):
        source=revised/'rag'/(identity+'.json')
        destination=target/(identity+'.json')
        transformation='none'
        if source.exists():shutil.copy2(source,destination)
        else:
            source=ROOT/'outputs/revised-targeted-3d8a4204-fbc5-4952-82fa-f7a18efe3718/results.json'
            row=next(r for r in json.loads(source.read_text(encoding='utf-8'))['records'] if r['id']==identity)
            destination.write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf-8')
            transformation='Extracted one genuine targeted record; text/evidence unchanged. Not a full-suite result or score.'
        provenance.append({'sample':destination.relative_to(ROOT).as_posix(),'source':source.relative_to(ROOT).as_posix(),
                           'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'transformation':transformation})
    batch=ROOT/'outputs/revised-final-clean-audio-batch'
    summaries=list(batch.glob('*-batch.json'))
    if len(summaries)!=1:raise RuntimeError('Select exactly one genuine clean audio batch')
    summary=json.loads(summaries[0].read_text(encoding='utf-8'))
    for file in summary['files']:
        source=Path(file['record_path']);record=json.loads(source.read_text(encoding='utf-8'))
        kind='audio' if record['status']=='ok' else 'corrupt_audio'
        folder=target/kind;folder.mkdir(exist_ok=True)
        portable={**record,'record_path':'record.json','audio_path':'reply.wav' if record.get('audio_path') else None}
        (folder/'record.json').write_text(json.dumps(portable,ensure_ascii=False,indent=2),encoding='utf-8')
        for name in ('reply.wav','reply.txt','evidence.json'):
            if (source.parent/name).exists():shutil.copy2(source.parent/name,folder/name)
        provenance.append({'sample':(folder/'record.json').relative_to(ROOT).as_posix(),
            'source':source.relative_to(ROOT).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'transformation':'Only record_path/audio_path made relative; model text, transcript, evidence and WAV unchanged.',
            'input_kind':'Gnani-generated synthetic customer question; not human microphone validation',
            'validation_version':'Successful interim clean batch before final structured-output/citation repair; not final-code live speech validation.'})
    final_summary=json.loads(next((ROOT/'outputs/final-clean-audio-batch').glob('*-batch.json')).read_text())
    failed=next(f for f in final_summary['files'] if f['input_file']=='wallet.wav')
    failed_source=Path(failed['record_path']);blocked=target/'final_audio_quota_blocked';blocked.mkdir(exist_ok=True)
    record=json.loads(failed_source.read_text(encoding='utf-8'));record.update(record_path='record.json',audio_path=None)
    (blocked/'record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    provenance.append({'sample':'sample_outputs/final_audio_quota_blocked/record.json','source':failed_source.relative_to(ROOT).as_posix(),
        'transformation':'Path portability only; actual final-code Gemini quota failure, no fabricated TTS audio.'})
    complete=all(json.loads((revised/a/'summary.json').read_text())['completed_units']==json.loads((revised/a/'summary.json').read_text())['total_units'] for a in ('baseline','rag','conversations'))
    final_label='revised_final' if complete else 'revised_final_PENDING'
    for label,source_root in [('frozen_v1',ROOT/'outputs/submission-20261030'),(final_label,revised)]:
        for arm in ('baseline','rag','conversations'):
            destination=target/'benchmarks'/label/arm;destination.mkdir(parents=True,exist_ok=True)
            for name in ('manifest.json','summary.json'):
                shutil.copy2(source_root/arm/name,destination/name)
    (target/'provenance.json').write_text(json.dumps(provenance,indent=2),encoding='utf-8')
    (target/'README.md').write_text('''# Genuine selected outputs

The question files are genuine final-code targeted records (or full-run records after resumption).
They are not a representative quality sample or a full benchmark. Transformations/source hashes are
listed in provenance.json. Full local runs remain under outputs/, excluded from publishing.

audio/ is a genuine INTERIM clean-environment Gnani STT -> Gemini agent -> Gnani TTS result, before
the final citation repair. Input was Gnani-generated, not human speech. Open audio/reply.wav.
final_audio_quota_blocked/ preserves the final-code retry that hit Gemini daily quota after STT;
it has no fabricated reply audio. Final-code live TTS and full metrics remain pending quota recovery.
corrupt_audio/ is the genuine local decoding failure; it has no fabricated reply or audio.
Path-only portability transformations and source hashes are listed in provenance.json.

benchmarks/frozen_v1 and benchmarks/revised_final_PENDING retain separate manifests/summaries.
PENDING summaries are raw partial progress, not final metrics. Their tool protocols differ; never merge
scores or claim overall accuracy from literal/label checks. All missing final scores are withheld.
''',encoding='utf-8')
    print('Prepared genuine samples with provenance; originals unchanged.')

if __name__=='__main__':main()
