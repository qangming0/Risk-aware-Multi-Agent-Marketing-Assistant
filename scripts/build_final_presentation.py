"""Offline editable PPTX using standard OOXML; images come from verified local figures."""
from pathlib import Path
from xml.sax.saxutils import escape
import json,zipfile,hashlib
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'output/presentation';OUT.mkdir(parents=True,exist_ok=True);FIG=ROOT/'docs/report/figures/final'
S=[
('Risk-aware Multi-Agent\nMarketing Assistant',['CS311.R11 · Nhóm 8 · UIT','Nguyễn Hoàng Minh · 24521065','Nguyễn Quang Minh · 24521072','Huỳnh Nguyễn Duy Linh · 24520955','GVHD: Đặng Văn Thìn'],[], 'Đề tài nghiên cứu điều phối AI Agent, không đo hiệu quả kinh doanh.'),
('Vì sao nghiên cứu nhiều Agent?',['Một yêu cầu có thể cần evidence, phương án, review và nội dung.','Tách vai trò để quan sát quyết định và feedback.','Câu hỏi: lợi ích có bù chi phí và lỗi ở nhiều bước?'],[], 'Không mặc định Multi-Agent tốt hơn Single-Agent.'),
('Mục tiêu và câu hỏi nghiên cứu',['RQ1 · Chất lượng quyết định, grounding, ràng buộc.','RQ2 · Vai trò của support và revision có giới hạn.','RQ3 · Trade-off giữa quality, tokens và failures.'],[], 'Fixtures kiểm cơ chế; semantic quality cần output live và đánh giá đáng tin.'),
('MVP quán cà phê / F&B',['Tư vấn và bản nháp: caption, kế hoạch, review.','Không tự đăng bài, chạy quảng cáo hoặc thanh toán.','Giữ unknowns; COMPLETE khác phê duyệt triển khai.'],[], 'Mock demo là minh họa scripted; không phải live inference.'),
('Kiến trúc Supervisor có giới hạn',[],['01-architecture.png'],'5 vai trò logic · shared state · execution tuần tự trong Python.'),
('Năm vai trò và ranh giới',[],['02-role-boundaries.png'],'Risk & Cost review độc lập với Strategy; không tạo Agent thứ sáu.'),
('Coordinator V2 → scheduler',[],['03-coordinator-flow.png'],'Compact contract không có dependencies hay tám inactive boxes.'),
('Cộng tác: handoff và revision',[],['04-revision-sequence.png'],'Tối đa 1 Research support round + 1 revision/re-review; đây là sequence đã kiểm bằng stub.'),
('Financial review và đổi ngân sách',[],['11-budget-followup.png'],'Unknown không là zero; review phải khớp proposal hiện tại. Zero-budget Mock đã sửa và browser xác minh; historical failure được giữ.'),
('Demo thật qua browser, chế độ Mock',['Caption → Creative; plan 5M → Strategy + Risk & Cost.','5M → 2M → 0: budget và review identity mới được giữ.','Trace JSON và PNG tải qua browser, mở đọc được.','Trước sửa: 0 đồng → 5M sai; sau sửa: 0 đồng → 0 đúng.'],[], 'Chrome headless real round-trip; chưa có human acceptance; bugfix hẹp, không đổi kiến trúc.'),
('Thiết kế so sánh lịch sử',[],['05-configurations.png'],'6 scenarios ×3 configurations · Gemini3.1Flash-Lite · local evidence · runtime 9061450.'),
('Offline verification: đúng phạm vi',['1014 tests + 4 subtests; 22/22 jobs; zero network (4e9be3b).','Lỗi Coordinator báo đúng loại; SYS09 live chưa chạy lại.','Browser Mock: 5M → 2M → 0 → giảm còn 3M; reset sạch.','Test PASS không chứng minh semantic intelligence.'],[], 'Python 3.14.7 · Mock · 0 live API call. Lượt 2M vẫn sinh ảnh do Mock router (known issue).'),
('Live: outcomes và token cost',[],['07-answer-outcomes.png','08-token-consumption.png'],'18 runs; 11 execution-completed; 2 COMPLETE / 13 PARTIAL / 3 WAITING; 60 requests; 143.164 tokens.'),
('Failure analysis và giới hạn',[],['10-failure-categories.png'],'23 invalid responses; 16 repairs. Nhãn validation không tự xác định root cause; raw archive thiếu.'),
('Kết luận bảo thủ và việc còn mở',['Đóng góp: compact supervisor, bounded collaboration, traceable guards.','Chưa chứng minh Agentic hoặc human preference superiority.','391/393 scores tối đa: cần calibrated human re-evaluation.','Raw archive và final human acceptance còn mở.','Deck đã render bằng LibreOffice Impress 24.2.7; PowerPoint chưa kiểm.'],[], 'Tài liệu nghiên cứu có thể trình bày trung thực; chưa đủ điều kiện merge main vô điều kiện.'),
('Trao đổi và bảo vệ',['Vì sao deterministic scheduler vẫn giữ semantic Agent decisions?','Chi phí thêm role có đem lại chất lượng tốt hơn?','Cần evidence nào trước khi đưa ra claim mạnh hơn?','Xin cảm ơn thầy và các bạn.'],[], 'Không có live call, experiment mới, main merge hoặc release/tag trong finalization.')]
NS='xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"';X='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';emu=lambda x:int(x*914400)
def tx(i,text,x,y,w,h,size=22,color='173B50',bold=False):
 ps=''.join('<a:p><a:pPr marL="0" indent="0"/><a:r><a:rPr lang="vi-VN" sz="'+str(size*100)+'" b="'+str(int(bold))+'"><a:solidFill><a:srgbClr val="'+color+'"/></a:solidFill><a:latin typeface="DejaVu Sans"/></a:rPr><a:t>'+escape(line)+'</a:t></a:r><a:endParaRPr lang="vi-VN"/></a:p>' for line in text.split('\n'))
 return f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="Text {i}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0"><a:normAutofit/></a:bodyPr><a:lstStyle/>{ps}</p:txBody></p:sp>'
