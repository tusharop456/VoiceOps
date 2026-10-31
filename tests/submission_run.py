"""Explicit full real-provider submission measurements. Resume by rerunning unchanged."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime
from src.config import ROOT


def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',default='outputs/revised-final-20261030')
    args=parser.parse_args()
    root=(ROOT/args.output).resolve()
    if root == (ROOT/'outputs/submission-20261030').resolve():
        raise ValueError('Frozen submission outputs are read-only; choose a new directory.')
    root.mkdir(parents=True,exist_ok=True)
    snapshot=root/'source_snapshot'
    if not snapshot.exists():
        snapshot.mkdir()
        shutil.copytree(ROOT/'src',snapshot/'src',ignore=shutil.ignore_patterns('__pycache__'))
        for name in ('run.py','requirements.txt','requirements-lock.txt','.env.example'):
            shutil.copy2(ROOT/name,snapshot/name)
    env={**os.environ,'HF_HUB_OFFLINE':'1','GEMINI_MODEL':'gemini-3.5-flash-lite',
         'REQUEST_INTERVAL_SECONDS':'8','REQUEST_TIMEOUT_SECONDS':'45','MAX_API_ATTEMPTS':'3','PYTHONIOENCODING':'utf-8'}
    cases=[('baseline',False,300),('rag',False,350),('conversations',True,600)]
    for name,conversation,budget in cases:
        summary_path=root/name/'summary.json'
        if summary_path.exists():
            summary=json.loads(summary_path.read_text())
            if summary['completed_units']==summary['total_units'] and not summary['failures_this_invocation']:
                print('Retaining completed '+name+' without rewriting outputs',flush=True)
                continue
        args=[sys.executable,'-u','run.py','evaluate','--mode','rag' if conversation else name,
              '--max-requests',str(budget),'--output',str(root/name),'--resume']
        if conversation:args.append('--conversations')
        print('Starting/resuming '+name,flush=True)
        with (root/(name+'-startup.log')).open('a',encoding='utf-8') as log:
            code=subprocess.call(args,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        print(name+' exit '+str(code),flush=True)
    comparison=subprocess.run([sys.executable,'run.py','compare',str(root/'baseline'),str(root/'rag')],
        cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8')
    (root/'comparison.txt').write_text(comparison.stdout+comparison.stderr,encoding='utf-8')
    print('Comparison exit '+str(comparison.returncode),flush=True)


if __name__=='__main__':main()
