"""General authored contract tests; stub transports only, no live compatibility claim."""
import copy
import json

import pytest

from marketing_team.engine import Engine
from marketing_team.models import *
from marketing_team.providers import LiveProvider, ProviderError
from marketing_team.review import enforce_review
from evaluation.agents.fixtures import AgentFixtureProvider, scenario_state
from evaluation.research.fixtures import ScenarioProvider, scenario_state as research_state


def specimen(agent, **changes):
    case = dict(agent=agent, input='Tư vấn một thử nghiệm truyền thông có điều kiện', fixture='valid', budget_vnd=100)
    case.update(changes)
    state, box = scenario_state(case)
    group = [Box.CONTENT, Box.IMAGE] if case.get('image') else [box]
    result = Engine(AgentFixtureProvider(case, state)).execute(state, agent, group, '')
    return state, box, result


def transport(monkeypatch, provider, outputs):
    sent = []
    answers = iter(outputs)
    def fake(url, key, request):
        sent.append(copy.deepcopy(request))
        data = next(answers)
        return {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(data)}}],
                'usage': {'prompt_tokens': 1, 'completion_tokens': 1, 'total_tokens': 2}}
    monkeypatch.setattr('marketing_team.providers.post', fake)
    return sent


@pytest.mark.parametrize('provider_name', ['openai', 'groq', 'gemini'])
@pytest.mark.parametrize('agent', ['strategy', 'risk_cost', 'creative'])
def test_legacy_app_context_failure_uses_same_bounded_repair(monkeypatch, provider_name, agent):
    state, box, good = specimen(agent)
    bad = good.model_copy(deep=True)
    if agent == 'strategy':
        bad.strategy.plan.options[0].evidence_refs = ['ABSENT'];bad.evidence_refs = ['ABSENT']
    elif agent == 'risk_cost':
        bad.review.proposal_id = 'not-the-current-proposal'
    else:
        bad.creative.plan.strategy_id = 'not-the-current-proposal'
    provider = LiveProvider(provider=provider_name, max_api_calls=2)
    sent = transport(monkeypatch, provider, [bad.model_dump(mode='json'), good.model_dump(mode='json')])
    result = Engine(provider).execute(state, agent, [box], '')
    assert result.text == good.text and len(sent) == 2
    assert provider.call_records[0]['outcome'] == 'invalid_output'
    assert provider.call_records[0]['validation']['category'] == 'contextual_validation'
    assert provider.call_records[1]['outcome'] == 'valid'
    assert 'not-the-current-proposal' not in sent[1]['messages'][-1]['content']
    assert 'ABSENT' not in sent[1]['messages'][-1]['content']


@pytest.mark.parametrize('provider_name', ['openai', 'groq', 'gemini'])
def test_research_citation_validation_is_inside_single_repair(monkeypatch, provider_name):
    scripted = ScenarioProvider('market', 'Tìm ví dụ giờ vắng')
    plan = scripted.structured('', {'constraints': []}, ResearchPlan)
    evidence = ResearchEvidence(id='E1', title='Nguồn mô phỏng', url='https://example.test/local', excerpt='Ví dụ giờ vắng')
    payload = {'constraints': [], 'evidence': [evidence.model_dump()], 'plan': plan.model_dump(mode='json')}
    good = scripted.structured('', payload, ResearchReport)
    bad = good.model_copy(deep=True);bad.findings[0].evidence_refs = ['ABSENT']
    provider = LiveProvider(provider=provider_name, max_api_calls=2)
    sent = transport(monkeypatch, provider, [bad.model_dump(mode='json'), good.model_dump(mode='json')])
    result = Engine(provider).structured('Research synthesis contract', payload, ResearchReport)
    assert result.findings[0].evidence_refs == ['E1'] and len(sent) == 2
    assert provider.call_records[0]['validation']['category'] == 'contextual_validation'


