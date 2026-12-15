"""Keep draft qualifications in both delivered answers and failed-review fallback."""
import pytest
from pathlib import Path

from evaluation.system.fixtures import SystemFixtureProvider
from evaluation.system.models import SystemEvaluationConfig
from evaluation.system.runner import evaluate, load_cases
from marketing_team.models import Analysis, Box, Need
from marketing_team.providers import ProviderError


@pytest.mark.parametrize('failed_review', [False, True])
def test_creative_uncertainty_survives_system_finalization(failed_review):
    case = next(c for c in load_cases(Path(__file__).resolve().parents[1] / 'evaluation/system/cases.vi.json') if c.id == 'SYS02')
    unknown = 'Tên quán chưa được cung cấp'
    limitation = 'Bản nháp cần bổ sung tên quán trước khi sử dụng'

    class Script(SystemFixtureProvider):
        def structured(self, instructions, payload, schema):
            tasks = {t['box'] for t in payload.get('tasks', [])}
            if 'risk' in tasks:
                raise ProviderError('Offline failed review', category='semantic_validation')
            result = super().structured(instructions, payload, schema)
            if schema is Analysis and failed_review:
                risk = next(r for r in result.boxes if r.box == Box.RISK)
                risk.necessity = Need.REQUIRED
                risk.objective = 'Rà soát bản nháp caption'
                risk.reason = 'Authored failed-review regression'
                risk.dependencies = [Box.CONTENT]
                risk.affects_conclusion = True
            if 'content' in tasks:
                result.creative.unknowns = [unknown]
                result.creative.limitations = [limitation]
            return result

    result, _ = evaluate(case, SystemEvaluationConfig(architecture='agentic'), provider=Script(case))
    assert result.answer.outcome == ('PARTIAL' if failed_review else 'COMPLETE')
    assert unknown in result.answer.text and limitation in result.answer.text
    assert unknown in result.answer.unknowns
    assert limitation in result.answer.limitations
    assert not any(e['kind'] == 'TOOL_CALL' for e in result.events)
