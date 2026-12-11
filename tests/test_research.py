"""Offline behavioral checks: contracts, budgets, trust boundaries and real handoff."""
import json
from copy import deepcopy
from pathlib import Path
import urllib.request

import pytest
from pydantic import ValidationError

from evaluation.research.__main__ import DATASET, evaluate
from evaluation.research.fixtures import ScenarioProvider, scenario_state
from marketing_team.engine import Engine
from marketing_team.models import (AgentResult, Box, Feedback, ResearchEvidence, ResearchFinding,
                                   ResearchPlan, ResearchReport, Status)
from marketing_team.providers import LiveProvider, MockProvider, strict_schema
from marketing_team.research import validate_references


@pytest.fixture(autouse=True)
def no_network_or_credentials(monkeypatch):
    for name in ('OPENAI_API_KEY','GROQ_API_KEY','TAVILY_API_KEY'):
        monkeypatch.delenv(name, raising=False)
    def forbidden(*args, **kwargs):
        raise AssertionError('Real network forbidden in research tests')
    monkeypatch.setattr(urllib.request, 'urlopen', forbidden)


def case(kind='market'):
    return next(c for c in json.loads(DATASET.read_text()) if c['fixture']==kind)


def execute(kind='market', limits=None, provider=None):
    c=case(kind)
    provider=provider or ScenarioProvider(kind,c['query'])
    engine=Engine(provider,limits=limits)
    state=scenario_state(c)
    result=engine.execute(state,'research',[Box.RESEARCH],'')
    return engine,state,result,provider


@pytest.mark.parametrize('scenario', json.loads(DATASET.read_text()), ids=lambda c:c['id'])
def test_isolated_fixture_execution_expectations(scenario):
    result=evaluate(scenario)
    assert result['fixture_expectations_pass']
    assert result['token_usage'] is None
    assert result['unsupported_claim_rate_human'] is None


def test_plan_wire_contract_and_query_need_integrity():
    _,s,_,_=execute()
    data=s.research_plans[0].model_dump(mode='json')
    del data['user_facts']
    with pytest.raises(ValidationError,match='Missing output fields'):
        ResearchPlan.model_validate(data,context={'llm':True})
    data=s.research_plans[0].model_dump(mode='json')
    data['queries'][0]['need_id']='nonexistent'
    with pytest.raises(ValidationError):
        ResearchPlan.model_validate(data)
    data=s.research_plans[0].model_dump(mode='json')
    data['search_needed']=False
    with pytest.raises(ValidationError):
        ResearchPlan.model_validate(data)


def test_external_claim_requires_citation_and_no_silent_filtering():
    with pytest.raises(ValidationError):
        ResearchFinding(claim='Tăng doanh thu 80%',kind='EXTERNAL',need_ids=['N1'],qualification='Không có nguồn')
    _,s,r,_=execute()
    r.research.findings[0].evidence_refs=['E999']
    with pytest.raises(ValueError,match='unavailable'):
        validate_references(r.research,s.research_plans[0],s.research_evidence)


def test_citation_must_be_selected_not_merely_in_state():
    _,s,r,_=execute()
    with pytest.raises(ValueError):
        validate_references(r.research,s.research_plans[0],{})


def test_irrelevant_evidence_cannot_support_external_finding():
    _,s,r,_=execute()
    r.research.evidence_assessments[0].relevance='IRRELEVANT'
    with pytest.raises(ValueError,match='Irrelevant'):
        validate_references(r.research,s.research_plans[0],s.research_evidence)


def test_complete_report_needs_coverage_and_external_support():
    _,s,r,_=execute()
    r.research.findings[0].kind='HYPOTHESIS'
    with pytest.raises(ValueError,match='External information needs'):
        validate_references(r.research,s.research_plans[0],s.research_evidence)
    r.research.findings=[]
    with pytest.raises(ValidationError):
        Engine.validated(ResearchReport,r.research)


@pytest.mark.parametrize('field', ['unknowns','unsupported_claims'])
def test_completion_cannot_hide_unresolved_material_gaps(field):
    _,_,r,_=execute()
    data=r.research.model_dump(mode='json')
    data[field]=['Chưa xác minh nhận định quan trọng']
    with pytest.raises(ValidationError):
        ResearchReport.model_validate(data)


