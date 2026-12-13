import json
from types import SimpleNamespace

from evaluation.live.provider import ExperimentProvider
from evaluation.live.runner import execute_case
from evaluation.system.fixtures import SystemFixtureProvider
from scripts.task_c_fixed import DATA, CONFIGS, ExperimentBudget, RunSettings, load


def test_matched_inputs_and_local_only_search():
    _, original = load('system')
    original = {c.id: c for c in original}
    _, cases = load('system', DATA / 'cases.vi.json')
    assert len(cases) == 6
    for case in cases:
        base = original[case.id]
        assert case.user_input == base.user_input and case.history == base.history
        assert case.context.budget_vnd == base.context.budget_vnd
        assert case.context.evidence and not case.resource_limits
        assert 'Nguồn mô phỏng' in case.context.constraints[-1]
        assert all('giả lập' in row['snippet'] for row in case.context.evidence.values())
        if case.id == 'SYS09':
            assert '20 đơn buổi sáng' in case.context.evidence['E1']['snippet']
            assert '150.000 đồng' in case.context.evidence['E2']['snippet']
        assert not {'id', 'fixture', 'expected', 'rubric', 'split'} & case.runtime_input().keys()
        provider = SimpleNamespace(controller=SimpleNamespace(deadlines=lambda: None),
                                   settings=SimpleNamespace(allow_external_search=False),
                                   local_evidence=case.context.evidence)
        rows = ExperimentProvider.search_limited(provider, 'coffee', 3)
        assert [r['snippet'] for r in rows] == [r['snippet'] for r in case.context.evidence.values()]


def test_all_three_configurations_receive_fixed_evidence_without_mutating_it():
    budget = ExperimentBudget.model_validate_json((DATA / 'budget.json').read_bytes())
    settings = RunSettings(suite='system', provider='mock', model='offline-script',
                           configurations=CONFIGS, per_case_requests=8, per_case_logical_calls=6)
    _, cases = load('system', DATA / 'cases.vi.json')
    for case in cases:
        before = json.dumps(case.runtime_input(), sort_keys=True)
        for config in CONFIGS:
            provider = SystemFixtureProvider(case)
            observed = []
            original = provider.structured

            def capture(instructions, payload, schema):
                observed.append(json.dumps(payload, ensure_ascii=False, default=str))
                return original(instructions, payload, schema)

            provider.structured = capture
            execute_case(case, config, settings, budget, provider)
            for row in case.context.evidence.values():
                assert any(row['snippet'] in body for body in observed), (case.id, config)
            assert json.dumps(case.runtime_input(), sort_keys=True) == before
