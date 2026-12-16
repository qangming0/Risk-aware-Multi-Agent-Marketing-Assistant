import json
import pytest
from scripts.task_c_agreement import agreement, DIMENSIONS
from scripts.task_c_experiments import summarize


def annotation(path, reviewer, values):
    rows = [{'output_id': str(i), 'reviewer': reviewer,
             'ratings': {d: v if d == 'decision_quality' else None for d in DIMENSIONS},
             'notes': 'Synthetic test fixture; other dimensions not evaluated.'} for i, v in enumerate(values)]
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')


def test_agreement_excludes_missing_and_keeps_disagreements(tmp_path):
    a, b = tmp_path / 'a.jsonl', tmp_path / 'b.jsonl'
    annotation(a, 'A', [2, 0, None])
    annotation(b, 'B', [2, 2, None])
    result = agreement(a, b)
    assert result['dimensions']['decision_quality'] == {
        'paired_n': 2, 'missing_pairs': 1, 'exact_agreement': .5, 'mean_absolute_difference': 1.0}
    assert result['dimensions']['factual_grounding']['exact_agreement'] is None
    assert len(result['disagreements']) == 1


def test_rejects_same_reviewer_and_boolean_score(tmp_path):
    a, b = tmp_path / 'a.jsonl', tmp_path / 'b.jsonl'
    annotation(a, 'A', [2])
    annotation(b, 'A', [2])
    with pytest.raises(ValueError, match='different identities'):
        agreement(a, b)
    annotation(b, 'B', [True])
    with pytest.raises(ValueError, match='Scores'):
        agreement(a, b)


def test_current_review_matches_only_shared_cases(tmp_path):
    from scripts.task_c_human_summary import summarize as summarize_humans
    key = {str(i): ('case', cfg) for i, cfg in enumerate(('single', 'static', 'agentic'))}
    a, b = tmp_path / 'a.jsonl', tmp_path / 'b.jsonl'
    annotation(a, 'Reviewer1', [0, 1, 2])
    annotation(b, 'Reviewer2', [1, None])
    assert summarize_humans([a], key)['agreement'] is None
    result = summarize_humans([a, b], key)
    assert result['sheets'][0]['dimensions']['decision_quality']['matched_means']['single'] == 0
    assert result['sheets'][1]['dimensions']['decision_quality']['matched_cases'] == []
    assert result['agreement']['dimensions']['decision_quality']['paired_n'] == 1
    assert result['paired_scores'] == 1 and result['equal_pairs'] == 0
    assert result['both_reviewers']['decision_quality']['matched_cases'] == []
    annotation(b, 'Reviewer2', [1, 1, 2])
    paired = summarize_humans([a, b], key)
    assert paired['equal_pairs'] == 2
    assert paired['both_reviewers']['decision_quality']['means']['single'] == 0.5
    assert paired['score_counts'] == {'0': 1, '1': 3, '2': 2, 'NA': 60}
    assert 'Reviewer1' not in json.dumps(result)
    with pytest.raises(ValueError, match='Unknown IDs'):
        summarize_humans([a], {})
    annotation(a, 'AI-Codex', [1])
    with pytest.raises(ValueError, match='AI reviews'):
        summarize_humans([a], key)


def test_form_escapes_untrusted_model_text():
    from scripts.task_c_review_server import page
    assert '</script><script>attack' not in page([{'answer': '</script><script>attack'}])


def test_summary_keeps_partial_and_unknown_semantics(tmp_path):
    run = tmp_path / 'matched-single'
    run.mkdir()
    (run / 'metrics.json').write_text(json.dumps({'cases': 2, 'fixture_expectations_passed': 2,
        'outcomes': {'COMPLETE': 1, 'PARTIAL': 1, 'WAITING': 0, 'BLOCKED': 0}, 'real_api_calls': 0}))
    (run / 'run_config.json').write_text(json.dumps({'provider': 'offline-system-script'}))
    telemetry = {'logical_llm_invocations': 2, 'delegations': 0, 'support_reroutes': 0,
                 'revisions': 0, 'duration_ms': 10}
    (run / 'cases.jsonl').write_text((json.dumps({'telemetry': telemetry}) + '\n') * 2)
    row = summarize(tmp_path)[0]
    assert row['PARTIAL'] == 1 and row['logical_calls'] == 4
    assert row['semantic_quality'] is None and row['real_api_calls'] == 0
