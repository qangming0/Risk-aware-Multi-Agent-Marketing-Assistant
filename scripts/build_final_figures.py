"""Offline publication figures from committed aggregates; no inference or benchmark."""
from pathlib import Path
import json,csv,collections,hashlib,argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/report/figures/final';OUT.mkdir(parents=True,exist_ok=True)
DATA=ROOT/'evaluation/task_c/supervisor-v2/results/comparison.csv';rows=list(csv.DictReader(DATA.open()));cfgs=['Single','Static','Agentic'];colors=['#176B70','#416AA3','#B66B39'];plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
PARSER=argparse.ArgumentParser();PARSER.add_argument('--only',action='append',default=[]);ONLY=set(PARSER.parse_args().only)
def save(fig,name):
 if ONLY and name not in ONLY:
  plt.close(fig);return
 fig.tight_layout();fig.savefig(OUT/(name+'.png'),dpi=220,bbox_inches='tight',facecolor='white');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight',facecolor='white');svg=OUT/(name+'.svg');svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n');plt.close(fig)
def diagram(name,title,labels,note):
 fig,ax=plt.subplots(figsize=(11,3.6));ax.set(xlim=(0,11),ylim=(0,3.6));ax.axis('off');ax.text(.15,3.3,title,weight='bold',fontsize=15,color='#173B50')
 n=len(labels);w=10.4/n-.18
 for i,label in enumerate(labels):
  x=.2+i*10.4/n;ax.add_patch(FancyBboxPatch((x,1.2),w,1.3,boxstyle='round,pad=0.04',facecolor='#EAF2F4',edgecolor='#176B70'));ax.text(x+w/2,1.85,label,ha='center',va='center',fontsize=10)
  if i<n-1:ax.annotate('',(x+w+.16,1.85),(x+w,1.85),arrowprops={'arrowstyle':'->','color':'#416AA3','lw':1.5})
 ax.text(.2,.5,note,fontsize=10,color='#475569');save(fig,name)
diagram('01-architecture','Supervisor architecture · approved runtime',['User / UI\nMock or authorized live','Coordinator V2\nsemantic selection','Python adapter\ncanonical plan','Scheduler / state\nrole policies','Selected specialists\nvalidated products'],'Five logical roles; sequential shared state; no general-purpose model-generated graph.')
diagram('02-role-boundaries','Role responsibilities · semantic work and independent review',['Coordinator\nselect intent/tasks','Research\nevidence/handoff','Strategy\nproposal/allocation','Risk & Cost\nindependent critique','Creative\ndraft/unknowns'],'Role inventory, not mandatory execution order. Python owns arithmetic, invariants and caps.')
diagram('03-coordinator-flow','Coordinator → scheduler · deterministic boundary',['Query/context\ncurrent facts/cap','Compact decision\nselected tasks only','Validate role input\nuser provenance','Compile Analysis\nrequired review','Schedule ready task\nrecord handoff'],'DIRECT/CLARIFY are not specialist tasks; finalization does not promote optional work.')
diagram('04-revision-sequence','Proposal review · at most one revision and re-review',['Strategy V1\nactual proposal','Risk & Cost V1\ncritique if needed','Strategy V2\nfeedback + V1','Risk & Cost V2\nmatching identity','Final outcome\nhonest PARTIAL'],'Conceptual bounded path, exercised by authored offline stubs; not a claim of live completion.')
diagram('05-configurations','Comparison configurations · matched historical C protocol',['Single\nSingleDecision\nno specialist routing','Static\nCoordinator V2 + roles\ndynamic support/revision off','Agentic\nsame roles/resources\nbounded support/revision'],'Same Gemini model/local evidence; fixed order and shared case ceilings remain confounds.')
diagram('11-budget-followup','Budget follow-up · corrected Mock browser',['Plan cap 5M\nStrategy allocation 4M','Independent review\nproposal identity A','Budget 2M\nStrategy 1.6M / review B','Budget 0 VND\nStrategy 0 / review C'],'After correction:5M→2M→0 verified in Mock browser; distinct proposal/review identities.')
for key,name,title,ylabel in [('execution','06-execution-completion','Execution-completed runs · Supervisor V2 historical live','Runs / 6 cases'),('tokens','08-token-consumption','Reported tokens · Supervisor V2 historical live','Reported total tokens'),('repairs','09-repair-count','Structured repairs · Supervisor V2 historical live','Repair requests')]:
 values=[sum((x['execution']=='completed') if key=='execution' else int(x[key]) for x in rows if x['configuration']==c.lower()) for c in cfgs]
 fig,ax=plt.subplots(figsize=(8,4.4));bars=ax.bar(cfgs,values,color=colors,width=.55);ax.bar_label(bars,padding=4);ax.set(title=title,ylabel=ylabel);ax.set_ylim(0,(6.8 if key=='execution' else max(values)*1.22));ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);fig.text(.13,-.03,'6 cases/configuration · runtime9061450 · one attempt/case · no significance claim',fontsize=11);save(fig,name)
fig,ax=plt.subplots(figsize=(8,4.4));base=[0]*3
for status,col in [('COMPLETE','#176B70'),('PARTIAL','#416AA3'),('WAITING','#B66B39')]:
 values=[sum(x['outcome']==status for x in rows if x['configuration']==c.lower()) for c in cfgs];bars=ax.bar(cfgs,values,bottom=base,label=status,color=col,width=.55)
 ax.bar_label(bars,labels=[str(v) if v else '' for v in values],label_type='center',color='white');base=[a+b for a,b in zip(base,values)]
ax.set(title='Answer outcomes · Supervisor V2 historical live',ylabel='Runs / 6 cases',ylim=(0,7.2));ax.legend(ncol=3,loc='upper center',frameon=False);fig.text(.13,-.03,'Answer COMPLETE differs from execution-completed; local evidence,not fresh web search.',fontsize=11);save(fig,'07-answer-outcomes')
m=json.loads((DATA.parent/'metrics.json').read_text());counts=collections.Counter(q['category'] for v in m.values() for a in v['attempts'] for q in a['requests'] if q['status']!='valid');fig,ax=plt.subplots(figsize=(8,4.4));labels=['Semantic','Contextual','Schema','Adapter'];values=[counts[x] for x in ['semantic_validation','contextual_validation','schema_validation','adapter_validation']];bars=ax.barh(labels[::-1],values[::-1],color='#416AA3');ax.bar_label(bars,padding=5);ax.set(title='Invalid response labels · 23 responses',xlabel='Observed validation rejections',xlim=(0,19));fig.text(.13,.015,'Labels are observed; exact underlying raw causes NOT_AVAILABLE locally.',fontsize=9);save(fig,'10-failure-categories')
(OUT/'figure-manifest.json').write_text(json.dumps({'source':'committed C aggregate,runtime9061450;conceptual source diagrams;b0c7ddb browserMockfollowup','csv_sha256':hashlib.sha256(DATA.read_bytes()).hexdigest(),'figures':[p.name for p in sorted(OUT.glob('*.png'))],'warnings':['Descriptive only;no inference of significance or superiority','Schema bytes do not measure tokenizer savings']},indent=2))
print('Updated figures:', ', '.join(sorted(ONLY)) if ONLY else 'all 11', 'in', OUT)
