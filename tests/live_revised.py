"""Targeted genuine cases. Only whitelisted messages enter agent context; no scoring/gold."""
import json,os,uuid
from src.config import Config,ROOT
from src.dataset import rows
from src.agent import Agent
from src.llm import Gemini
from src.retrieval import Index
from src.tool_adapter import ToolAdapter
from src.evaluation import clean_result


def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--ids',nargs='+');args=parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE='1',GEMINI_MODEL='gemini-3.5-flash-lite',REQUEST_INTERVAL_SECONDS='8')
    cfg=Config.load();out=ROOT/'outputs'/('revised-targeted-'+str(uuid.uuid4()));out.mkdir(parents=True)
    llm=Gemini(cfg,max_requests=100);index=Index(cfg);index.build()
    tools=ToolAdapter(cfg.dataset,out/'tools/journal.json',out/'tools/tickets.csv')
    agent=Agent(cfg,llm,'rag',index,tools);report={'model':cfg.model,'records':[],'errors':[]}
    selected=args.ids or ('PQ0008','PQ0010','PQ0027','PQ0037','PQ0052','PC009','PC012','PC015','PC016')
    questions=[r for r in rows(cfg.dataset,'practice/questions.csv') if r['id'] in selected]
    conversations=[r for r in rows(cfg.dataset,'practice/conversations.csv') if r['conversation_id'] in selected]
    try:
        for row in questions+conversations:
            identity=row.get('id') or row['conversation_id'];turn=row.get('turn','1')
            try:
                result=agent.respond(row.get('question') or row['customer_message'],identity,turn)
                report['records'].append({'id':identity,'turn':turn,'result':clean_result(result)})
            except (RuntimeError,ValueError) as e:report['errors'].append({'id':identity,'turn':turn,'error':str(e)})
            (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    finally:
        report['requests']=llm.requests;llm.close()
        (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'output':str(out),'requests':report['requests'],'errors':report['errors']}))

if __name__=='__main__':main()
