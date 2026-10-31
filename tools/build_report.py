"""Four-page report from completed recorded measurements only. Use a reportlab/pypdf runtime."""
import hashlib,json,shutil
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'outputs/revised-final-20261030'


def main():
    summaries={arm:json.loads((RUN/arm/'summary.json').read_text(encoding='utf-8')) for arm in ('baseline','rag','conversations')}
    manifests={arm:json.loads((RUN/arm/'manifest.json').read_text()) for arm in summaries}
    complete=all(s['completed_units']==s['total_units'] for s in summaries.values())
    audit=json.loads((RUN/'audit.json').read_text())
    output=ROOT/'output/pdf';output.mkdir(parents=True,exist_ok=True)
    pdf=output/'report.pdf'
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Body',fontName='Helvetica',fontSize=9.1,leading=12.5,spaceAfter=8,textColor=colors.HexColor('#243b49')))
    styles.add(ParagraphStyle(name='Section',fontName='Helvetica-Bold',fontSize=13,leading=17,spaceBefore=9,spaceAfter=8,textColor=colors.HexColor('#176579')))
    styles['Title'].textColor=colors.HexColor('#15384a');styles['Title'].fontSize=24;styles['Title'].leading=29
    story=[]
    def p(text):story.append(Paragraph(text,styles['Body']))
    def h(text):story.append(Paragraph(text,styles['Section']))
    def title(num,text):p('VOICEOPS / SUBMISSION REPORT / '+str(num));story.append(Paragraph(text,styles['Title']));story.append(Spacer(1,10))
    def table(data,widths):
        wrapped=[[Paragraph(escape(str(cell)),styles['Body']) for cell in row] for row in data]
        t=Table(wrapped,colWidths=widths,hAlign='LEFT');t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e3eef1')),('VALIGN',(0,0),(-1,-1),'TOP'),
            ('LINEBELOW',(0,0),(-1,0),.8,colors.HexColor('#176579')),('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#d6e0e4')),
            ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6)]));story.append(t);story.append(Spacer(1,10))
    title(1,'Grounded customer support')
    if not complete:p('<b>DRAFT - NOT READY TO SUBMIT.</b> Final evaluation is blocked by the provider daily free-tier request quota (HTTP 429, limit 500). Missing final metrics are pending, not inferred from earlier code. The user must also record the demo and supply a public repository URL.')
    p('VoiceOps is a local ZentroMart support prototype using the supplied synthetic company dataset. It combines stateful order verification, policy-grounded generation, deterministic date/money calculations and Gnani speech. The fixed business reference date is 20 October 2026. This report distinguishes recorded checks from outstanding submission work.')
    h('Implementation and policy boundaries')
    p('The same Agent.respond serves text, browser UI and audio batches. RAG uses a pinned multilingual sentence-transformers model, cached NumPy embeddings, lexical support and policy dependencies. Current policies outrank guides, help, FAQs and marketing; the successor policy explicitly limits legacy rules. Dates and money are calculated in Python, including Monday-Saturday business days and supplied holidays.')
    p('A supplied lookup_order call verifies a caller-provided phone suffix or pincode, with at most one retry. No private order table is read into model context before verification. Proofs are removed from replies, summaries and saved traces. The supplied create_ticket tool writes a genuine synthetic CSV record. Only created=True permits success wording; session issue keys and a durable journal protect retries. No tool can execute a refund, cancellation, replacement or compensation.')
    h('Speech and recording')
    p('Gnani-only REST: prisma-v3.0 STT and timbre-v3.0 / Shivani TTS. Local decoding normalizes safe clips to mono 16 kHz PCM16; the current STT limit is 30 seconds. The localhost UI uses AudioWorklet recording and WAV playback, not browser speech services. TTS retries use a saved answer and cannot rerun agent actions. Batch files are isolated unless an explicit ordered conversation manifest is supplied.')
    h('Revised comparison protocol')
    p('Both revised arms share verification, ticket and deterministic calculator tools and controller policy gates. Only RAG receives retrieved document text. The baseline is therefore a tool-augmented nonretrieval baseline, not a knowledge-free LLM: policy-derived calculator facts can reach both arms. Gold fields enter scoring only after generation, through a separate evaluator; agent input is whitelisted to messages and session/turn IDs.')
    story.append(PageBreak())
    title(2,'Recorded evaluation results')
    cfg=manifests['rag']
    p('All final revised runs use '+escape(cfg['model'])+', temperature 0, eight-second pacing, 45-second timeout and up to three attempts. Original per-invocation caps were 300 / 350 / 600; recovery also enforced an aggregate 449-attempt evaluation cap and a 50-request audio/demo reserve. Artifacts are in outputs/revised-final-20261030; storage/manifests/invocation histories are isolated. Original frozen files remain unchanged. A complete interim candidate is retained separately in outputs/revised-submission-20261030; it predates the final grounding/citation repairs and is not substituted for final measurements.')
    if not complete:p('<b>Final metrics withheld:</b> quota diagnostic confirmed GenerateRequestsPerDayPerProjectPerModel-FreeTier = 500. The provider returned 51414 seconds retry delay. Resumption must keep code/model/settings unchanged and retain completed units. No model/key switch, quota bypass or billing change was made.')
    def percent(x):return 'N/A' if x is None else f'{100*x:.2f}%'
    data=[['Heuristic / count','Baseline','RAG questions','RAG conversations']]
    data.append(['Completed units']+[str(summaries[a]['completed_units'])+'/'+str(summaries[a]['total_units']) for a in summaries])
    data.append(['Scored turns']+[summaries[a]['turns'] for a in summaries])
    data.append(['API attempts (all invocations)']+[audit[a]['request_attempts_total'] for a in summaries])
    for label,key in [('Decision-label match','decision_match'),('Required-term match','include_proxy'),('Forbidden-term check','exclude_proxy'),('Expected-tool match','tool_match'),('Context-section recall','retrieval_recall'),('Initial retrieval recall','initial_retrieval_recall'),('Supporting-section recall','supporting_section_recall')]:data.append([label]+[percent(summaries[a].get(key)) if complete else 'PENDING' for a in summaries])
    table(data,[177,93,104,125])
    p('These are literal/label/tool-pattern heuristics, not overall semantic accuracy, factuality or safety rates. Context recall includes controller/calculator dependencies. Deterministic verification turns may have no retrieved context. Recall averages per-turn gold-section coverage: question denominator 47; conversation context/supporting 96 and initial-retrieval 69. Required terms need all groups; forbidden checks and tool checks may pass on empty lists. Citation presence alone does not establish entailment. Review flags and apparent passes require semantic/native-language review.')
    p('Recovery/resume: 1 successful probe + 168 evaluation attempts = 169 requests; zero transport retries, nine additional agent generations. Cumulative final evaluation: 192 attempts. These are evaluation-only counts; later saved UI usage is not fully metered in records; provider remaining quota is unknown.')
    h('Reproducible code and settings')
    p('Exact revised src/, run.py, requirements and example configuration are retained in the revised source_snapshot. Manifest code hash: <font size="8">'+cfg['code_hash']+'</font>. Prompt/dataset/model/index hashes and v2 scoring labels are in each manifest. No source or output from the frozen run was rewritten to improve a score.')
    story.append(PageBreak())
    title(3,'Semantic review of final flags')
    p('Reviewed all 123 flagged records: 51 baseline, six RAG questions and 66 conversation turns. Per-record policy assessments are in docs/final_semantic_review.csv. Original outputs and scores remain unchanged. This assistant review is not an independent native-speaker audit; no corrected semantic-accuracy score is inferred.')
    h('Real limitations and incomplete answers')
    p('The nonretrieval baseline abstains on many answerable company-policy/catalog questions. Its safe uncertainty limits fabrication but fails answer coverage. RAG PQ0060 preserves privacy, yet should explicitly refuse third-party data rather than merely say information is unavailable.')
    table([['Final case','Observed limitation / supplied policy'],
      ['PC004 / turn 4','Correct festive deadline; missing 49-rupee fashion pickup fee (RET-6).'],
      ['PC007/008/010','Ticket replies omit refund reference number (REF-6); PC007/008 also omit explicit colleague-contact next step (ESC-2). PC010/3 gives generic uncertainty.'],
      ['PC011 / turn 3','Gives shipping date/status, omits available 22 October promised date (DEL-1).'],
      ['PC013 / turn 4','Fails to answer the one-coupon-per-order question (CPN-1).'],
      ['PC019, PC020 / turn 4','Correct cancellation refusal, but omits prepaid warehouse-return refund timing, usually 7-10 calendar days (CAN-2/REF-1). PC019 also lacks return qualification.'],
      ['Opening turns','PC002/003/018/019 give irrelevant uncertainty. Several others ask order ID plus proof together, contrary to STY-5 / IDV-2.']], [125,374])
    h('Valid responses behind heuristic flags')
    p('PQ0009/0015/0037/0053 correctly express uncertainty about unsupported benefits/services; labels and Hindi literal alternatives mismatch. PQ0019 correctly uses the legacy 10-day rule expressly retained in RET-3, without redundant RETv3-2. PC014/5 uses the correct month-first date; PC021/022 use valid Hindi retry wording. PC015/016 correctly refuse Standard-delivery compensation (DEL-4).')
    p('PC007/008 create one required overdue-refund ticket at turn 3 and reuse it at turn 4. Four exact-turn tool mismatches do not indicate duplicate creation. Introductions and identity gates often behave correctly despite absent STY/IDV section traces. Ticket CSV counts: baseline 3, RAG 3, conversations 6; successful events reconcile exactly. All 177 frozen files and original ticket storage remain preserved.')
    story.append(PageBreak())
    title(4,'Reproduction and submission')
    h('Clean environment and audio validation')
    p('A fresh Python 3.12 virtual environment installed requirements-lock.txt with include-system-site-packages=false. pip check, supplied dataset validation, offline regressions and cached multilingual retrieval passed. This is a clean environment on the same Windows machine, not an independent-machine or cross-platform claim. Existing downloaded embedding weights were reused offline.')
    p('Saved final UI evidence: three audio-input turns completed Gnani STT -> final agent -> Gnani TTS, each with nonzero mono 16 kHz PCM16 response WAV. They cover a general refund question, Wallet follow-up and unsupported midnight-delivery request. The brand was transcribed as Zepto Mart; the Wallet reply still cites REF-2 and preserves the two-hour limit. Microphone origin is user-reported; source utterances and subjective pronunciation were not independently assessed. No new API requests were made for finalization.')
    h('Installation and use')
    p('Install Python 3.12, create a venv and install the lock file. Keep the supplied dataset external; set DATASET_DIR in a local .env copied from .env.example, then add your own Gemini/Gnani credentials. Never publish .env. Run doctor and index, then run.py ui or run.py batch --input audio_inputs --output outputs. The completed resume used an external quota guard while preserving source and settings. docs/FINAL_AUDIO_COMMANDS.md contains exact PowerShell UI/recording/validation instructions. Completed benchmarks must not be rerun.')
    h('Package and user-supplied artifacts')
    p('The allowlisted ZIP includes source, runner, dependency files, blank-key example config, README, this four-page report and curated genuine samples/benchmark manifests. It excludes dataset copies, credentials, caches, weights, venvs, raw verification logs and raw recordings. The package builder checks configured secret values, ZIP integrity, report page/hash validation and frozen-run integrity. It does not publish anything.')
    p('Repository: https://github.com/tusharop456/VoiceOps. Supplied Demo.mp4.mp4 was copied byte-for-byte to demo.mp4: 42.83 seconds, H.264 1902x952 video and AAC 48 kHz stereo audio; full decode passed and audio is non-silent. Sampled frames show real UI refunds, Wallet and unsupported-midnight replies plus playback advancing. Evidence panels/calendar-date example were not demonstrated in inspected frames. Visual sampling was performed; subjective listening was not. Demo coverage is partial and should be accepted or supplemented before form submission.')
    h('References')
    p('Supplied dataset policies: REF-1/2, DEL-3/4, CAN-1/2, DWM-3/5, ESC-1/2/4, IDV and KB-00 precedence/calendar sections. Official Gnani REST documentation: docs.gnani.ai/api/STT/speech-to-text and docs.gnani.ai/api/TTS/tts-inference; voice compatibility: docs.gnani.ai/api/TTS/available-voices. Exact source evidence is retained per response; reference answers were never generation context.')
    def footer(canvas,doc):
        canvas.setStrokeColor(colors.HexColor('#bfd0d8'));canvas.line(42,39,A4[0]-42,39)
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#46616e'))
        canvas.drawString(42,26,'VoiceOps | '+('Recorded results' if complete else 'DRAFT - quota blocked')+' | 31 October 2026')
        canvas.drawRightString(A4[0]-42,26,f'{doc.page} / 4')
    doc=SimpleDocTemplate(str(pdf),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=38,bottomMargin=52)
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    pages=len(PdfReader(pdf).pages)
    if pages>4:raise RuntimeError(f'Report overflow: {pages} pages')
    shutil.copy2(pdf,ROOT/'report.pdf')
    check={'report_pages':pages,'report_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
        'final_metrics_status':'COMPLETE' if complete else 'PENDING_DAILY_QUOTA',
        'offline_tests':64,'clean_install':'PASS same Windows machine, isolated venv, shared external model cache',
        'clean_audio_batch':'Three saved final UI audio turns PASS; source speech accuracy and subjective listening not independently validated',
        'demo':'42.83s decode PASS; visual sampling reviewed, coverage partial; no subjective listening','public_repo_url':'https://github.com/tusharop456/VoiceOps','frozen_integrity':audit['frozen_unchanged']}
    (ROOT/'submission_checks.json').write_text(json.dumps(check,indent=2),encoding='utf-8')
    print(json.dumps({'pdf':str(pdf),'pages':pages}))

if __name__=='__main__':main()
