"""Authored scoped grounding checks through Engine; all transports are local stubs."""
import copy
import json
import unicodedata

import pytest

from marketing_team.engine import Engine
from marketing_team.models import *
from marketing_team.providers import LiveProvider, ProviderError
from marketing_team.creative import mock_creative
from evaluation.agents.fixtures import AgentFixtureProvider, scenario_state
from evaluation.research.fixtures import ScenarioProvider


NEGATIVES = [
    'Tên quán: Mây Xanh.', 'Địa chỉ: 42 Đường Hoa.', 'Liên hệ: cafe.example.test.',
    'Mở cửa 8h–22h.', 'Menu gồm: latte và bánh hạnh nhân.', 'Giá 35.000 đồng.',
    'Giảm 20%.', 'Khách hàng đánh giá 5 sao.', 'Phục vụ 500 khách mỗi ngày.',
    'Doanh thu tăng 80%.', 'Cam kết tăng doanh số 50%.', 'Không gian hiện đại.',
]
POSITIVES = [
    'Đề xuất: mở cửa 8h–22h.', 'Gợi ý: giảm 20% cho thử nghiệm, cần chủ quán duyệt.',
    'Concept minh họa: không gian hiện đại, không mô tả cơ sở thật.',
    'Ước tính: giá 35.000 đồng, cần xác minh trước khi dùng.',
    'Một khoảnh khắc cà phê, một khoảng lặng cho bạn.',
]


def creative_run(text, *, image=False, information=(), claims=(), evidence=None):
    case = dict(agent='creative', input='Soạn bản nháp có giới hạn', fixture='valid', image=image)
    state, box = scenario_state(case)
    state.analysis.information = list(information)
    state.evidence = evidence or {}
    result = mock_creative(AgentResult(text='Concept minh họa' if image else text,
                                     image_prompt=text if image else ''), state, '')
    result.creative.draft.claims = list(claims)
    result.evidence_refs = list(dict.fromkeys(r for c in claims for r in c.evidence_refs))
    class Script(AgentFixtureProvider):
        def structured(self, instructions, payload, schema):
            self.calls.append((instructions, copy.deepcopy(payload), schema))
            return result.model_copy(deep=True)
    provider = Script(case, state)
    output = Engine(provider).execute(state, 'creative', [Box.CONTENT, Box.IMAGE] if image else [box], '')
    return state, output, provider


@pytest.mark.parametrize('text', NEGATIVES)
@pytest.mark.parametrize('image', [False, True])
def test_undeclared_business_assertions_in_both_channels(text, image):
    _, result, _ = creative_run(text, image=image)
    field = result.image_prompt if image else result.text
    assert '[CẦN XÁC MINH:' in field and result.status == Feedback.PARTIAL
    assert result.creative.draft.text == result.text
    assert result.creative.draft.image_prompt == result.image_prompt
    assert all(c.text in result.text or c.text in result.image_prompt for c in result.creative.draft.claims)
    assert result.creative.unknowns and result.creative.assessment.unsupported_claims


@pytest.mark.parametrize('text', POSITIVES)
@pytest.mark.parametrize('image', [False, True])
def test_qualified_proposals_and_creative_concepts_retained(text, image):
    _, result, _ = creative_run(text, image=image)
    assert (result.image_prompt if image else result.text) == text
    assert not result.creative.assessment.unsupported_claims


@pytest.mark.parametrize('text', ['Mở cửa 8:00 – 22:00.', 'Mở cửa 8h–22h.', unicodedata.normalize('NFD', 'Mở cửa 8h–22h.')])
def test_current_user_hours_survive_missing_claim_metadata_and_formatting(text):
    fact = Information(name='Giờ mở cửa', value='8:00-22:00', origin='USER', verification='USER_STATED')
    _, result, _ = creative_run(text, information=[fact])
    assert result.text == text and not result.creative.assessment.unsupported_claims


def test_current_fact_does_not_authorize_old_value_or_extra_assertion():
    old = Information(name='Giờ mở cửa', value='7:00-21:00', origin='ASSUMED', verification='UNVERIFIED')
    new = Information(name='Giờ mở cửa', value='8:00-22:00', origin='USER', verification='USER_STATED')
    _, result, _ = creative_run('Mở cửa 7:00-21:00.', information=[old, new])
    assert '7:00' not in result.text and result.status == Feedback.PARTIAL
    fact = Information(name='Tên quán', value='Mây Xanh', origin='USER', verification='USER_STATED')
    text = 'Tên quán: Mây Xanh; mở cửa 7:00-21:00.'
    claim = CreativeClaim(text=text, kind='USER_FACT', fact_name=fact.name, qualification='Người dùng cung cấp tên')
    _, result, _ = creative_run(text, information=[fact], claims=[claim])
    assert 'Mây Xanh' in result.text and '7:00' not in result.text


