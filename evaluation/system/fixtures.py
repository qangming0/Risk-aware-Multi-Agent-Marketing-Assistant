"""Authored scripts provision the provider only; never injected into Agent prompts."""
from copy import deepcopy
from marketing_team.agents import mock_analysis
from marketing_team.models import Analysis, AgentResult, Box, Information, Need
from marketing_team.providers import MockProvider, ProviderError
from evaluation.research.fixtures import ScenarioProvider
from .models import SingleDecision, SystemAnswer


class SystemFixtureProvider(MockProvider):
    mode = 'live'  # Exercises live dispatch with local structured responses only.
    name = 'offline-system-script'

    def __init__(self, case):
        self.kind = case.fixture
        self.case_context = case.context
        self.calls = []
        self.research_provider = ScenarioProvider('irrelevant' if self.kind=='refinement' else
                                                  'handoff' if self.kind=='partial' else 'market', case.user_input)
        self.research_calls = 0

    def structured(self, instructions, payload, schema):
        self.calls.append((instructions, deepcopy(payload), schema.__name__))
        if self.kind == 'provider_failure':
            raise ProviderError('Synthetic offline failure', category='network')
        from marketing_team.supervisor import CoordinatorDecisionV2, mock_supervisor, MissingInformationV2
        if schema is CoordinatorDecisionV2:
            result = mock_supervisor(payload['query'],payload.get('history',[]))
            if self.kind == 'blocking':
                result.mode, result.tasks, result.question = 'CLARIFY', [], 'Quán ở khu vực nào?'
                result.missing_information = [MissingInformationV2(item='Khu vực',reason='Giới hạn đối thủ địa phương',impact='BLOCKING')]
            if self.kind == 'out_of_scope':
                result.scope, result.mode, result.tasks = 'OUT_OF_SCOPE', 'BLOCKED', []
            if self.case_context.budget_vnd is not None:
                result.budget_vnd = self.case_context.budget_vnd
            return result
        if schema is SingleDecision:
            a = SystemAnswer(outcome='COMPLETE', text='DEMO: tư vấn có điều kiện; chưa có dữ liệu kinh doanh thực.',
                             assumptions=['Fixture, chưa xác minh hiệu quả.'])
            if self.kind=='blocking':
                a.outcome, a.text = 'WAITING', 'Quán ở khu vực nào?'
            elif self.kind=='out_of_scope':
                a.outcome, a.text = 'BLOCKED', 'Ngoài phạm vi tư vấn quán cà phê.'
            elif self.kind in ('partial','unknown','conflict'):
                a.outcome='PARTIAL';a.unknowns=['Chưa đủ dữ liệu xác minh.']
            from marketing_team.models import Cost
            if self.kind in ('budget','revision'):
                cap=payload['context']['budget_vnd']
                a.costs=[Cost(item='Thử nghiệm fixture',amount_vnd=cap,basis='ESTIMATE')]
            if self.kind=='unknown':
                a.costs=[Cost(item='Chưa có báo giá')]
            search = ['ví dụ công khai quán cà phê'] if self.kind in ('evidence','refinement','partial') and not payload.get('tool_results') else []
            if self.kind=='refinement' and len(payload.get('tool_results',[]))==1:
                search=['coffee shop off peak public case']
            return SingleDecision(answer=a,search_queries=search)
        if schema is Analysis:
            a=mock_analysis(payload['query'],payload.get('history',[]))
            if self.kind=='out_of_scope':a.scope='OUT_OF_SCOPE'
            if self.kind=='blocking':
                a.information.append(Information(name='Khu vực',importance='CRITICAL',decision_impact='BLOCKING',
                                                reason='Xác định đối thủ địa phương',affected_boxes=[Box.RESEARCH]))
            if self.kind=='correction':
                a=mock_analysis('Lập kế hoạch ngân sách 2 triệu',[])
                a.goal=payload['query']
            return a
        if schema.__name__ in ('ResearchPlan','ResearchReport'):
            return self.research_provider.structured(instructions,payload,schema)
        # Keep specialist behavior and typed upgrades inside the production implementation.
        from marketing_team.agents import mock_result
        from marketing_team.models import State
        a=mock_analysis(payload.get('goal','Viết caption'),[])
        a.constraints=payload.get('constraints',[]);a.budget_vnd=payload.get('budget_vnd')
        state=State(session_id='fixture',query=payload.get('goal',''),analysis=a)
        for box,data in payload.get('prior_results',{}).items():
            state.results[Box(box)]=AgentResult.model_validate(data)
        state.evidence=payload.get('evidence',{})
        agent='risk_cost' if 'financial_context' in payload and payload['financial_context'] is not None else None
        tasks=[Box(t['box']) for t in payload.get('tasks',[])]
        if not tasks:return AgentResult(text='DEMO: tổng hợp các kết quả fixture.')
        from marketing_team.models import AGENTS
        agent=AGENTS[tasks[0]]
        result=mock_result(agent,tasks,state,[],payload.get('feedback',''))
        if self.kind=='unknown' and agent=='strategy':
            from marketing_team.models import Cost
            result.costs=[Cost(item='Chi phí chưa có báo giá')]
        if agent=='strategy':
            from marketing_team.strategy import mock_strategy
            result=mock_strategy(result,state,payload.get('feedback',''))
        elif agent=='risk_cost':
            from marketing_team.review import mock_review
            from marketing_team.engine import Engine
            result=mock_review(Engine(),result,state)
        elif agent=='creative':
            from marketing_team.creative import mock_creative
            result=mock_creative(result,state,payload.get('feedback',''))
        return result

    def search(self, query):
        if self.kind in ('refinement','partial'):
            return self.research_provider.search(query)
        return [{'title':'LOCAL DEMO','url':'https://example.test/evidence','snippet':'Synthetic fixture; no market fact.'}]