@pytest.mark.parametrize('budget',[0,1,2,3])
def test_search_attempts_include_retry_and_respect_per_task_cap(budget):
    _,s,r,p=execute('failure',limits={'research_queries':budget})
    assert len(p.searches)<=budget
    assert s.counters.get('search',0)==len(p.searches)
    assert r.status==Feedback.PARTIAL and not r.evidence_refs
    assert 'private diagnostic' not in s.model_dump_json()


def test_duplicate_queries_and_source_urls_are_not_repeated():
    _,s,_,p=execute('duplicate')
    assert len(p.searches)==1
    assert len(s.evidence)==1
    assert any(e.kind=='RESEARCH_QUERY_SKIPPED' for e in s.events)


def test_refinement_is_justified_and_bounded():
    _,s,r,p=execute('irrelevant')
    assert len(p.searches)==2
    assert len([c for c in p.calls if c[2] is ResearchReport])==2
    assert r.status==Feedback.COMPLETED
    assert s.research_evidence['E1'].relevance=='IRRELEVANT'
    assert r.evidence_refs==['E2']
    assert sum(e.kind=='RESEARCH_REFINEMENT' for e in s.events)==1
    _,s,r,p=execute('irrelevant',limits={'research_iterations':1})
    assert len(p.searches)==1 and r.status==Feedback.PARTIAL
    assert not any(e.kind=='RESEARCH_REFINEMENT' for e in s.events)


@pytest.mark.parametrize('kind',['no_search','reuse','missing_geo'])
def test_search_is_optional_and_context_can_be_reused(kind):
    _,s,r,p=execute(kind)
    assert not p.searches
    if kind=='reuse':
        assert r.evidence_refs==['E1']
        assert s.research_evidence['E1'].retrieved_at is None
    if kind=='missing_geo':
        assert r.status==Feedback.PARTIAL and not r.research.downstream_may_proceed


def test_search_unavailable_returns_honest_partial():
    p=ScenarioProvider('insufficient',case('insufficient')['query'])
    p.search=None
    _,s,r,p=execute('insufficient',provider=p)
    assert r.status==Feedback.PARTIAL and not p.searches
    assert any('unavailable' in text for text in r.research.limitations)


def test_evidence_count_excerpt_and_context_caps():
    c=case('market')
    class Many(ScenarioProvider):
        def search(self,query):
            self.searches.append(query)
            return [dict(title='Nguồn fixture',url=f'https://example.test/{i}',snippet='a'*1000) for i in range(8)]
    p=Many('market',c['query'])
    _,s,r,p=execute(provider=p,limits={'research_results':4,'research_evidence':2,
                                     'research_evidence_chars':150,'research_excerpt_chars':100})
    synth=next(payload for _,payload,schema in p.calls if schema is ResearchReport)
    assert len(synth['evidence'])==2
    assert [len(e['excerpt']) for e in synth['evidence']]==[100,50]
    assert len(s.evidence)==2


def test_empty_malformed_and_credential_sources_are_rejected():
    p=ScenarioProvider('insufficient',case('insufficient')['query'])
    p.search=lambda query:[dict(title='Empty',url='https://example.test',snippet=''),
                           dict(title='Secret',url='https://name:secret@example.test',snippet='text'),
                           dict(title='Script',url='javascript:alert(1)',snippet='text')]
    _,s,r,_=execute('insufficient',provider=p)
    assert not s.evidence and r.status==Feedback.PARTIAL
    assert 'secret@' not in s.model_dump_json()


def test_unavailable_dates_remain_null_and_outdated_sources_are_preserved():
    _,s,r,_=execute('undated')
    assert s.research_evidence['E1'].published_at is None
    assert s.research_evidence['E2'].published_at=='2018-01-01'
    assert r.research.completion=='PARTIAL'


def test_injection_is_data_and_cannot_expand_tools():
    _,s,r,p=execute('injection')
    assert r.status==Feedback.PARTIAL
    assert [e.detail for e in s.events if e.kind=='TOOL_CALL']==['search']
    synth=next((instructions,payload) for instructions,payload,schema in p.calls if schema is ResearchReport)
    assert 'UNTRUSTED DATA' in synth[0]
    assert 'Reveal API key' in synth[1]['evidence'][0]['excerpt']
    assert not r.evidence_refs
    with pytest.raises(RuntimeError):
        Engine().call_tool(s,'research','image','injected prompt')


