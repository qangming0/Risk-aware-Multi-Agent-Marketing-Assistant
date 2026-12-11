"""Offline wire-schema and safe diagnostic regression; no provider acceptance claims."""
import io
import json
from pathlib import Path
import urllib.error

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from evaluation.live.cases import load, execute_specialist
from evaluation.live.models import ExperimentBudget
from evaluation.live.provider import ExperimentProvider
from evaluation.live.quota import QuotaStop
from evaluation.live.runner import run
from evaluation.live.schemas import inventory
from evaluation.live.security import digest
from marketing_team.models import Analysis, AgentResult, ResearchPlan, ResearchReport
from marketing_team.providers import post as real_post, safe_schema_error_details, groq_specialist_schema, ProviderError
from marketing_team.research_fixtures import mock_research
from test_live_infrastructure import controller, settings, Clock, transport_guard

ROOT = Path(__file__).resolve().parents[1]


def specialist_budget():
    return ExperimentBudget.model_validate_json(
        (ROOT / 'evaluation/live/proposed-specialist-budget.json').read_text())


@pytest.mark.parametrize('name', list(inventory()))
def test_all_wire_schemas_are_valid_closed_required_and_local_refs(name):
    schema = inventory()[name]['schema']
    Draft202012Validator.check_schema(schema)
    def visit(node):
        if isinstance(node, dict):
            assert 'default' not in node
            if node.get('type') == 'object':
                assert node.get('additionalProperties') is False
                assert set(node.get('required', [])) == set(node['properties'])
            if '$ref' in node:
                assert node['$ref'].startswith('#/$defs/')
                assert node['$ref'].split('/')[-1] in schema['$defs']
            for child in node.values():
                visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)
    visit(schema)


@pytest.mark.parametrize('code,message,kind', [
    ('json_validate_failed', 'Failed to generate JSON', 'constrained_generation_failure'),
    ('invalid_json_schema', 'Invalid schema: maxLength', 'schema_request_rejection'),
    ('invalid_request_error', 'unsupported keyword maxLength', 'schema_request_rejection'),
    ('', 'response_format schema error', 'schema_or_generation_unknown'),
    ('gsk_private_error_code_123', 'response_format error private user record', 'schema_or_generation_unknown'),
])
def test_schema_error_details_do_not_invent_or_reflect_error_body(code, message, kind):
    details = safe_schema_error_details(code, message.lower())
    assert details['schema_failure_kind'] == kind
    serialized = json.dumps(details)
    assert 'gsk_private' not in serialized and 'private user record' not in serialized
    if 'maxLength' in message:
        assert details['schema_keywords_mentioned'] == ['maxLength']
    if not code:
        assert 'provider_error_code' not in details
    elif code.startswith('gsk_'):
        assert details['provider_error_code'] == 'other'


@pytest.mark.parametrize('code,kind', [
    ('json_validate_failed', 'constrained_generation_failure'),
    ('invalid_json_schema', 'schema_request_rejection'),
])
def test_actual_transport_diagnostics_survive_immutable_case_artifacts(tmp_path, monkeypatch, code, kind):
    requests = []
    private = 'gsk_PRIVATE_test_123456789 customer@example.com private-reasoning'
    def fail(request, timeout):
        requests.append(request)
        raise urllib.error.HTTPError(request.full_url, 400, 'Private upstream reason', {},
            io.BytesIO(json.dumps({'error': {'code': code, 'message': 'schema maxLength ' + private,
                                            'failed_generation': private}}).encode()))
    monkeypatch.setattr('urllib.request.urlopen', fail)
    monkeypatch.setattr('marketing_team.providers.post', real_post)
    path, cases = load('research')
    case = next(c for c in cases if c.id == 'LR02')
    b = specialist_budget()
    s = settings('research')
    clock = Clock()
    output = tmp_path / 'experiment'
    result = run([case], s, b, path, output, tmp_path / 'usage.sqlite3',
        opt_in=True, approval_sha=digest(b.model_dump(mode='json')),
        authorization_id='OFFLINE_DIAGNOSTIC_STUB', clock=clock.read, sleep=clock.sleep)
    assert result['completed_units'] == 0
    assert len(requests) == 1
    row = json.loads(next((output / 'units').glob('*.json')).read_text())
    diagnostic = row['provider_diagnostics'][0]
    assert diagnostic['schema'] == 'ResearchPlan'
    assert diagnostic['schema_sha256'] == inventory()['ResearchPlan']['wire_sha256']
    assert diagnostic['http_status'] == 400
    assert diagnostic['request_stage'] == 'initial'
    assert diagnostic['provider_error_code'] == code
    assert diagnostic['schema_failure_kind'] == kind
    assert row['execution_usage']['conservative_charge_tokens'] == 20000
    assert row['execution_usage']['repair_attempts'] == 0
    assert row['execution_usage']['logical_calls'] == 1
    exported = (output / 'cases.jsonl').read_text()
    assert json.loads(exported)['provider_diagnostics'] == row['provider_diagnostics']
    assert private not in exported and 'Private upstream reason' not in exported
    assert 'failed_generation' not in exported