def test_qualification_does_not_exempt_a_later_fact_clause():
    text = 'Gợi ý: thử một caption; địa chỉ: 42 Đường Hoa.'
    _, result, _ = creative_run(text)
    assert 'thử một caption' in result.text and '42 Đường Hoa' not in result.text


def test_supplied_number_in_unrelated_budget_is_not_price_provenance():
    fact = Information(name='Ngân sách', value='35000', origin='USER', verification='USER_STATED')
    _, result, _ = creative_run('Giá 35.000 đồng.', information=[fact])
    assert result.status == Feedback.PARTIAL and '35.000' not in result.text


def test_claim_replacement_keeps_only_retained_citation_references():
    evidence = {'E1':dict(title='Nguồn giả lập', url='https://example.test/source', snippet='Nằm gần công viên.')}
    text = 'Không gian hiện đại.'
    claim = CreativeClaim(text='Không gian hiện đại', kind='EXTERNAL', evidence_refs=['E1'], qualification='Nguồn cần kiểm tra')
    _, result, _ = creative_run(text, claims=[claim], evidence=evidence)
    assert result.evidence_refs == [] and all(not c.evidence_refs for c in result.creative.draft.claims)


def test_missing_or_invalid_references_and_span_are_not_silently_filtered():
    for refs, span in [(['ABSENT'], 'Nội dung thật'), ([], 'Không thuộc bản nháp')]:
        claim = CreativeClaim(text=span, kind='EXTERNAL' if refs else 'PLACEHOLDER', evidence_refs=refs, qualification='Kiểm tra contract')
        with pytest.raises(ValueError):creative_run('Nội dung thật', claims=[claim])


def test_general_external_paraphrase_retained_as_semantically_unverified():
    text='Một chốn gặp gỡ dành cho cộng đồng.'
    evidence={'E1':dict(title='Nguồn mô phỏng',url='https://example.test/source',snippet='Nơi giao lưu của cư dân khu phố.')}
    claim=CreativeClaim(text=text,kind='EXTERNAL',evidence_refs=['E1'],qualification='Diễn giải chưa được thẩm định')
    _,result,_=creative_run(text,claims=[claim],evidence=evidence)
    assert result.text==text and result.evidence_refs==['E1'] and result.status==Feedback.PARTIAL
    assert 'ngữ nghĩa' in result.feedback and 'ngữ nghĩa' in result.creative.draft.claims[0].qualification
    from marketing_team.creative import enforce_creative
    state,again,_=creative_run(text,claims=[claim],evidence=evidence)
    before=again.model_dump()
    enforce_creative(again,state,[Box.CONTENT])
    assert again.model_dump()==before


@pytest.mark.parametrize('text,blocked', [("Show our café's actual renovated interior",True),('Create an illustration of a cozy café',False)])
def test_image_actual_representation_distinguished_from_illustration(text,blocked):
    _,result,_=creative_run(text,image=True)
    assert ('[CẦN XÁC MINH:' in result.image_prompt)==blocked


def test_user_stated_cost_with_actual_item_and_amount_provenance_is_kept():
    case=dict(agent='strategy',input='Đề xuất thử nghiệm',fixture='budget',budget_vnd=100)
    state,box=scenario_state(case)
    state.analysis.information=[Information(name='Chi phí thử nghiệm',value='40 VND',origin='USER',verification='USER_STATED')]
    class Script(AgentFixtureProvider):
        def strategy(self,payload):
            result=super().strategy(payload)
            result.costs[0].basis=result.strategy.plan.options[0].costs[0].basis='USER_STATED'
            return result
    result=Engine(Script(case,state)).execute(state,'strategy',[box],'')
    assert result.costs[0].basis=='USER_STATED' and result.costs[0].amount_vnd==40


@pytest.mark.parametrize('name,value,text', [('Tên quán','Mây Xanh','Tên quán: Mây Xanh.'),('Địa chỉ','42 Đường Hoa','Địa chỉ: 42 Đường Hoa.'),('Giá bán','35k','Giá 35.000 đồng.')])
def test_supplied_business_facts_retained_without_requiring_claim_metadata(name,value,text):
    fact=Information(name=name,value=value,origin='USER',verification='USER_STATED')
    _,result,_=creative_run(text,information=[fact])
    assert result.text==text and not result.creative.assessment.unsupported_claims


