"""Rebuild editable Mermaid and standalone SVG figures using only Python stdlib.

SVG layout is explicitly authored for print. Mermaid preserves the same nodes/edges;
its renderer may choose a different layout. No application code is imported.
"""
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parent


def node(key, x, y, w, h, label, kind='control'):
    return (key, x, y, w, h, label.split('|'), kind)


FIGURES = [
('figure-3-1-system-architecture', 'Figure 3.1 · Overall system architecture', 1400, 1110,
 [node('user',40,65,240,80,'User request'),node('ui',370,65,300,80,'Interface layer|CLI / Streamlit'),
  node('co',40,240,290,90,'Coordinator Agent|Analysis / optional synthesis','semantic'),
  node('dm',450,240,360,90,'Decision Model / Engine|Deterministic orchestration'),
  node('state',1010,240,340,110,'Shared State|Results / evidence / feedback','data'),
  node('research',40,485,290,90,'Research Agent','semantic'),node('strategy',380,485,290,90,'Strategy Agent','semantic'),
  node('risk',720,485,290,90,'Risk & Cost Agent','semantic'),node('creative',1060,485,290,90,'Creative Agent','semantic'),
  node('provider',40,755,470,100,'Provider layer|Mock / OpenAI / Groq'),
  node('tools',680,755,670,100,'External tools via authorized adapters|Public search / optional image generation'),
  node('output',40,965,470,85,'Final outputs|Advice / draft / status / execution trace','data'),
  node('eval',680,965,670,85,'Evaluation and trace infrastructure|Offline fixtures / gated live runner / quota ledger','data')],
 [('user','ui','query',None),('ui','co','input',[(520,145),(520,190),(185,190),(185,240)]),
  ('co','dm','Analysis',None),('dm','state','read / write',None),
  ('dm','research','schedule',[(630,330),(630,410),(185,410),(185,485)]),
  ('dm','strategy','schedule',[(630,330),(630,410),(525,410),(525,485)]),
  ('dm','risk','schedule',[(630,330),(630,410),(865,410),(865,485)]),
  ('dm','creative','schedule',[(630,330),(630,410),(1205,410),(1205,485)]),
  ('research','provider','structured / tool calls',[(185,575),(185,755)]),
  ('strategy','provider','structured',[(525,575),(525,650),(400,650),(400,755)]),
  ('risk','provider','structured',[(865,575),(865,695),(470,695),(470,755)]),
  ('creative','provider','structured',[(1205,575),(1205,725),(510,725),(510,790)]),
  ('provider','tools','allowlist + budgets',None),
  ('co','output','finalize via Engine',[(40,285),(15,285),(15,1005),(40,1005)]),
  ('state','eval','trace export',[(1350,295),(1380,295),(1380,1005),(1350,1005)])],
 'Engine supplies validated results and evidence from Shared State to each selected task. Agents are in one Python process.'),
('figure-3-2-execution-flow', 'Figure 3.2 · System execution flow', 1400, 1390,
 [node('input',480,65,430,80,'User input + prior session context','data'),
  node('policy',480,205,430,90,'Redact / scope and policy checks'),
  node('analysis',480,355,430,90,'Coordinator analysis|Eight requirement boxes','semantic'),
  node('clarify',480,505,430,90,'Blocking information?'),
  node('wait',40,505,320,90,'Clarification → WAITING','data'),
  node('graph',480,655,430,90,'Normalize / validate dependencies'),
  node('task',480,805,430,90,'Schedule ready task / run specialist','semantic'),
  node('feedback',480,955,430,90,'Validate / update Shared State|Handle support or revision'),
  node('review',480,1105,430,90,'Review gate when required|Risk & Cost + financial guards'),
  node('final',480,1255,430,90,'Finalize + honest outcome|COMPLETE / PARTIAL / WAITING / BLOCKED','data'),
  node('block',1040,205,320,90,'Out of scope → BLOCKED','data'),
  node('failure',1040,355,320,90,'Invalid analysis → PARTIAL','data')],
 [('input','policy','',None),('policy','analysis','permitted',None),('policy','block','blocked',None),
  ('analysis','clarify','valid',None),('analysis','failure','validation failed',None),('clarify','wait','yes',None),
  ('clarify','graph','no / conditional',None),('graph','task','dependencies ready',None),
  ('task','feedback','typed result',None),('feedback','graph','accepted support / revision',[(480,1000),(400,1000),(400,700),(480,700)]),
  ('feedback','review','review / completion checks',None),('review','graph','new review work / correction',[(910,1150),(980,1150),(980,700),(910,700)]),
  ('review','final','no pending work / bounded stop',None),('graph','final','direct path / no ready work',[(480,700),(385,700),(385,1300),(480,1300)])],
 'Counters and cooperative deadline bound every loop. Specialist failures remain visible as incomplete outcomes.'),
('figure-3-3-shared-state', 'Figure 3.3 · Agent data flow and Shared State', 1400, 1190,
 [node('input',40,65,570,90,'Query / facts / constraints / budget|Prior Analysis + bounded history','data'),
  node('analysis',790,65,570,90,'Coordinator → typed Analysis|Tasks / necessity / dependencies','semantic'),
  node('state',40,300,1320,130,'Shared State|Analysis · statuses · typed results · evidence · feedback contexts · counters · events','data'),
  node('context',40,570,570,110,'Engine constructs task-specific context|Relevant prior results + evidence + identities'),
  node('agent',790,570,570,110,'Selected specialist|Research / Strategy / Risk & Cost / Creative','semantic'),
  node('validation',40,830,570,110,'Python validation before state update|Schemas / references / context / financial guards'),
  node('result',790,830,570,110,'Structured output|AgentResult + role report + evidence refs','data'),
  node('feedback',40,1030,570,100,'Support / revision contexts|Prior proposal + critique → later invocation','data'),
  node('downstream',790,1030,570,100,'Downstream handoff|Research → Strategy → Review → Creative*','data')],
 [('input','analysis','input context',None),('analysis','state','validated Analysis',[(1075,155),(1075,300)]),
  ('state','context','select relevant data',[(325,430),(325,570)]),('context','agent','bounded payload',None),
  ('agent','result','structured generation',None),('result','validation','typed handoff',None),
  ('validation','state','validated write',[(40,885),(15,885),(15,365),(40,365)]),
  ('validation','feedback','feedback records',None),('result','downstream','dependency outputs',None),
  ('feedback','context','next invocation',[(610,1080),(700,1080),(700,700),(570,700),(570,680)])],
 '* Dependencies are conditional; a caption may bypass Research, Strategy and Review. Evidence IDs do not prove entailment.'),
('figure-3-4-control-boundary', 'Figure 3.4 · Semantic decisions and deterministic control', 1400, 1100,
 [node('context',40,65,1320,90,'Validated runtime context|Goal / tasks / facts / evidence / constraints / remaining bounds','data'),
  node('llm',40,285,560,220,'LLM semantic proposals|Intent / necessity / research queries|Options / selection / risks / creative draft|Support / revision / self-assessment','semantic'),
  node('python',800,285,560,220,'Python validation boundary|Schema / IDs / references / ownership|Budget arithmetic / policy guards|Reject or bounded output repair'),
  node('repair',800,635,560,100,'Repair only when permitted|At most one per structured invocation'),
  node('execution',40,635,560,100,'Authorized execution|Scheduling / state transitions / tool calls'),
  node('tools',40,865,560,100,'Tool observations / current State|Data for the next bounded invocation','data'),
  node('policy',800,865,560,130,'Policy and resource management|Allowlists / request-context caps / counters|Retry and revision limits / cooperative stop')],
 [('context','llm','bounded input',[(320,155),(320,285)]),('llm','python','structured decision',None),
  ('python','execution','valid',[(800,455),(700,455),(700,600),(320,600),(320,635)]),
  ('python','repair','invalid + budget remains',None),('repair','llm','repair feedback',[(800,685),(680,685),(680,540),(570,540),(570,505)]),
  ('execution','tools','allowed call / state update',None),('tools','llm','observations',[(40,915),(15,915),(15,395),(40,395)]),
  ('policy','execution','enforce limits',[(800,930),(710,930),(710,785),(320,785),(320,735)]),
  ('policy','python','enforce caps',[(1360,930),(1380,930),(1380,395),(1360,395)])],
 'Mock uses authored rules/fixtures. Validation success is software consistency, not proof of semantic correctness.'),
('figure-4-1-collaboration-feedback', 'Figure 4.1 · Bounded support, review and revision', 1500, 1310,
 [node('agent',40,120,280,100,'Strategy / Creative|task needs support','semantic'),
  node('request',390,120,300,100,'NEED_SUPPORT|target / objective / reason'),
  node('support_gate',760,120,300,100,'Engine validates|scope / DAG / caps'),
  node('research',1130,120,320,100,'Research|evidence + limitations','semantic'),
  node('resume',760,340,300,100,'Resume dependent task|bounded support context','data'),
  node('proposal',40,740,300,100,'Strategy proposal|identity + costs','semantic'),
  node('review',420,740,330,100,'Risk & Cost review|current proposal identity','semantic'),
  node('accepted',840,650,300,100,'Accept current proposal|or continue workflow','data'),
  node('revision',840,900,300,100,'NEED_REVISION|target + issues'),
  node('revision_gate',1190,900,260,100,'Engine validates target / quota|invalidates dependents'),
  node('revised',420,1090,330,100,'Strategy revises proposal|retains review context','semantic'),
  node('partial',1190,1090,260,100,'PARTIAL / stop|invalid request or limit','data')],
 [('agent','request','support request',None),('request','support_gate','',None),
  ('support_gate','research','valid',None),
  ('research','resume','evidence / limitations',[(1290,220),(1290,390),(1060,390)]),
  ('proposal','review','proposal handoff',None),('review','accepted','ACCEPT',[(750,790),(800,790),(800,700),(840,700)]),
  ('review','revision','NEED_REVISION',[(585,840),(585,950),(840,950)]),
  ('revision','revision_gate','',None),('revision_gate','revised','valid + within limits',[(1190,950),(1050,950),(1050,1140),(750,1140)]),
  ('revision_gate','partial','invalid / exhausted',None),
  ('revised','review','re-review current identity',[(420,1140),(380,1140),(380,790),(420,790)])],
 'Support, review and revision are conditional; invalid requests and exhausted limits remain incomplete.')
]

