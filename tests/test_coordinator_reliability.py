"""Replay real, sanitized public outputs; HTTP stubs and fake clocks only."""
import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from marketing_team.agents import ANALYZE, mock_analysis
from marketing_team.models import Analysis, Box, Need
from marketing_team.providers import (
    ANALYSIS_BOX_REPAIR, ProviderError, strict_schema, validation_diagnostic,
)
from evaluation.live.cases import execute_specialist, load
from evaluation.live.models import ExperimentBudget
from evaluation.live.provider import ExperimentProvider
from evaluation.live.quota import QuotaStop
from evaluation.live.security import source_identity
from evaluation.hash_utils import sha256_text_file
from test_live_infrastructure import controller, settings, response, transport_guard

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/fixtures/coordinator/groq-smoke-02-missing-boxes.json'
FAILED = json.loads(FIXTURE.read_text())


def approved(**changes):
    b = ExperimentBudget.model_validate_json(
        (ROOT / 'evaluation/live/proposed-smoke-budget.json').read_text())
    return b.model_copy(update=changes)


def valid():
    return mock_analysis('Viết caption', []).model_dump(mode='json')


def stub(monkeypatch, replies):
    sent = []
    items = iter(replies)
    def post(url, key, payload):
        sent.append(copy.deepcopy(payload))
        return next(items)
    monkeypatch.setattr('marketing_team.providers.post', post)
    return sent


@pytest.mark.parametrize('item', FAILED, ids=['direct-only', 'content-only'])
def test_real_failed_output_still_rejected(item):
    with pytest.raises(ValidationError) as error:
        Analysis.model_validate(item['response'], context={'llm': True})
    e = error.value.errors(include_input=False, include_context=False)[0]
    assert e['loc'] == ()
    assert e['msg'] == 'Value error, Expected exactly eight unique boxes'
    assert len(item['response']['boxes']) == 1


def test_fixtures_match_sanitized_historical_public_outputs():
    from evaluation.live.security import digest, sanitize
    rows = [json.loads(line) for line in
            (ROOT / FAILED[0]['source']).read_text().splitlines()]
    for item, row in zip(FAILED, rows, strict=True):
        assert item['response'] == sanitize(json.loads(row['raw_content']))
        assert item['source_raw_content_sha256'] == digest(row['raw_content'].encode())


@pytest.mark.parametrize('dependency', ['clarification', 'direct_response', 'research'])
def test_repair_identifies_invalid_upstream_work(dependency):
    data = valid()
    research = next(box for box in data['boxes'] if box['box'] == 'research')
    research['dependencies'] = [dependency]
    with pytest.raises(ValidationError) as invalid:
        Analysis.model_validate(data, context={'llm': True})
    diagnostic = validation_diagnostic(invalid.value, strict_schema(Analysis))
    error = diagnostic['errors'][0]
    assert error['constraint'] == 'specialist_dependency'
    assert 'clarification' in error['repair_instruction']
    assert 'direct_response' in error['repair_instruction']
    assert error['path'] == ['boxes', data['boxes'].index(research)]


@pytest.mark.parametrize('mutation', ['missing', 'duplicate', 'extra'])
def test_box_identity_contract_unchanged(mutation):
    data = valid()
    if mutation == 'missing':
        data['boxes'].pop()
    elif mutation == 'duplicate':
        # Eight different objects can still repeat an identity: uniqueItems is insufficient.
        data['boxes'][-1]['box'] = data['boxes'][0]['box']
    else:
        data['boxes'].append(copy.deepcopy(data['boxes'][0]))
    with pytest.raises(ValidationError, match='Expected exactly eight unique boxes'):
        Analysis.model_validate(data, context={'llm': True})


def test_valid_eight_box_response_and_inactive_values_accepted():
    a = Analysis.model_validate(valid(), context={'llm': True})
    assert len(a.boxes) == len({r.box for r in a.boxes}) == 8
    assert {r.box for r in a.boxes} == set(Box)
    inactive = [r for r in a.boxes if r.necessity == Need.NOT_NEEDED]
    assert inactive and all(r.origin == 'NONE' and not r.dependencies for r in inactive)


def test_wire_length_and_contract_guidance_preserved_without_changing_canonical_schema():
    canonical = Analysis.model_json_schema()
    wire = strict_schema(Analysis)
    boxes = wire['properties']['boxes']
    assert boxes['minItems'] == boxes['maxItems'] == 8
    assert boxes['items'] == canonical['properties']['boxes']['items']
    assert wire['$defs']['Box']['enum'] == [b.value for b in Box]
    assert 'NOT_NEEDED' in boxes['description']
    assert all(b.value in boxes['description'] for b in Box)
    assert 'uniqueItems' not in boxes and 'contains' not in boxes
    assert 'minItems' not in Analysis.model_json_schema()['properties']['boxes']


@pytest.mark.parametrize('item', FAILED, ids=['direct-only', 'content-only'])
def test_repair_diagnostic_identifies_real_violation_without_sensitive_values(item):
    data = copy.deepcopy(item['response'])
    secret = 'gsk_private_test_credential_123456789'
    data['goal'] = secret + ' private customer record'
    with pytest.raises(ValidationError) as e:
        Analysis.model_validate(data, context={'llm': True})
    diagnostic = validation_diagnostic(e.value, strict_schema(Analysis))
    error = diagnostic['errors'][0]
    assert error['constraint'] == 'eight_unique_boxes'
    assert error['repair_instruction'] == ANALYSIS_BOX_REPAIR
    assert 'NOT_NEEDED' in error['repair_instruction']
    assert all(b.value in error['repair_instruction'] for b in Box)
    serialized = json.dumps(diagnostic)
    assert secret not in serialized and 'private customer record' not in serialized
    assert item['response']['goal'] not in serialized


