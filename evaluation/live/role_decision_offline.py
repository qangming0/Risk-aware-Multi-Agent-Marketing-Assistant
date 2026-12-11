"""Explicit synthetic development transport. Never used by live execution.

Projects authored software fixtures, NOT rejected historical AgentResults. Results
exercise production request construction/guards and are not new model evidence.
"""
import copy
import json

from marketing_team.models import AgentResult, Analysis
from marketing_team.decisions import (StrategyDecisionV1, RiskDecisionV1, CreativeDecisionV1,
    CreativeBriefV1, ActionV1, ResearchSupportV1)
from evaluation.system.fixtures import SystemFixtureProvider


def second_revision_fixture(role, user, decision):
    """Authored over-cap first revision, allowing the existing second revision."""
    if role == 'strategy' and len(user.get('revision_context', [])) == 1:
        decision.plan.options[0].costs[0].amount_vnd = 5500000
    return decision


def project_fixture(result, role):
    """Explicit software-fixture projection; no call from a production path."""
    AgentResult.model_validate(result.model_dump())
    action = {'COMPLETED':'DELIVER', 'PARTIAL':'PARTIAL', 'NEED_INFORMATION':'ASK_USER',
              'NEED_SUPPORT':'SUPPORT'}
    common = dict(risks=result.risks, material_risk=result.material_risk)
    if role == 'strategy':
        report = result.strategy
        support = report.support[0] if report.support else None
        return StrategyDecisionV1(**common, intent='RESEARCH_SUPPORT' if support else action[result.status.value],
            message='' if support else result.feedback, handoff=result.text or 'OFFLINE support fixture',
            research_support=ResearchSupportV1(target='research', objective=support.objective,
                reason=support.justification, required_information=support.missing_information,
                affected_decision=support.affected_decision, expected_output=support.expected_output) if support else None,
            **report.model_dump(exclude={'support'}))
    if role == 'risk_cost':
        report = result.review
        return RiskDecisionV1(**common, handoff=result.text or 'OFFLINE review fixture',
            incomplete_action=ActionV1(kind=action[result.status.value],message=result.feedback)
                if report.verdict=='INSUFFICIENT_INFORMATION' else None,
            new_cost_items=result.costs, **report.model_dump(exclude={'proposal_id','costs'}))
    report = result.creative
    return CreativeDecisionV1(**common, action=ActionV1(kind=action[result.status.value],message=result.feedback),
        plan=CreativeBriefV1(**report.plan.model_dump(exclude={'strategy_id','review_id'})), costs=result.costs,
        **report.model_dump(exclude={'plan'}))


class SyntheticTransport:
    """HTTP stub, retaining exact production request objects for byte measurements."""
    def __init__(self, case, *, interface='role-decision-v1', dependency=False, transform=None,
                 inject_repair=False, repair_role=None):
        self.fixture=SystemFixtureProvider(case)
        self.interface=interface; self.dependency=dependency; self.transform=transform
        self.inject_repair=inject_repair; self.did_repair=False
        self.repair_role=repair_role
        self.requests=[];self.outputs=[];self.roles=[]

    def __call__(self, url, key, request):
        from marketing_team.models import Box, Need
        from evaluation.system.models import SingleDecision
        self.requests.append(copy.deepcopy(request))
        name=request['response_format']['json_schema']['name']
        user=json.loads(request['messages'][1]['content'])
        role={'StrategyDecisionV1':'strategy','RiskDecisionV1':'risk_cost',
              'CreativeDecisionV1':'creative'}.get(name)
        original=self.fixture.structured('',user,{'Analysis':Analysis,'SingleDecision':SingleDecision}.get(name,AgentResult))
        if name=='Analysis' and self.dependency:
            for task in original.boxes:
                if task.box==Box.STRATEGY:
                    task.necessity=Need.RECOMMENDED;task.objective='Chọn thông điệp';task.reason='OFFLINE dependency fixture'
                if task.box==Box.CONTENT:task.dependencies=[Box.STRATEGY]
        output=project_fixture(original,role) if role else original
        if self.transform:output=self.transform(role,user,output)
        data=output.model_dump(mode='json')
        from marketing_team.models import AGENTS
        effective_role=role or (AGENTS[Box(user['tasks'][0]['box'])] if user.get('tasks') else None)
        if (effective_role and self.inject_repair and not self.did_repair and
                (self.repair_role is None or self.repair_role==effective_role)):
            # Schema-only synthetic error. Do not change any substantive decision.
            data.pop('material_risk');self.did_repair=True
        self.outputs.append(copy.deepcopy(data));self.roles.append(role or name)
        return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(data,ensure_ascii=False)}}]}