def picture(i,rid,p,x,y,w,h):
 iw,ih=Image.open(p).size;scale=min(w/iw,h/ih);ww,hh=iw*scale,ih*scale;x+=(w-ww)/2;y+=(h-hh)/2
 return f'<p:pic><p:nvPicPr><p:cNvPr id="{i}" name="{escape(p.name)}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(ww)}" cy="{emu(hh)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
def rels(items):return X+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{t}" Target="{target}"/>' for i,t,target in items)+'</Relationships>'
group='<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
files={};overrides=[]
def put(n,v):files[n]=v.encode() if isinstance(v,str) else v
put('_rels/.rels',rels([('rId1','officeDocument','ppt/presentation.xml')]))
put('ppt/presentation.xml',X+f'<p:presentation {NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>'+''.join(f'<p:sldId id="{256+i}" r:id="rId{i+2}"/>' for i in range(len(S)))+f'</p:sldIdLst><p:sldSz cx="{emu(13.3333)}" cy="{emu(7.5)}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
put('ppt/_rels/presentation.xml.rels',rels([('rId1','slideMaster','slideMasters/slideMaster1.xml')]+[(f'rId{i+2}','slide',f'slides/slide{i+1}.xml') for i in range(len(S))]))
clr='<p:clrMap accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" bg1="lt1" bg2="lt2" folHlink="folHlink" hlink="hlink" tx1="dk1" tx2="dk2"/>'
put('ppt/slideMasters/slideMaster1.xml',X+f'<p:sldMaster {NS}><p:cSld><p:spTree>{group}</p:spTree></p:cSld>{clr}<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>')
put('ppt/slideMasters/_rels/slideMaster1.xml.rels',rels([('rId1','slideLayout','../slideLayouts/slideLayout1.xml'),('rId2','theme','../theme/theme1.xml')]))
put('ppt/slideLayouts/slideLayout1.xml',X+f'<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>{group}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')
put('ppt/slideLayouts/_rels/slideLayout1.xml.rels',rels([('rId1','slideMaster','../slideMasters/slideMaster1.xml')]))
colors={'dk1':'173B50','lt1':'FFFFFF','dk2':'334155','lt2':'F3F7FA','accent1':'176B70','accent2':'416AA3','accent3':'B66B39','accent4':'64748B','accent5':'0F766E','accent6':'6D28D9','hlink':'176B70','folHlink':'6D28D9'}
put('ppt/theme/theme1.xml',X+'<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="CS311"><a:themeElements><a:clrScheme name="CS311">'+''.join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k,v in colors.items())+'</a:clrScheme><a:fontScheme name="CS311"><a:majorFont><a:latin typeface="DejaVu Sans"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="DejaVu Sans"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme><a:fmtScheme name="CS311"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')
for n,(title,bullets,images,note) in enumerate(S,1):
 shapes=tx(2,'CS311 · NHÓM 8 · AI AGENT COORDINATION',.55,.25,11,.3,11,'176B70',True)+tx(3,title,.55,.78,12,1.1,30,'173B50',True)+tx(4,note,.55,6.75,11.8,.5,12,'475569')+tx(5,f'{n:02} / 16',12.05,7.13,.9,.25,10,'64748B')
 rr=[('rId1','slideLayout','../slideLayouts/slideLayout1.xml')]
 for j,b in enumerate(bullets):shapes+=tx(10+j,'• '+b,.75,2.05+j*.77,11.8,.72,21 if n!=1 else 18)
 for j,name in enumerate(images):
  img=FIG/name;media=f'slide{n}-{j}.png';put('ppt/media/'+media,img.read_bytes());rid=f'rId{j+2}';rr.append((rid,'image','../media/'+media));w=12 if len(images)==1 else 6;shapes+=picture(30+j,rid,img,.65+j*6,1.95,w,4.5)
 put(f'ppt/slides/slide{n}.xml',X+f'<p:sld {NS}><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree>{group}{shapes}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>');put(f'ppt/slides/_rels/slide{n}.xml.rels',rels(rr))
ctype={'ppt/presentation.xml':'application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml','ppt/slideMasters/slideMaster1.xml':'application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml','ppt/slideLayouts/slideLayout1.xml':'application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml','ppt/theme/theme1.xml':'application/vnd.openxmlformats-officedocument.theme+xml'}
ctype.update({f'ppt/slides/slide{i}.xml':'application/vnd.openxmlformats-officedocument.presentationml.slide+xml' for i in range(1,17)})
put('[Content_Types].xml',X+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'+''.join(f'<Override PartName="/{k}" ContentType="{v}"/>' for k,v in ctype.items())+'</Types>')
p=OUT/'CS311_Final_Presentation.pptx'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in files.items():z.writestr(n,b)
(OUT/'slide-content.json').write_text(json.dumps([{'slide':i,'title':t,'bullets':b,'figures':im,'note':note} for i,(t,b,im,note) in enumerate(S,1)],indent=2,ensure_ascii=False))
print('Editable PPTX:16slides,text/layouteditable;chartimages backed by suppliedSVG/figurebuilder.',hashlib.sha256(p.read_bytes()).hexdigest())
