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
('figure-3-1-system-architecture', 'Kiến trúc tổng thể', 1400, 1010,
 [node('user',40,75,280,80,'Người dùng'),node('ui',500,75,400,80,'Giao diện|Web Streamlit / dòng lệnh'),
  node('output',1080,75,280,80,'Kết quả|Trả lời, trạng thái, nhật ký','data'),
  node('co',40,280,320,95,'Coordinator|Chọn việc, hỏi lại','semantic'),
  node('dm',500,280,400,95,'Engine (Python)|Sắp thứ tự, kiểm tra, dừng'),
  node('state',1040,280,320,95,'Dữ liệu chung|Kết quả, nguồn, góp ý','data'),
  node('research',40,530,290,95,'Research|Tìm thông tin','semantic'),node('strategy',385,530,290,95,'Strategy|Lập kế hoạch','semantic'),
  node('risk',725,530,290,95,'Risk & Cost|Kiểm tra rủi ro, chi phí','semantic'),node('creative',1070,530,290,95,'Creative|Viết nội dung','semantic'),
  node('provider',40,800,635,100,'Dịch vụ mô hình|Groq / Gemini / OpenAI / Mock'),
  node('tools',725,800,635,100,'Công cụ (khi được phép)|Tìm kiếm web, tạo ảnh')],
 [('user','ui','yêu cầu',None),('ui','dm','',None),('dm','output','tổng hợp',[(800,280),(800,215),(1220,215),(1220,155)]),
  ('dm','co','phân tích',[(500,310),(360,310)]),('co','dm','',[(360,350),(500,350)]),('dm','state','read / write',None),
  ('dm','research','',[(700,375),(700,450),(185,450),(185,530)]),
  ('dm','strategy','',[(700,375),(700,450),(530,450),(530,530)]),
  ('dm','risk','',[(700,375),(700,450),(870,450),(870,530)]),
  ('dm','creative','gọi khi cần',[(700,375),(700,450),(1215,450),(1215,530)]),
  ('research','provider','',[(185,625),(185,800)]),('strategy','provider','',[(530,625),(530,800)]),
  ('risk','provider','',[(870,625),(870,690),(600,690),(600,800)]),
  ('creative','provider','',[(1215,625),(1215,730),(645,730),(645,800)]),
  ('dm','tools','',[(900,350),(1027,350),(1027,800)])],
 'Coordinator và bốn agent chuyên môn đều gọi mô hình qua lớp dịch vụ chung.'),
('figure-3-2-execution-flow', 'Các bước của một lượt xử lý', 1400, 1130,
 [node('input',480,75,440,80,'Yêu cầu của người dùng','data'),
  node('policy',480,215,440,90,'Kiểm tra phạm vi|Che thông tin nhạy cảm'),
  node('analysis',480,365,440,90,'Coordinator phân tích|Chọn việc cần làm','semantic'),
  node('clarify',480,515,440,90,'Có đủ thông tin không?'),
  node('wait',40,515,320,90,'WAITING|Hỏi lại người dùng','data'),
  node('task',480,665,440,90,'Gọi agent tiếp theo','semantic'),
  node('feedback',480,815,440,90,'Python kiểm tra kết quả|Ghi vào dữ liệu chung'),
  node('final',480,965,440,90,'Tổng hợp câu trả lời|COMPLETE hoặc PARTIAL','data'),
  node('block',1040,215,320,90,'BLOCKED|Ngoài phạm vi','data'),
  node('failure',1040,365,320,90,'PARTIAL|Không phân tích được','data')],
 [('input','policy','',None),('policy','analysis','',None),('policy','block','bị chặn',None),
  ('analysis','clarify','',None),('analysis','failure','lỗi',None),('clarify','wait','thiếu',None),
  ('clarify','task','đủ',None),('task','feedback','',None),
  ('feedback','task','còn việc hoặc cần sửa',[(920,860),(1000,860),(1000,710),(920,710)]),
  ('feedback','final','hết việc hoặc hết giới hạn',None)],
 'Số lần lặp có giới hạn, nên một lượt luôn dừng.'),
('figure-3-3-shared-state', 'Dữ liệu đi qua vùng dùng chung', 1400, 800,
 [node('input',40,75,570,90,'Yêu cầu và thông tin quán|Kèm lịch sử ngắn','data'),
  node('analysis',790,75,570,90,'Coordinator|Danh sách việc cần làm','semantic'),
  node('state',40,280,1320,100,'Dữ liệu chung (Shared State)|Việc cần làm, kết quả, nguồn, góp ý, nhật ký','data'),
  node('context',40,500,400,110,'Engine chọn dữ liệu|Chỉ phần agent cần'),
  node('agent',500,500,400,110,'Agent chuyên môn|Làm việc được giao','semantic'),
  node('validation',960,500,400,110,'Python kiểm tra|Mẫu, nguồn, số tiền')],
 [('input','analysis','',None),('analysis','state','',[(1075,165),(1075,280)]),
  ('state','context','đọc',[(240,380),(240,500)]),('context','agent','',None),
  ('agent','validation','kết quả',None),('validation','state','ghi khi hợp lệ',[(1160,500),(1160,380)])],
 'Các agent không nhắn tin trực tiếp cho nhau.'),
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
('figure-4-1-collaboration-feedback', 'Vòng xin hỗ trợ và vòng sửa kế hoạch', 1400, 900,
 [node('agent',40,90,360,100,'Agent thiếu thông tin|Strategy, Risk & Cost, Creative','semantic'),
  node('gate',520,90,360,100,'Engine kiểm tra yêu cầu|Tối đa 1 lần'),
  node('research',1000,90,360,100,'Research|Tìm thêm thông tin','semantic'),
  node('proposal',40,430,360,100,'Strategy|Lập hoặc sửa kế hoạch','semantic'),
  node('review',520,430,360,100,'Risk & Cost|Kiểm tra kế hoạch','semantic'),
  node('accepted',1000,430,360,100,'Đạt|Chuyển sang bước tiếp theo','data'),
  node('revision',520,680,360,100,'Cần sửa|Engine cho sửa tối đa 1 lần'),
  node('partial',1000,680,360,100,'PARTIAL|Hết lượt sửa mà chưa đạt','data')],
 [('agent','gate','xin hỗ trợ',None),('gate','research','hợp lệ',None),
  ('research','agent','kết quả tìm được',[(1180,190),(1180,275),(220,275),(220,190)]),
  ('proposal','review','kế hoạch',None),('review','accepted','đạt',None),('review','revision','chưa đạt',None),
  ('revision','proposal','góp ý',[(520,730),(220,730),(220,530)]),('revision','partial','hết lượt',None)],
 'Mỗi lần sửa tạo ra một kế hoạch mới và phải được kiểm tra lại.')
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
        label='đọc / ghi' if label=='read / write' else label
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
