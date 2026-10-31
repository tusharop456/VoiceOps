"""One real Gnani synthesis of saved, corrected Gemini Hindi refund text."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from src.config import ROOT
from src.speech import Gnani, wav_info


def main():
    folder=ROOT/'outputs/submission-20261030/speech'
    folder.mkdir(parents=True,exist_ok=True)
    source=ROOT/'outputs/refund-language-8c90b4b0-25ab-49b8-a50d-d7d1dedbd380.json'
    original=json.loads(source.read_text(encoding='utf-8'))['cases'][0]['result']
    # Exact first two sentences from the genuine corrected model result; no new answer.
    text='।'.join(original['reply'].split('।')[:2])+'।'
    record={'source':str(source),'text':text,'language':'hi-IN','kind':'real Gnani TTS only',
            'supporting_evidence':original['supporting_evidence']}
    wav=folder/'refund-hi.wav'
    client=Gnani(max_requests=1)
    try:
        if not wav.exists():wav.write_bytes(client.synthesize(text,'hi-IN'))
        record['audio']=wav_info(wav.read_bytes())
        samples,rate=sf.read(wav)
        record['rms']=float(np.sqrt(np.mean(samples*samples)))
        assert record['rms']>0
        record['status']='PASS'
    except Exception as error:
        record.update(status='FAILED',error=str(error) if isinstance(error,RuntimeError) else type(error).__name__)
    finally:
        record['requests']=client.requests;client.close()
        (folder/'check.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({k:v for k,v in record.items() if k not in ('text','supporting_evidence')},ensure_ascii=False))


if __name__=='__main__':main()