PALETTE = {'control':('#ffffff','#334155'), 'semantic':('#eaf1f9','#284a70'), 'data':('#f3f4f6','#52525b')}


def anchor(a,b):
    _,x,y,w,h,_,_=a;_,xx,yy,ww,hh,_,_=b
    dx=(xx+ww/2)-(x+w/2);dy=(yy+hh/2)-(y+h/2)
    if abs(dx)>abs(dy):return ((x+w if dx>0 else x),y+h/2)
    return (x+w/2,(y+h if dy>0 else y))


def render(stem,title,width,height,nodes,edges,note):
    by={n[0]:n for n in nodes}
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
         f'<title id="title">{escape(title)}</title><desc id="desc">{escape(note)}</desc>',
         '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#475569"/></marker></defs>',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<text x="40" y="35" font-family="DejaVu Sans,Arial,sans-serif" font-size="26" font-weight="bold" fill="#17212f">{escape(title)}</text>']
    labels=[]
    for a,b,label,points in edges:
        if points is None:points=[anchor(by[a],by[b]),anchor(by[b],by[a])]
        svg.append('<polyline '+('marker-start="url(#arrow)" ' if label=='read / write' else '')+'points="'+' '.join(f'{x},{y}' for x,y in points)+'" fill="none" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>')
        if label:
            # Long reroute labels go beside the vertical segment; others above segment.
            longest=max(zip(points,points[1:]),key=lambda seg:abs(seg[1][0]-seg[0][0])+abs(seg[1][1]-seg[0][1]))
            (x,y),(xx,yy)=longest
            tx=(x+xx)/2;ty=(y+yy)/2-9
            labels.append((tx,ty,label,abs(xx-x)<abs(yy-y) and abs(yy-y)>max(220,len(label)*9+30)))
    for _,x,y,w,h,lines,kind in nodes:
        fill,stroke=PALETTE[kind]
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        for i,line in enumerate(lines):
            size=min(22, (w-24)/max(1,len(line)*0.59))
            texty=y+h/2-(len(lines)-1)*15+i*30+7
            svg.append(f'<text x="{x+w/2}" y="{texty}" text-anchor="middle" font-family="DejaVu Sans,Arial,sans-serif" font-size="{size}" font-weight="{"bold" if i==0 else "normal"}" fill="#17212f">{escape(line)}</text>')
    for x,y,label,vertical in labels:
        transform=f' transform="rotate(-90 {x+12} {y})"' if vertical else ''
        x=x+12 if vertical else min(width-len(label)*4.6-8,max(len(label)*4.6+8,x))
        svg.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-family="DejaVu Sans,Arial,sans-serif" font-size="16"{transform} fill="#334155" stroke="white" stroke-width="6" paint-order="stroke">{escape(label)}</text>')
    svg.append(f'<text x="40" y="{height-18}" font-family="DejaVu Sans,Arial,sans-serif" font-size="18" fill="#334155">{escape(note)}</text></svg>')
    (ROOT/(stem+'.svg')).write_text('\n'.join(svg)+'\n', encoding='utf-8')
    mmd=['flowchart TB']
    for key,_,_,_,_,lines,kind in nodes:
        mmd.append(f'    {key}["'+ '<br/>'.join(lines).replace('"','&quot;')+f'"]:::{kind}')
    for a,b,label,_ in edges:mmd.append(f'    {a} '+('<-->' if label=='read / write' else '-->')+(f'|"{label}"|' if label else '')+f' {b}')
    for kind,(fill,stroke) in PALETTE.items():mmd.append(f'    classDef {kind} fill:{fill},stroke:{stroke},color:#17212f;')
    (ROOT/(stem+'.mmd')).write_text('\n'.join(mmd)+'\n', encoding='utf-8')


if __name__=='__main__':
    for args in FIGURES:render(*args)