def test_other_validation_messages_are_never_reflected():
    data = valid()
    data['boxes'][0]['reason'] = ''
    data['boxes'][0]['necessity'] = 'REQUIRED'
    data['boxes'][0]['objective'] = 'private customer record'
    with pytest.raises(ValidationError) as e:
        Analysis.model_validate(data, context={'llm': True})
    diagnostic = validation_diagnostic(e.value, strict_schema(Analysis))
    assert all('repair_instruction' not in error for error in diagnostic['errors'])
    assert 'private customer record' not in json.dumps(diagnostic)


def test_production_frozen_prompt_wire_and_repair_with_approved_resources(tmp_path, monkeypatch):
    b = approved()
    c, clock = controller(tmp_path, b)
    sent = stub(monkeypatch, [response(json.dumps(FAILED[0]['response'])),
                              response(json.dumps(valid()))])
    path, cases = load('coordinator')
    case = next(x for x in cases if x.id == 'dev-01')
    result = execute_specialist(case, ExperimentProvider(settings(), c), b)
    assert result['outcome'] == 'VALID_ANALYSIS'
    assert sent[0]['messages'][0]['content'].startswith(ANALYZE + ' Return only a JSON object')
    assert sent[1]['messages'][:2] == sent[0]['messages']
    repair = sent[1]['messages'][2]['content']
    assert ANALYSIS_BOX_REPAIR in repair
    assert FAILED[0]['response']['goal'] not in repair
    for payload in sent:
        wire = payload['response_format']['json_schema']['schema']
        assert wire['properties']['boxes']['minItems'] == wire['properties']['boxes']['maxItems'] == 8
        assert payload['max_completion_tokens'] == b.max_completion_tokens
        assert len(json.dumps(payload, ensure_ascii=False).encode()) + 512 <= b.max_input_tokens_per_request
    rows = c.ledger.rows(c.exp)
    assert len(rows) == 2 and [r['repair'] for r in rows] == [0, 1]
    assert [r['reserved_tokens'] for r in rows] == [20000, 20000]
    assert c.ledger.experiment(c.exp)['logical'] == 1
    assert sum(clock.waits) == 65
    assert json.loads(rows[0]['validation'])['errors'][0]['constraint'] == 'eight_unique_boxes'
    # Existing source identity records the changed transport implementation, not a new prompt.
    identity = source_identity(path, settings(), b, [case])
    assert identity['source_sha256']['marketing_team/providers.py'] == sha256_text_file(
        ROOT / 'marketing_team/providers.py')
    assert ANALYZE.strip() == (ROOT / 'evaluation/prompts/coordinator_v041.txt').read_text().strip()


def test_two_real_invalid_replies_terminate_without_third_request(tmp_path, monkeypatch):
    b = approved()
    c, _ = controller(tmp_path, b)
    sent = stub(monkeypatch, [response(json.dumps(item['response'])) for item in FAILED])
    with pytest.raises(ProviderError) as e:
        ExperimentProvider(settings(), c).structured(ANALYZE, {}, Analysis)
    assert e.value.category == 'structured_output'
    assert len(sent) == len(c.ledger.rows(c.exp)) == 2
    assert [len(item['response']['boxes']) for item in FAILED] == [1, 1]


@pytest.mark.parametrize('caps', [dict(max_requests=1), dict(max_repairs=0)])
def test_new_feedback_does_not_bypass_physical_or_repair_caps(tmp_path, monkeypatch, caps):
    b = approved(**caps)
    c, _ = controller(tmp_path, b)
    sent = stub(monkeypatch, [response(json.dumps(FAILED[0]['response']))])
    with pytest.raises(ProviderError):
        ExperimentProvider(settings(), c).structured(ANALYZE, {}, Analysis)
    assert len(sent) == len(c.ledger.rows(c.exp)) == 1


def test_repair_larger_input_is_checked_before_transport(tmp_path, monkeypatch):
    b = approved()
    first_dir = tmp_path / 'measure'
    first_dir.mkdir()
    c, _ = controller(first_dir, b)
    sent = stub(monkeypatch, [response(json.dumps(FAILED[0]['response'])), response(json.dumps(valid()))])
    ExperimentProvider(settings(), c).structured(ANALYZE, {}, Analysis)
    bounds = [len(json.dumps(payload, ensure_ascii=False).encode()) + 512 for payload in sent]
    assert bounds[1] > bounds[0]
    second_dir = tmp_path / 'bound'
    second_dir.mkdir()
    b = approved(max_input_tokens_per_request=bounds[0])
    c, _ = controller(second_dir, b)
    sent = stub(monkeypatch, [response(json.dumps(FAILED[0]['response']))])
    with pytest.raises(QuotaStop, match='input estimate'):
        ExperimentProvider(settings(), c).structured(ANALYZE, {}, Analysis)
    assert len(sent) == len(c.ledger.rows(c.exp)) == 1


def test_unknown_usage_keeps_full_reservation_and_blocks_underfunded_repair(tmp_path, monkeypatch):
    b = approved(max_total_tokens=20000)
    c, _ = controller(tmp_path, b)
    sent = stub(monkeypatch, [response(json.dumps(FAILED[0]['response']), usage=False)])
    with pytest.raises(QuotaStop, match='total token budget'):
        ExperimentProvider(settings(), c).structured(ANALYZE, {}, Analysis)
    assert len(sent) == 1
    assert c.ledger.rows(c.exp)[0]['charge_tokens'] == 20000
