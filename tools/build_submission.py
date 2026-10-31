"""Allowlisted, credential-checked submission ZIP. No network or publication."""
import hashlib,json,os,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    required=['README.md','.env.example','requirements.txt','requirements-lock.txt','run.py','report.pdf','demo.mp4','SUBMISSION_CHECKLIST.md','PUBLICATION_CHECKS.md']
    missing=[name for name in required if not (ROOT/name).is_file()]
    if missing:raise RuntimeError('Missing required preparation artifacts: '+', '.join(missing))
    check=json.loads((ROOT/'submission_checks.json').read_text(encoding='utf-8'))
    pdf=ROOT/'report.pdf'
    if not 1<=check['report_pages']<=4 or check['report_sha256']!=hashlib.sha256(pdf.read_bytes()).hexdigest():
        raise RuntimeError('Report page/hash validation required')
    frozen=ROOT/'outputs/submission-20261030'
    inventory=json.loads((ROOT/'scratch/frozen-submission-hashes.json').read_text(encoding='utf-8'))
    if {p.relative_to(frozen).as_posix() for p in frozen.rglob('*') if p.is_file()} != set(inventory):
        raise RuntimeError('Frozen file set changed; refuse packaging')
    if any(not (frozen/path).exists() or hashlib.sha256((frozen/path).read_bytes()).hexdigest()!=digest for path,digest in inventory.items()):
        raise RuntimeError('Frozen run changed; refuse packaging')
    secrets=[]
    if (ROOT/'.env').exists():
        for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
            if '=' in line:
                key,value=line.split('=',1)
                if key.strip() in ('GEMINI_API_KEY','GNANI_API_KEY') and len(value.strip().strip('"\''))>=8:
                    secrets.append(value.strip().strip('"\'').encode())
    entries={Path(name):ROOT/name for name in required}
    for folder,patterns in [('src',('*.py','*.js','*.html')),('tests',('*.py','*.cjs')),('tools',('*.py',)),('sample_outputs',('*',))]:
        for pattern in patterns:
            for p in (ROOT/folder).rglob(pattern):
                if p.is_file() and '__pycache__' not in p.parts and 'revised_final_PENDING' not in p.parts:entries[p.relative_to(ROOT)]=p
    for name in ('ARCHITECTURE.md','SPEECH.md','DAMAGE_INCIDENT.md','SUBMISSION_MEASUREMENTS.md','FAILURE_REVIEW.md','frozen_case_triage.csv','REVISED_MEASUREMENTS.md','DEMO_SCRIPT.md','FINAL_RESULTS_REVIEW.md','final_semantic_review.csv','FINAL_AUDIO_COMMANDS.md'):
        p=ROOT/'docs'/name
        if p.exists():entries[p.relative_to(ROOT)]=p
    for name in ('.gitignore','.gitattributes','PROJECT_STATUS.md','NEXT_STEPS.md','submission_checks.json'):
        entries[Path(name)]=ROOT/name
    entries[Path('tools/requirements-report.txt')]=ROOT/'tools/requirements-report.txt'
    for relative,p in entries.items():
        if any(part in ('.env','.venv','.cache','data','outputs','scratch','audio_inputs','.git','__pycache__') for part in relative.parts):
            raise RuntimeError('Disallowed package path: '+relative.as_posix())
        if any(secret in p.read_bytes() for secret in secrets):raise RuntimeError('Credential scan failed; no ZIP written.')
    destination=ROOT/'submission';destination.mkdir(exist_ok=True)
    archive=destination/'VoiceOps_submission_FINAL.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for relative,p in sorted(entries.items()):z.write(p,relative.as_posix())
        z.writestr('PACKAGE_MANIFEST.json',json.dumps({r.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for r,p in sorted(entries.items())},indent=2))
    with zipfile.ZipFile(archive) as z:
        if z.testzip():raise RuntimeError('ZIP CRC failure')
    print(json.dumps({'archive':str(archive),'files':len(entries),'credential_scan':'PASS','frozen_integrity':'PASS',
        'demo':'included; partial content coverage documented','public_repo_url':'https://github.com/tusharop456/VoiceOps'}))

if __name__=='__main__':main()
