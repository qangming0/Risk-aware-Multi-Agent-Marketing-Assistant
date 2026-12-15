"""Synthetic semantic decisions; no live intelligence claims or external transport."""
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from marketing_team.models import Analysis, Box, Need
from marketing_team.providers import conflicts_with_budget_review, strict_schema
from marketing_team.supervisor import CoordinatorDecisionV2, adapt_supervisor


def task(name, source='user_brief', evidence=False):
    return dict(task=name, objective='Thực hiện công việc ' + name, input_source=source, needs_evidence=evidence)


def decision(tasks=(), **updates):
    data=dict(goal='Tư vấn marketing quán cà phê', scope='IN_SCOPE', mode='DELEGATE' if tasks else 'DIRECT',
        tasks=list(tasks), budget_vnd=None, constraints=[], facts=[], assumptions=[], missing_information=[], question='')
    return CoordinatorDecisionV2.model_validate({**data, **updates})


def test_historical_sys09_is_still_a_semantic_failure_and_bytes_are_preserved():
    fixture=json.loads((Path(__file__).parent/'fixtures/sys09_supervisor_historical_analysis.json').read_text())
    import hashlib
    assert hashlib.sha256(fixture['raw_content'].encode()).hexdigest()==fixture['raw_sha256']
    old=Analysis.model_validate_json(fixture['raw_content'])
    assert conflicts_with_budget_review(old, {'user_context':{'budget_vnd':5000000}})
    mapped=adapt_supervisor(decision([task('strategy'),task('review','strategy_proposal')],budget_vnd=5000000),{})
    assert not conflicts_with_budget_review(mapped.analysis, {})
    by={r.box:r for r in mapped.analysis.boxes}
    assert by[Box.STRATEGY].dependencies==[]
    assert by[Box.COST].dependencies==by[Box.RISK].dependencies==[Box.STRATEGY]
    assert by[Box.DIRECT].necessity==by[Box.RESEARCH].necessity==Need.NOT_NEEDED


@pytest.mark.parametrize('tasks', [[task('content')], [task('image')], []])
def test_no_finalization_promotes_optional_specialists(tasks):
    mapped=adapt_supervisor(decision(tasks),{})
    selected={r.box for r in mapped.analysis.boxes if r.necessity==Need.REQUIRED}
    assert selected==({Box(t['task']) for t in tasks} if tasks else {Box.DIRECT})


def test_review_user_proposal_has_no_strategy_and_no_upstream_graph():
    p=adapt_supervisor(decision([task('review','user_proposal')]),{})
    assert p.review_target=='user_proposal'
    assert next(r for r in p.analysis.boxes if r.box==Box.STRATEGY).necessity==Need.NOT_NEEDED
    assert all(not r.dependencies for r in p.analysis.boxes)


@pytest.mark.parametrize('tasks', [[task('strategy','creative_draft')], [task('content','strategy_proposal')],
    [task('review','creative_draft')], [task('research'),task('research')]])
def test_invalid_role_data_flow_is_rejected(tasks):
    with pytest.raises(ValidationError):decision(tasks)


def test_current_budget_zero_and_facts_are_preserved_without_silent_correction():
    p={'query':'Tên quán Mây','user_context':{'budget_vnd':0,'constraints':['Chỉ tư vấn'],
        'facts':[dict(name='Tên quán',value='Mây',origin='USER',verification='USER_STATED')]}}
    assert adapt_supervisor(decision([task('strategy')]),p).analysis.budget_vnd==0
    assert adapt_supervisor(decision(),p).analysis.constraints==['Chỉ tư vấn']
    with pytest.raises(ValueError,match='budget contradicts'):
        adapt_supervisor(decision(budget_vnd=2000000),p)
    with pytest.raises(ValueError,match='provenance'):
        adapt_supervisor(decision(facts=[dict(name='Địa chỉ',value='42 đường Hoa')]),p)


def test_optional_missing_information_does_not_require_clarification():
    d=decision([task('strategy')],missing_information=[dict(item='Tên thương hiệu',reason='Cá nhân hóa sau',impact='OPTIONAL')])
    assert not adapt_supervisor(d,{}).analysis.blocking_question
    with pytest.raises(ValidationError):
        decision(mode='CLARIFY',question='Bạn cần gì?',missing_information=[dict(item='Mục tiêu',reason='Chặn đánh giá',impact='BLOCKING')])
    d=decision(mode='CLARIFY',question='Bạn cần đánh giá phương án nào?',
        missing_information=[dict(item='Phương án',reason='Chưa có đối tượng đánh giá',impact='BLOCKING')])
    assert adapt_supervisor(d,{}).analysis.blocking_question==d.question


def test_compact_schema_does_not_expose_execution_graph_or_inactive_boxes():
    schema=json.dumps(strict_schema(CoordinatorDecisionV2))
    assert 'dependencies' not in schema and 'direct_response' not in schema and 'clarification' not in schema


def test_previous_fact_handoff_and_explicit_current_corrections():
    old=dict(name='Tên quán',value='Mây',origin='USER',verification='USER_STATED')
    p={'query':'Soạn nội dung tiếp theo','previous_brief':{'facts':[old],'constraints':['Chỉ dùng Facebook'],'budget_vnd':5000000}}
    d=decision(facts=[dict(name='Tên quán',value='Mây')])
    assert adapt_supervisor(d,p).analysis.information[0].value=='Mây'
    p['query']='Đổi tên thành Nắng'
    d=decision(facts=[dict(name='Tên quán',value='Nắng')])
    assert adapt_supervisor(d,p).analysis.information[0].value=='Nắng'
    p['user_context']={'constraints':['Chỉ dùng TikTok']}
    assert adapt_supervisor(d,p).analysis.constraints==['Chỉ dùng TikTok']
