"""Evaluation correctness and budgets use deterministic fixtures, never real APIs."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from evaluation.coordinator import evaluate_case, main, prompt_text, run_evaluation, write_results
from evaluation.dataset import Case, load_dataset
from evaluation.scoring import aggregate, numeric_values, score_case
from marketing_team.models import Analysis, Box, Need, Requirement
from marketing_team.providers import LiveProvider, MockProvider, ProviderError


def analysis(needs=None, **kwargs):
    needs = needs or {Box.CONTENT:Need.REQUIRED}
    return Analysis(goal=kwargs.pop('goal','Viết caption cà phê muối'), boxes=[
        Requirement(box=box, necessity=needs.get(box,Need.NOT_NEEDED),
                    objective='Nhiệm vụ ' + box.value if box in needs else '',
                    reason='Đáp ứng mục tiêu được nêu' if box in needs else '') for box in Box], **kwargs)


@pytest.fixture
def cases():
    return load_dataset()[1]


def envelope(value, usage=None):
    result = {'choices':[{'finish_reason':'stop','message':{'content':value}}]}
    if usage is not None:
        result['usage'] = usage
    return result


def test_dataset_complete_partitioned_and_has_all_requested_categories(cases):
    assert len(cases) == 40
    assert sum(case.split == 'dev' for case in cases) == 28
    assert sum(case.split == 'held_out' for case in cases) == 12
    assert len({case.id for case in cases}) == 40
    categories = {category for case in cases for category in case.categories}
    assert {'simple','multi_agent','explicit','implicit','negation','exclusions','missing_critical',
            'missing_nonessential','facts','assumptions','inference','risk','ambiguity','multi_turn',
            'correction','mixed_scope','out_of_domain'} <= categories
    for case in cases:
        assert set(case.expected.requirements) == set(Box)
        assert case.expected.goal and case.expected.assumptions and case.expected.clarification_rationale
    assert any(case.previous_analysis is not None for case in cases if case.split == 'held_out')


@pytest.mark.parametrize('mutation', ['missing_box','bad_label','bad_importance','empty_path','empty_goal_anchor','history'])
def test_rubric_rejects_broken_annotations(cases, mutation):
    data = cases[0].model_dump(mode='json')
    if mutation == 'missing_box':
        del data['expected']['requirements']['image']
    elif mutation == 'bad_label':
        data['expected']['requirements']['image']['allowed'] = ['MAYBE']
    elif mutation == 'bad_importance':
        data['expected']['information'] = [{'aliases':['giá'],'importance':['CRITICALL'],'rationale':'Nhu cầu'}]
    elif mutation == 'empty_path':
        data['expected']['at_least_one_required'] = [[]]
    elif mutation == 'empty_goal_anchor':
        data['expected']['goal_anchors'] = [[]]
    else:
        data['history'] = [{'query':'Một câu hỏi'}]
    with pytest.raises(ValidationError):
        Case.model_validate(data)


def test_duplicate_ids_and_contexts_rejected(tmp_path, cases):
    source = {'schema_version':'1.0','cases':[cases[0].model_dump(mode='json')]*2}
    path = tmp_path / 'bad.json'
    path.write_text(json.dumps(source))
    with pytest.raises(ValueError, match='unique'):
        load_dataset(path)
    source['cases'][1] = deepcopy(source['cases'][1])
    source['cases'][1]['id'] = 'different'
    path.write_text(json.dumps(source))
    with pytest.raises(ValueError, match='Duplicate query'):
        load_dataset(path)


def test_perfect_match_scores_and_proxies(cases):
    row = evaluate_case(cases[0], MockProvider(), prompt_text('current'))
    metrics = aggregate([row],[cases[0]],'mock')
    assert metrics['requirement_macro_f1'] == 1
    assert metrics['required_box_recall'] == 1
    assert metrics['unnecessary_activation_rate'] == 0
    assert metrics['clarification_accuracy'] == 1
    assert metrics['structured_output_validity'] == 1
    assert metrics['context_preservation'] is None
    assert metrics['repair_rate'] is None and metrics['reported_tokens'] is None


def test_alternative_labels_accepted_without_forcing_one_path(cases):
    case = next(case for case in cases if case.id == 'dev-13')
    prediction = analysis({Box.COST:Need.REQUIRED, Box.RISK:Need.REQUIRED, Box.STRATEGY:Need.REQUIRED}, budget_vnd=3000000)
    row = {'id':case.id,'attempted':True,'status':'valid','structured_valid':True,'api_records':[],
           'latency_ms':1.0,'score':score_case(case,prediction)}
    metrics = aggregate([row],[case],'mock')
    assert metrics['requirement_macro_f1'] == 1
    assert metrics['canonical_macro_f1'] < 1
    assert metrics['required_box_recall'] == 1


def test_false_activation_recall_and_macro_denominators(cases):
    case = cases[0]
    prediction = analysis({Box.DIRECT:Need.REQUIRED})
    row = {'id':case.id,'attempted':True,'status':'valid','structured_valid':True,'api_records':[],
           'latency_ms':1.0,'score':score_case(case,prediction)}
    metrics = aggregate([row],[case],'mock')
    assert metrics['required_box_recall'] == 0 and metrics['required_box_denominator'] == 1
    assert metrics['unnecessary_activation_rate'] == pytest.approx(1/7)
    assert metrics['requirement_macro_f1'] == pytest.approx(3/7)


def test_invalid_attempts_scored_but_unrun_cases_not(cases):
    case = cases[0]
    invalid = {'id':case.id,'attempted':True,'status':'invalid_output','structured_valid':False,
               'latency_ms':1.0,'api_records':[],'score':score_case(case,None)}
    metrics = aggregate([invalid],[case],'live')
    assert metrics['structured_output_validity'] == 0
    assert metrics['requirement_macro_f1'] == 0 and metrics['required_box_recall'] == 0
    skipped = invalid | {'attempted':False,'status':'skipped_budget','latency_ms':None,'score':None}
    metrics = aggregate([skipped],[case],'live')
    assert metrics['attempted_cases'] == 0 and metrics['requirement_macro_f1'] is None
    assert metrics['structured_output_validity'] is None and metrics['clarification_accuracy'] is None


def test_runner_isolated_and_does_not_silently_use_policy_or_specialists(cases, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('Specialist/engine execution is forbidden in Coordinator evaluation')
    monkeypatch.setattr('marketing_team.engine.Engine.run', forbidden)
    monkeypatch.setattr(MockProvider, 'search', forbidden)
    monkeypatch.setattr(MockProvider, 'image', forbidden)
    case = next(case for case in cases if case.id == 'dev-27')
    result = run_evaluation([case],MockProvider(),prompt_text('current'))
    assert result['metrics']['api_calls'] == 0
    assert result['cases'][0]['analysis']['scope'] == 'IN_SCOPE'
    assert result['cases'][0]['score']['scope_match'] is False


def test_history_is_input_not_gold_label_leakage(cases):
    case = next(case for case in cases if case.id == 'dev-25')
    class Spy:
        mode = 'live'
        def structured(self, instructions, payload, schema):
            self.payload, self.schema = payload, schema
            return analysis({Box.RESEARCH:Need.REQUIRED})
    provider = Spy()
    evaluate_case(case,provider,prompt_text('current'))
    assert provider.schema is Analysis
    assert set(provider.payload) == {'query','history','previous_analysis'}
    assert provider.payload['history'] == case.history
    assert provider.payload['previous_analysis'] == case.previous_analysis.model_dump(mode='json')


def test_context_correction_distinguishes_none_zero_and_corrected_amount(cases):
    discard = next(case for case in cases if case.id == 'dev-26')
    assert all(check['match'] for check in score_case(discard,analysis(budget_vnd=None,goal='Viết caption không gian yên tĩnh'))['context'])
    assert not all(check['match'] for check in score_case(discard,analysis(budget_vnd=5000000))['context'])
    zero = next(case for case in cases if case.id == 'dev-09')
    assert score_case(zero,analysis(budget_vnd=0))['context'][0]['match']
    assert not score_case(zero,analysis(budget_vnd=None))['context'][0]['match']


@pytest.mark.parametrize('source,expected', [('5 triệu','5000000'),('5,5 triệu','5500000'),
    ('40.000 đồng','40000'),('2.000,5','2000.5'),('0 đồng','0'),('12k','12000')])
def test_numeric_diagnostic_handles_vietnamese_quantity_notation(source,expected):
    assert numeric_values(source) == numeric_values(expected)


def test_token_usage_and_repair_observed_from_real_adapter_boundary(cases,monkeypatch):
    responses = iter([envelope('{broken',{'prompt_tokens':10,'completion_tokens':2,'total_tokens':12}),
                      envelope(analysis().model_dump_json(),{'prompt_tokens':20,'completion_tokens':4,'total_tokens':24})])
    sent = []
    def fake_post(url,key,payload):
        sent.append(payload)
        return next(responses)
    monkeypatch.setattr('marketing_team.providers.post',fake_post)
    result = run_evaluation([cases[0]],LiveProvider(max_api_calls=2,max_completion_tokens=1000),
                            prompt_text('current'),{'fixture':'monkeypatched HTTP; not an LLM run'})
    assert result['metrics']['api_calls'] == 2 and result['metrics']['repair_rate'] == 1
    assert result['metrics']['initial_output_validity'] == 0
    assert result['metrics']['structured_output_validity'] == 1
    assert result['metrics']['reported_tokens'] == {'prompt_tokens':30,'completion_tokens':6,'total_tokens':36}
    assert result['metrics']['usage_complete']
    assert all(payload['max_completion_tokens'] == 1000 for payload in sent)


def test_budget_covers_repairs_and_records_skips_without_fake_scores(cases,monkeypatch):
    calls=[]
    def invalid(*args):
        calls.append(True)
        return envelope('{bad')
    monkeypatch.setattr('marketing_team.providers.post',invalid)
    result=run_evaluation(cases[:3],LiveProvider(max_api_calls=1),prompt_text('current'))
    assert len(calls) == 1 and result['metrics']['api_calls'] == 1
    assert result['cases'][0]['status'] == 'incomplete_budget'
    assert all(row['status'] == 'skipped_budget' and row['score'] is None for row in result['cases'][1:])
    assert result['metrics']['attempted_cases'] == 1 and result['metrics']['reported_tokens'] is None


def test_provider_failure_not_structured_output_observation(cases,monkeypatch):
    def failed(*args):
        raise ProviderError('sensitive-provider-body')
    monkeypatch.setattr('marketing_team.providers.post',failed)
    result=run_evaluation([cases[0]],LiveProvider(max_api_calls=2),prompt_text('current'))
    assert result['metrics']['successful_analysis_rate'] == 0
    assert result['metrics']['structured_output_validity'] is None
    assert result['metrics']['api_calls'] == 1
    assert 'sensitive-provider-body' not in json.dumps(result)


def test_missing_credentials_not_run_and_no_mock_fallback(tmp_path,monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    def forbidden(*args):
        pytest.fail('Missing credentials must not issue a request')
    monkeypatch.setattr('marketing_team.providers.post',forbidden)
    output=tmp_path/'no-live'
    assert main(['--provider','live','--split','dev','--limit','40','--output',str(output)]) == 2
    result=json.loads((output/'results.json').read_text())
    assert result['metadata']['selected_cases'] == 3
    assert result['metadata']['run_status'] == 'not_run_missing_credentials'
    assert result['metrics']['attempted_cases'] == 0 and result['metrics']['api_calls'] == 0
    assert result['metrics']['requirement_macro_f1'] is None
    assert all(row['score'] is None for row in result['cases'])
    assert 'not scored' in (output/'report.md').read_text()


def test_cli_live_case_and_api_limits_enforced(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','test-only-credential')
    calls=[]
    def fake_post(*args):
        calls.append(True)
        return envelope(analysis().model_dump_json())
    monkeypatch.setattr('marketing_team.providers.post',fake_post)
    output=tmp_path/'bounded'
    code=main(['--provider','live','--split','dev','--limit','28','--max-live-cases','2',
               '--max-api-calls','1','--output',str(output)])
    result=json.loads((output/'results.json').read_text())
    assert code == 1 and len(calls) == 1
    assert result['metadata']['selected_cases'] == 2
    assert result['metadata']['run_status'] == 'partial_api_budget'
    assert 'test-only-credential' not in (output/'results.json').read_text()


@pytest.mark.parametrize('kwargs', [{'max_api_calls':-1},{'max_api_calls':True},{'max_api_calls':1.5},
                                  {'max_completion_tokens':0},{'max_completion_tokens':True}])
def test_invalid_call_limits_rejected(kwargs):
    with pytest.raises(ValueError):
        LiveProvider(**kwargs)


def test_json_csv_markdown_and_input_privacy(tmp_path,cases):
    case=cases[0].model_copy(update={'query':'Viết caption. API key: sk-privateexample12345678'})
    result=run_evaluation([case],MockProvider(),prompt_text('current'),
                          {'split':'dev','prompt_sha256':'test','dataset_sha256':'test'})
    write_results(result,tmp_path)
    assert all((tmp_path/name).is_file() for name in ['results.json','report.md','cases.csv'])
    assert 'sk-privateexample' not in (tmp_path/'results.json').read_text()
    assert 'not evidence of LLM intelligence' in (tmp_path/'report.md').read_text()


def test_mock_prompt_independence_is_not_a_claim_of_prompt_improvement(cases):
    before=run_evaluation(cases[:2],MockProvider(),prompt_text('baseline'))
    after=run_evaluation(cases[:2],MockProvider(),prompt_text('current'))
    assert [row['analysis'] for row in before['cases']] == [row['analysis'] for row in after['cases']]
    assert before['metrics']['requirement_macro_f1'] == after['metrics']['requirement_macro_f1']
    assert prompt_text('baseline') != prompt_text('current')
    assert all(case.query not in prompt_text('current') for case in cases)


def test_frozen_dataset_and_prompt_manifest():
    root = Path(__file__).resolve().parents[1] / 'evaluation'
    manifest = json.loads((root / 'manifest.json').read_text())
    raw = (root / 'dataset.vi.json').read_bytes()
    held_out = [case for case in json.loads(raw)['cases'] if case['split'] == 'held_out']
    assert hashlib.sha256(raw).hexdigest() == manifest['dataset_sha256']
    assert hashlib.sha256(json.dumps(held_out, ensure_ascii=False, sort_keys=True).encode()).hexdigest() == manifest['held_out_sha256']
    assert hashlib.sha256(prompt_text('current').encode()).hexdigest() == manifest['prompt_sha256']
    assert hashlib.sha256(prompt_text('baseline').encode()).hexdigest() == manifest['baseline_prompt_sha256']
    assert (root / 'prompts/coordinator_v041.txt').read_text().strip() == prompt_text('current')