def test_research_identical_excerpts_at_different_urls_not_independent():
    class Duplicate(ScenarioProvider):
        def search(self, query):
            return [{'title': 'Bản sao', 'url': 'https://example.test/' + n,
                     'snippet': 'Cùng một đoạn văn mô phỏng.'} for n in ['a', 'b']]
    case = {'id': 'authored-copy', 'query': 'Tìm ví dụ giờ vắng', 'fixture': 'market'}
    state = research_state(case)
    result = Engine(Duplicate('market', case['query'])).execute(state, 'research', [Box.RESEARCH], '')
    assert len(result.research.evidence_assessments) == 2  # Preserve the original source identities.
    assert any('not independent corroboration' in x for x in result.research.limitations)
    assert state.evidence_provenance['E2'].startswith('Duplicate excerpt of E1')


@pytest.mark.parametrize('target', [Box.RISK, Box.COST, Box.RESEARCH])
def test_legacy_reviewer_revision_requires_actual_proposal_owner(target):
    state, _, result = specimen('risk_cost', fixture='budget')
    result.review.revision.target = result.revision_target = target
    with pytest.raises(ValueError, match='owner|own'):
        enforce_review(Engine(), result, state)


def test_image_failure_retains_valid_text_and_conditional_assessment(monkeypatch):
    state, _, good = specimen('creative', image=True, fixture='image')
    good.assessment = 'ACCEPTABLE'
    provider = LiveProvider(provider='openai', max_api_calls=1)
    transport(monkeypatch, provider, [good.model_dump(mode='json')])
    monkeypatch.setattr(provider, 'image', lambda *a: (_ for _ in ()).throw(ProviderError('Unavailable', category='unsupported_capability')))
    result = Engine(provider, limits={'image': 1, 'retry': 0}).execute(state, 'creative', [Box.CONTENT, Box.IMAGE], '')
    assert result.status == Feedback.PARTIAL and result.text == good.text
    assert result.assessment == 'ACCEPTABLE_WITH_CONDITIONS'
    assert not result.artifact_path


def test_failed_context_repair_never_uses_third_request(monkeypatch):
    state, box, bad = specimen('creative');bad.creative.plan.strategy_id = 'stale'
    provider = LiveProvider(provider='groq', max_api_calls=3)
    sent = transport(monkeypatch, provider, [bad.model_dump(mode='json')] * 3)
    with pytest.raises(ProviderError) as failure:
        Engine(provider).execute(state, 'creative', [box], '')
    assert failure.value.category == 'structured_output' and len(sent) == 2


def test_canonical_role_path_still_checks_initial_and_repair(monkeypatch):
    from test_role_decision_v1 import creative
    state, box, _ = specimen('creative')
    good = creative().model_dump(mode='json');bad = copy.deepcopy(good)
    bad['draft']['claims'] = [dict(text='Not an actual draft span', kind='PLACEHOLDER',
                                  fact_name=None, evidence_refs=[], qualification='Unprovided detail')]
    provider = LiveProvider(provider='gemini', max_api_calls=2);provider.interface_version = 'role-decision-v1'
    sent = transport(monkeypatch, provider, [bad, good])
    result = Engine(provider).execute(state, 'creative', [box], '')
    assert result.text == good['draft']['text'] and len(sent) == 2
    assert provider.call_records[0]['validation']['category'] == 'contextual_validation'


@pytest.mark.parametrize('cap', [0, 1])
def test_context_repair_cannot_bypass_physical_cap(monkeypatch, cap):
    state, box, bad = specimen('creative');bad.creative.plan.strategy_id = 'stale'
    provider = LiveProvider(provider='groq', max_api_calls=cap)
    sent = transport(monkeypatch, provider, [bad.model_dump(mode='json')] * 2)
    with pytest.raises(ProviderError):Engine(provider).execute(state, 'creative', [box], '')
    assert len(sent) <= cap


@pytest.mark.parametrize('amount', [0, 7, 900000000])
def test_business_budget_not_limited_by_provider_token_budget(amount):
    state, box, result = specimen('risk_cost', budget_vnd=amount)
    # Existing deterministic review arithmetic and unknown/cap policy remain authoritative.
    assert result.review.costs.known_total_vnd == 40
    assert state.analysis.budget_vnd == amount
    assert result.review.costs.feasibility == ('OVER_CAP' if amount < 40 else 'WITHIN_CAP')