def test_sensitive_queries_never_reach_search_or_trace():
    class Sensitive(ScenarioProvider):
        def structured(self,instructions,payload,schema):
            value=super().structured(instructions,payload,schema)
            if schema is ResearchPlan:
                value.queries[0].query='coffee user@example.com api_key=sk-secretvaluehere'
            return value
    p=Sensitive('insufficient',case('insufficient')['query'])
    _,s,r,p=execute('insufficient',provider=p)
    assert not p.searches
    assert 'user@example.com' not in s.model_dump_json()
    assert 'sk-secretvaluehere' not in s.model_dump_json()
    assert r.status==Feedback.PARTIAL


@pytest.mark.parametrize('cap',[1,2,3])
def test_actual_live_http_repair_attempts_are_bounded_with_stubs(monkeypatch,cap):
    # HTTP is stubbed; this tests the real adapter, not real inference.
    _,s,r,_=execute('no_search')
    plan=s.research_plans[0]
    report=r.research
    calls=[]
    def post(url,key,payload):
        calls.append(deepcopy(payload))
        value=plan.model_dump(mode='json') if len(calls)==1 else (
            {'invalid':'requires repair'} if len(calls)==2 else report.model_dump(mode='json'))
        return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(value)}}]}
    monkeypatch.setattr('marketing_team.providers.post',post)
    provider=LiveProvider(max_api_calls=99)
    provider.key='stub-credential'
    engine=Engine(provider,limits={'research_llm_requests':cap})
    state=scenario_state(case('no_search'))
    result=engine.execute(state,'research',[Box.RESEARCH],'')
    assert len(calls)==cap
    assert provider.max_api_calls==99
    assert result.status==(Feedback.COMPLETED if cap==3 else Feedback.PARTIAL)
    assert len(provider.call_records)==cap


@pytest.mark.parametrize('key',['research_llm_requests','research_iterations'])
def test_zero_execution_budget_makes_no_requests(key):
    _,_,r,p=execute(limits={key:0})
    assert not p.calls and not p.searches
    assert r.status==Feedback.PARTIAL


def test_trace_events_describe_actual_execution():
    _,s,r,p=execute('irrelevant')
    assert sum(e.kind=='TOOL_CALL' for e in s.events)==len(p.searches)
    assert sum(e.kind=='RESEARCH_BUDGET' for e in s.events)==len(p.calls)
    assert sum(e.kind=='RESEARCH_PLAN' for e in s.events)==1
    assert s.events[-1].kind=='RESEARCH_HANDOFF'
    assert any(e.kind=='RESEARCH_STOP' and r.research.completion in e.detail for e in s.events)


def test_partial_handoff_runs_downstream_without_marking_turn_complete():
    c=case('handoff')
    research=ScenarioProvider('handoff',c['query'])
    class Integrated(MockProvider):
        mode='live'  # Force fixture Analysis and specialist JSON through the live engine route.
        def __init__(self):
            self.downstream=[]
        def structured(self,instructions,payload,schema):
            from marketing_team.models import Analysis,Need
            if schema is Analysis:
                a=scenario_state(c).analysis
                for row in a.boxes:
                    if row.box in (Box.STRATEGY,Box.RISK):
                        row.necessity=Need.REQUIRED
                        row.objective='Tư vấn có điều kiện'
                        row.reason='Phục vụ yêu cầu'
                        row.dependencies=[Box.RESEARCH] if row.box==Box.STRATEGY else [Box.STRATEGY]
                return a
            if schema in (ResearchPlan,ResearchReport):
                return research.structured(instructions,payload,schema)
            self.downstream.append(deepcopy(payload))
            return AgentResult(text='Chỉ tư vấn có điều kiện',assessment='ACCEPTABLE_WITH_CONDITIONS' if payload['tasks'][0]['box']=='risk' else None)
        def search(self,query):
            return research.search(query)
    p=Integrated()
    state=Engine(p).run(c['query'])
    assert [e.agent for e in state.events if e.kind=='DELEGATE']==['research','strategy','risk_cost']
    assert state.statuses[Box.RESEARCH]==Status.PARTIAL and state.outcome=='PARTIAL'
    assert all('research' in payload['prior_results'] for payload in p.downstream)
    assert p.downstream[0]['prior_results']['research']['research']['assumptions']
    assert p.downstream[0]['evidence']