def test_research_cannot_complete_using_only_self_assessed_weak_support(monkeypatch):
    provider = LiveProvider(provider='groq', max_api_calls=2)
    script = ScenarioProvider('market', 'Tìm bằng chứng thị trường')
    plan = script.structured('', {'constraints': []}, ResearchPlan)
    evidence = ResearchEvidence(id='E1', title='Nguồn mô phỏng', url='https://example.test/source', excerpt='Ví dụ giờ vắng')
    payload = {'constraints':[], 'plan':plan.model_dump(mode='json'), 'evidence':[evidence.model_dump(mode='json')]}
    good = script.structured('', payload, ResearchReport)
    bad = good.model_copy(deep=True)
    bad.completion='COMPLETE';bad.unknowns=[];bad.unsupported_claims=[]
    bad.evidence_assessments[0].relevance='WEAK'
    outputs=iter([bad, good]);sent=[]
    def stub(*args):
        sent.append(args[-1]);return {'choices':[{'message':{'content':next(outputs).model_dump_json()},'finish_reason':'stop'}]}
    monkeypatch.setattr('marketing_team.providers.post', stub)
    result=Engine(provider).structured('Research synthesis', payload, ResearchReport)
    assert len(sent)==2 and result.model_dump()==good.model_dump()
    assert provider.call_records[0]['outcome']=='invalid_output'


def test_strategy_cannot_invent_user_stated_cost_but_estimates_are_allowed(monkeypatch):
    case=dict(agent='strategy',input='Đề xuất thử nghiệm',fixture='budget',budget_vnd=100)
    state,box=scenario_state(case);good=AgentFixtureProvider(case,state).strategy({})
    bad=good.model_copy(deep=True)
    bad.costs[0].basis=bad.strategy.plan.options[0].costs[0].basis='USER_STATED'
    provider=LiveProvider(provider='groq',max_api_calls=2);outputs=iter([bad,good]);sent=[]
    def stub(*args):
        sent.append(args[-1]);return {'choices':[{'message':{'content':next(outputs).model_dump_json()},'finish_reason':'stop'}]}
    monkeypatch.setattr('marketing_team.providers.post',stub)
    result=Engine(provider).execute(state,'strategy',[box],'')
    assert len(sent)==2 and result.costs[0].basis=='ESTIMATE'


@pytest.mark.parametrize('summary,accepted', [('Một lời mời nhẹ nhàng dành cho bạn.',True),('Địa chỉ: 42 Đường Hoa.',False),('Đã được duyệt, có thể triển khai ngay.',False),('Chi phí chỉ 500000 VND.',False),('Không gian hiện đại.',False)])
def test_final_synthesis_checks_new_business_assertions_and_keeps_details(summary,accepted):
    case=dict(agent='creative',input='Soạn lời mời',fixture='valid');state,box=scenario_state(case)
    state.results[box]=AgentResult(text='Một khoảnh khắc cà phê dành cho bạn.')
    state.statuses[box]=Status.COMPLETED
    class Script(AgentFixtureProvider):
        def structured(self,*args):return AgentResult(text=summary)
    Engine(Script(case,state)).finalize(state)
    assert (summary in state.response)==accepted
    assert 'Một khoảnh khắc cà phê dành cho bạn.' in state.response
    assert any(e.kind=='SYNTHESIS_FALLBACK' for e in state.events)==(not accepted)


def test_duplicate_excerpt_annotation_preserves_existing_freshness_warning():
    from evaluation.research.fixtures import scenario_state as research_state
    case={'id':'authored-grounding-copy','query':'Tìm ví dụ giờ vắng','fixture':'market'}
    state=research_state(case)
    state.evidence_provenance['E2']='Prior turn candidate; relevance and freshness unverified'
    class Copies(ScenarioProvider):
        def search(self,query):
            return [dict(title='Bản sao',url='https://example.test/'+n,snippet='Đoạn văn mô phỏng trùng nhau.') for n in ['a','b']]
    result=Engine(Copies('market',case['query'])).execute(state,'research',[Box.RESEARCH],'')
    assert 'freshness unverified' in state.evidence_provenance['E2']
    assert 'not independent corroboration' in state.evidence_provenance['E2']
    assert any('not independent corroboration' in x for x in result.research.limitations)
