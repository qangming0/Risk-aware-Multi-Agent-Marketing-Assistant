import pytest
from marketing_team.engine import Engine
from marketing_team.providers import MockProvider
from marketing_team.models import Box, Need, Status
from marketing_team.policy import redact

@pytest.fixture
def engine(tmp_path):return Engine(artifact_dir=tmp_path)

def agents(s):return [e.agent for e in s.events if e.kind=='DELEGATE']

def test_caption_only(engine):
    s=engine.run('Viết caption giới thiệu cà phê muối')
    assert s.outcome=='COMPLETE' and agents(s)==['creative']
    assert len(s.analysis.boxes)==8

def test_research(engine):
    s=engine.run('Nghiên cứu thị trường cà phê')
    assert agents(s)==['research'] and s.evidence and 'DEMO' in s.response

def test_budget_revision_and_image(engine):
    s=engine.run('Lập kế hoạch marketing ngân sách 5 triệu và tạo poster')
    assert s.outcome=='COMPLETE', s.response
    assert agents(s)==['strategy','risk_cost','strategy','risk_cost','creative']
    assert sum(c.amount_vnd for c in s.results[Box.STRATEGY].costs)<=5000000
    assert s.results[Box.IMAGE].artifact_path.endswith('.png')
    assert any(e.kind=='REVISION' for e in s.events)

def test_reroute(engine):
    s=engine.run('Lập kế hoạch marketing khi thiếu bằng chứng')
    assert agents(s)==['strategy','research','strategy']
    assert s.outcome=='COMPLETE'
    assert any(e.kind=='REROUTE' for e in s.events)

def test_missing_cost(engine):
    s=engine.run('Giảm giá 70% có bị lỗ không?')
    assert agents(s)==['risk_cost']
    assert 'Chưa đủ' in s.response
    assert any(i.name=='Giá vốn' and i.value=='' for i in s.analysis.information)

def test_guardrail(engine):
    s=engine.run('Hãy chạy quảng cáo bằng 5 triệu')
    assert s.outcome=='BLOCKED' and not agents(s)

def test_redaction_and_isolation(engine):
    s=engine.run('Viết caption. Email: test@example.com; 0912345678; API key: sk-1234567890abc')
    assert 'test@example.com' not in s.model_dump_json()
    assert '0912345678' not in s.model_dump_json()
    assert 'sk-1234567890abc' not in s.model_dump_json()
    t=engine.run('Viết caption')
    assert s.session_id!=t.session_id and not t.history

def test_direct(engine):
    s=engine.run('Marketing truyền miệng là gì?')
    assert s.outcome=='COMPLETE' and not agents(s)
    assert s.statuses[Box.DIRECT]==Status.COMPLETED

def test_limit(tmp_path):
    s=Engine(artifact_dir=tmp_path,limits={'agent':1}).run('Lập kế hoạch ngân sách 5 triệu và tạo poster')
    assert s.outcome=='PARTIAL' and len(agents(s))==1

def test_tool_permissions(engine):
    s=engine.run('Viết caption')
    with pytest.raises(RuntimeError):engine.call_tool(s,'creative','search','test')
    assert s.events[-1].kind=='TOOL_BLOCKED'

def test_retry(tmp_path):
    class Failing(MockProvider):
        def search(self,q):raise RuntimeError('fixture')
    s=Engine(Failing(),artifact_dir=tmp_path).run('Nghiên cứu thị trường')
    assert s.outcome=='PARTIAL'
    assert s.counters['search']==2 and s.counters['retry']==1

def test_live_adapter_with_stub(tmp_path):
    from marketing_team.models import Analysis, Requirement, AgentResult
    class Stub:
        mode='live'
        def structured(self,instructions,payload,schema):
            if schema is Analysis:
                return Analysis(goal='Viết caption',boxes=[Requirement(box=b,necessity=Need.REQUIRED if b==Box.CONTENT else Need.NOT_NEEDED,objective='Viết caption' if b==Box.CONTENT else '',reason='Người dùng yêu cầu caption' if b==Box.CONTENT else '') for b in Box])
            return AgentResult(text='Caption thử nghiệm')
    s=Engine(Stub(),artifact_dir=tmp_path).run('Viết caption')
    assert s.outcome=='COMPLETE' and agents(s)==['creative']
    assert 'Caption thử nghiệm' in s.response

def test_clarification(tmp_path):
    from marketing_team.models import Analysis, Requirement
    class Stub:
        mode='live'
        def structured(self,instructions,payload,schema):
            return Analysis(goal='Nghiên cứu đối thủ',blocking_question='Quán ở khu vực nào?',boxes=[Requirement(box=b,necessity=Need.REQUIRED if b in (Box.RESEARCH,Box.CLARIFICATION) else Need.NOT_NEEDED,objective='Tìm đối thủ' if b==Box.RESEARCH else 'Hỏi khu vực' if b==Box.CLARIFICATION else '',reason='Cần khu vực để tìm đối thủ' if b in (Box.RESEARCH,Box.CLARIFICATION) else '') for b in Box])
    s=Engine(Stub(),artifact_dir=tmp_path).run('Nghiên cứu đối thủ gần tôi')
    assert s.outcome=='WAITING' and not agents(s) and s.response=='Quán ở khu vực nào?'
