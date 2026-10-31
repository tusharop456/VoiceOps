"""Manual real Gemini check; no speech synthesis or evaluation batch."""
import json
import os
import uuid
from src.config import Config, ROOT
from src.llm import Gemini
from src.retrieval import Index
from src.agent import Agent
from src.evaluation import clean_result
from src.response_validation import refund_errors
from src.speech import speech_text


def main():
    os.environ['HF_HUB_OFFLINE']='1'
    config=Config.load()
    client=Gemini(config,max_requests=8)
    index=Index(config);index.build()
    agent=Agent(config,client,'rag',index)
    report={'model':config.model,'kind':'real Gemini targeted refund regression','cases':[]}
    path=ROOT/'outputs'/('refund-language-'+str(uuid.uuid4())+'.json')
    try:
        for question in ('रिफंड आने में कितना समय लगता है? UPI और कार्ड का समय बताइए।',
                         'How long do refunds take for UPI and cards?',
                         'Refund kab aayega? UPI aur card ka time batao.'):
            result=agent.respond(question,'refund-live-'+str(uuid.uuid4()))
            errors=refund_errors({'reply':result['reply']},result['sources'],question)
            assert not errors, errors
            assert 'REF-2' in {s['section_id'] for s in result['supporting_evidence']}
            assert all(s in result['sources'] for s in result['supporting_evidence'])
            assert not result['tool_events'], 'Unexpected tool action'
            assert speech_text(result['reply']) == result['reply']
            report['cases'].append({'question':question,'result':clean_result(result),'spoken_text':speech_text(result['reply']),'checks':'PASS'})
        report['status']='PASS'
    finally:
        report['requests']=client.requests;client.close()
        path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'status':report.get('status','FAILED'),'requests':report['requests'],'path':str(path)}))

if __name__=='__main__':main()