@pytest.mark.parametrize('provider_name', ['openai', 'groq', 'gemini'])
@pytest.mark.parametrize('agent', ['strategy', 'risk_cost', 'creative'])
def test_all_role_decision_provider_paths_send_actual_versioned_prompt(monkeypatch, provider_name, agent):
    from pathlib import Path
    from test_role_decision_v1 import strategy, creative
    from marketing_team.decisions import RiskDecisionV1, ROLE_SCHEMAS
    state, box, _ = specimen(agent)
    decision = (strategy() if agent == 'strategy' else creative() if agent == 'creative' else
                RiskDecisionV1(verdict='ACCEPTABLE_WITH_CONDITIONS', handoff='Đánh giá có điều kiện', material_risk=False))
    provider = LiveProvider(provider=provider_name, max_api_calls=1);provider.interface_version = 'role-decision-v1'
    sent = transport(monkeypatch, provider, [decision.model_dump(mode='json')])
    result = Engine(provider).execute(state, agent, [box], '')
    assert len(sent) == 1 and getattr(result, {'risk_cost': 'review'}.get(agent, agent)) is not None
    prompt = (Path(__file__).resolve().parents[1] / 'marketing_team/prompts' / (agent + '_decision_v1.txt')).read_text()
    assert sent[0]['messages'][0]['content'].startswith(prompt)
    assert provider.call_records[0]['canonical_schema'] == 'AgentResult'
    assert provider.call_records[0]['contextual_validation']['outcome'] == 'valid'
    if provider_name == 'gemini':
        assert sent[0]['response_format'] == {'type': 'json_object'}
    else:
        assert sent[0]['response_format']['json_schema']['name'] == ROLE_SCHEMAS[agent].__name__


@pytest.mark.parametrize('agent', ['creative', 'risk_cost'])
def test_top_level_unavailable_reference_also_enters_bound_repair(monkeypatch, agent):
    state, box, good = specimen(agent);bad = good.model_copy(deep=True)
    bad.evidence_refs.append('ABSENT')
    provider = LiveProvider(provider='groq', max_api_calls=2)
    sent = transport(monkeypatch, provider, [bad.model_dump(mode='json'), good.model_dump(mode='json')])
    result = Engine(provider).execute(state, agent, [box], '')
    assert result.evidence_refs == good.evidence_refs and len(sent) == 2
    assert provider.call_records[0]['validation']['errors'][0]['constraint'] == 'handoff_references'


def test_invalid_duplicate_row_does_not_hide_valid_source():
    class Mixed(ScenarioProvider):
        def search(self, query):
            return [None, {'title': 'Invalid', 'url': 'file:///not-a-public-source', 'snippet': 'Cùng đoạn văn.'},
                    {'title': 'Valid', 'url': 'https://example.test/valid', 'snippet': 'Cùng đoạn văn.'}]
    case = {'id': 'authored-mixed', 'query': 'Tìm ví dụ giờ vắng', 'fixture': 'market'}
    state = research_state(case)
    result = Engine(Mixed('market', case['query'])).execute(state, 'research', [Box.RESEARCH], '')
    assert result.evidence_refs and len(state.research_evidence) == 1
    assert next(iter(state.research_evidence.values())).url == 'https://example.test/valid'


@pytest.mark.parametrize('provider_name', ['openai', 'groq', 'gemini'])
def test_research_plan_provider_contract_is_locally_executable(monkeypatch, provider_name):
    plan = ScenarioProvider('market', 'Tìm ví dụ giờ vắng').structured('', {'constraints': []}, ResearchPlan)
    provider = LiveProvider(provider=provider_name, max_api_calls=1)
    sent = transport(monkeypatch, provider, [plan.model_dump(mode='json')])
    actual = Engine(provider).structured('Research planning contract', {'constraints': []}, ResearchPlan)
    assert actual == plan and len(sent) == 1
    assert actual.queries[0].need_id == actual.needs[0].id