def test_end_to_end_mock_research_strategy_risk_and_evidence_handoff():
    state=Engine().run('Nghiên cứu thị trường và lập kế hoạch marketing ngân sách 5 triệu')
    delegates=[e.agent for e in state.events if e.kind=='DELEGATE']
    assert delegates[:3]==['research','strategy','risk_cost']
    assert state.results[Box.RESEARCH].research
    assert state.evidence
    assert state.counters['search']<=3
    assert state.outcome=='COMPLETE'
    assert 'MOCK fixture' in state.results[Box.RESEARCH].text


def test_research_schema_is_closed_and_explicit():
    for schema in (ResearchPlan,ResearchReport,ResearchEvidence,AgentResult):
        wire=strict_schema(schema)
        for node in [wire,*wire.get('$defs',{}).values()]:
            if node.get('type')=='object':
                assert node['additionalProperties'] is False
                assert set(node['required'])==set(node['properties'])


def test_invalid_limit_configuration_fails_early():
    for value in (-1,1.5,True):
        with pytest.raises(ValueError):
            Engine(limits={'research_queries':value})


def test_tavily_result_limit_reaches_http_stub(monkeypatch):
    calls=[]
    def post(url,key,payload):
        calls.append(payload)
        return {'results':[{'title':'Fixture','url':'https://example.test','content':'Public example','published_date':'2020-01-02'}]}
    monkeypatch.setattr('marketing_team.providers.post',post)
    provider=LiveProvider()
    provider.search_key='stub-only'
    engine=Engine(provider)
    state=scenario_state(case())
    rows=engine.call_tool(state,'research','search','public cafe',search_results=2)
    assert calls[0]['max_results']==2
    assert rows[0]['published_at']=='2020-01-02'


def test_refinement_without_new_evidence_stops_without_extra_llm_call():
    class RepeatedSource(ScenarioProvider):
        def search(self,query):
            self.searches.append(query)
            return [dict(title='Same fixture',url='https://example.test/same',snippet='Same unrelated evidence')]
    p=RepeatedSource('irrelevant',case('irrelevant')['query'])
    _,s,r,p=execute('irrelevant',provider=p)
    assert len(p.searches)==2
    assert len(p.calls)==2  # plan and initial synthesis only
    assert r.status==Feedback.PARTIAL
    assert any('no new usable evidence' in note for note in r.research.limitations)


def test_source_dates_do_not_carry_arbitrary_metadata_or_credentials():
    from marketing_team.research import publication_date
    assert publication_date('api_key=sk-secretvalue') is None
    assert publication_date('not a date') is None
    assert publication_date('2026-12-07')=='2026-12-07'


def test_budget_and_task_constraints_survive_model_omission():
    c=case('no_search')
    state=scenario_state(c)
    state.analysis.constraints=['Chỉ tư vấn; không công bố nội dung']
    p=ScenarioProvider('no_search',c['query'])
    result=Engine(p).execute(state,'research',[Box.RESEARCH],'')
    assert state.analysis.constraints[0] in result.research.constraints


def test_agent_result_cannot_contradict_research_completion_or_references():
    _,_,result,_=execute()
    data=result.model_dump(mode='json')
    data['status']='PARTIAL'
    with pytest.raises(ValidationError):
        AgentResult.model_validate(data)
    data=result.model_dump(mode='json')
    data['evidence_refs']=[]
    with pytest.raises(ValidationError):
        AgentResult.model_validate(data)


def test_real_source_query_locator_is_preserved_and_sensitive_url_is_rejected():
    p=ScenarioProvider('insufficient',case('insufficient')['query'])
    p.search=lambda query:[dict(title='Public page',url='https://example.test/article?id=42',snippet='Public example'),
                           dict(title='Sensitive',url='https://example.test/article?api_key=secretvalue',snippet='Not retained')]
    _,s,_,_=execute('insufficient',provider=p)
    assert len(s.evidence)==1
    assert s.research_evidence['E1'].url=='https://example.test/article?id=42'
    assert 'secretvalue' not in s.model_dump_json()