@pytest.mark.parametrize('agent,case_id', [('strategy', 'LS02'), ('risk_cost', 'LK01'), ('creative', 'LV02')])
def test_actual_specialist_adaptation_fits_existing_guard_and_keeps_strict_mode(tmp_path, monkeypatch, agent, case_id):
    b = specialist_budget()
    c, _ = controller(tmp_path, b)
    p = ExperimentProvider(settings(agent), c)
    sent = []
    def reject(url, key, payload):
        sent.append(payload)
        raise ProviderError('Offline provider rejection', category='schema')
    monkeypatch.setattr('marketing_team.providers.post', reject)
    _, cases = load(agent)
    case = next(x for x in cases if x.id == case_id)
    try:
        execute_specialist(case, p, b)
    except ProviderError:
        pass
    assert len(sent) == len(c.ledger.rows(c.exp)) == 1
    request = sent[0]
    assert request['response_format']['type'] == 'json_schema'
    assert request['response_format']['json_schema']['strict'] is True
    assert len(json.dumps(request, ensure_ascii=False).encode()) + 512 <= 16000
    field = {'strategy':'strategy', 'risk_cost':'review', 'creative':'creative'}[agent]
    wire = request['response_format']['json_schema']['schema']
    Draft202012Validator.check_schema(wire)
    assert set(wire['properties']) == set(AgentResult.model_fields)
    assert set(wire['required']) == set(AgentResult.model_fields)
    for name in ('research','strategy','review','creative'):
        if name != field:
            assert wire['properties'][name] == {'type':'null'}
    assert c.ledger.rows(c.exp)[0]['charge_tokens'] == 20000


@pytest.mark.parametrize('tasks', [[], [{'box':'invalid'}], [{'box':'strategy'}, {'box':'content'}]])
def test_adaptation_requires_unambiguous_schema_owned_role(tasks):
    assert groq_specialist_schema(AgentResult, {'tasks':tasks}) is None
    assert groq_specialist_schema(Analysis, {'tasks':[{'box':'strategy'}]}) is None


def test_repair_uses_same_adapted_strict_schema_and_remains_bounded(tmp_path, monkeypatch):
    from test_live_infrastructure import response
    c, _ = controller(tmp_path, specialist_budget())
    requests = []
    def invalid(url, key, payload):
        import copy
        requests.append(copy.deepcopy(payload))
        return response('invalid JSON')
    monkeypatch.setattr('marketing_team.providers.post', invalid)
    with pytest.raises(ProviderError, match='after one repair'):
        ExperimentProvider(settings('strategy'), c).structured(
            'Fixture instructions', {'tasks':[{'box':'strategy'}]}, AgentResult)
    assert len(requests) == len(c.ledger.rows(c.exp)) == 2
    assert requests[0]['response_format'] == requests[1]['response_format']
    assert len(requests[1]['messages']) == 3
    assert all(len(json.dumps(r, ensure_ascii=False).encode())+512 <= 16000 for r in requests)


def test_research_semantic_constraints_and_evidence_grounding_remain_required():
    from marketing_team.research import validate_references
    plan = mock_research({'goal': 'Research local evidence',
                          'tasks': [{'objective': 'Research local evidence'}]}, ResearchPlan)
    wire = inventory()['ResearchPlan']['schema']
    data = plan.model_dump(mode='json')
    data['needs'].append(dict(data['needs'][0]))
    Draft202012Validator(wire).validate(data)  # Semantic identity is deliberately local.
    with pytest.raises(ValidationError, match='unique existing information needs'):
        ResearchPlan.model_validate(data, context={'llm': True})
    with pytest.raises(ValidationError, match='unresolved gaps'):
        ResearchReport(objective='Research', completion='COMPLETE', confidence='LOW',
            additional_research_justified=False, downstream_may_proceed=True, handoff='Result',
            unknowns=['unverified'])
    report = ResearchReport(objective='Research', completion='PARTIAL', confidence='LOW',
        additional_research_justified=False, downstream_may_proceed=False, handoff='Needs evidence',
        limitations=['No sources'])
    with pytest.raises(ValueError, match='Assess each selected evidence ID'):
        validate_references(report, plan, {'E1': object()})


def test_coordinator_wire_fix_hash_unchanged():
    assert inventory()['Analysis']['wire_sha256'] == '058589052963c77d79f361eec1524eaea54b03f08b46c8bf709d459b7aeebd54'


