"""Offline-only development acceptance and production byte-accounting report.

All HTTP is replaced by authored software fixtures; socket connections are denied.
Persistent campaign ledger, historical artifacts and datasets are never written.
"""
import argparse
import json
from pathlib import Path
import socket
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from evaluation.live.cases import load
from evaluation.live.models import ExperimentBudget, RunSettings
from evaluation.live.provider import ExperimentProvider
from evaluation.live.quota import UsageLedger, QuotaController
from evaluation.live.runner import execute_case
from evaluation.live.role_decision_offline import SyntheticTransport, second_revision_fixture
from marketing_team.models import AgentResult


def utf8(value):
    return len(json.dumps(value,ensure_ascii=False).encode())


def field_slots(value):
    if isinstance(value,dict):return len(value)+sum(field_slots(v) for v in value.values())
    if isinstance(value,list):return sum(field_slots(v) for v in value)
    return 0


def scenario(case_id, *, interface='role-decision-v1', architecture='agentic', cap=20,
             repair=False, repair_role=None, two_revisions=False, proposed_budget=None):
    _,cases=load('system');case=next(c for c in cases if c.id==case_id and c.split=='dev')
    b=ExperimentBudget.model_validate_json((ROOT/'evaluation/live/proposed-sys02-context-budget-v2.json').read_text())
    # Diagnostic in-memory bounds, never a live authorization or persistent budget.
    b=b.model_copy(update=dict(max_requests=cap,max_logical_calls=20,max_repairs=1,
        max_total_tokens=cap*104000,max_input_tokens_per_request=100000,tokens_per_minute=None,
        max_case_seconds=3600,max_experiment_seconds=3660))
    if proposed_budget is not None:
        b=ExperimentBudget.model_validate_json(Path(proposed_budget).read_text())
    kwargs={} if interface!='legacy' else dict(strategy_prompt='contract-v2',risk_cost_prompt='context-v2',creative_prompt='contract-v3')
    s=RunSettings(suite='system',provider='groq',model='openai/gpt-oss-120b',interface_version=interface,
        groq_compatibility='shared-best-effort',configurations=[architecture],**kwargs)
    stub=SyntheticTransport(case,interface=interface,dependency=case_id=='SYS02',
        inject_repair=repair,repair_role=repair_role,transform=second_revision_fixture if two_revisions else None)
    with tempfile.TemporaryDirectory() as tmp:
        clock=[1000000.]
        def sleep(seconds):clock[0]+=seconds
        ledger=UsageLedger(Path(tmp)/'offline.sqlite3');ledger.register('offline','synthetic-only',clock[0])
        controller=QuotaController(ledger,'offline',b,'groq',s.model,clock=lambda:clock[0],sleep=sleep)
        controller.case_context(case.id,'offline')
        provider=ExperimentProvider(s,controller)
        with patch('marketing_team.providers.post',stub):
            result=execute_case(case,architecture,s,b,provider)
        rows=ledger.rows('offline')
        summary={'source':'AUTHORED_OFFLINE_FIXTURE_NOT_MODEL_OUTPUT','case':case_id,'interface':interface,
            'architecture':architecture,'outcome':result['answer']['outcome'],'answer':result['answer'],
            'events':result['events'],'physical_attempts':len(rows),'repairs':sum(r['repair'] for r in rows),
            'logical_calls':ledger.experiment('offline')['logical'],
            'call_graph':[r['response_format']['json_schema']['name'] for r in stub.requests],
            'input_byte_allowances':[utf8(r)+512 for r in stub.requests]}
        ledger.db.close()
    return summary,stub,provider


def measure(role,interface):
    summary,stub,p=scenario('SYS02' if role=='creative' else 'SYS09',interface=interface,repair=True,repair_role=role)
    indexes=[]
    for index,r in enumerate(stub.requests):
        user=json.loads(r['messages'][1]['content']);tasks=user.get('tasks',[])
        target={'strategy':['strategy'],'risk_cost':['risk','cost'],'creative':['content','image']}[role]
        if tasks and tasks[0]['box'] in target:indexes.append(index)
    initial,repair=indexes[:2]
    request=stub.requests[initial];user=json.loads(request['messages'][1]['content'])
    schema=request['response_format']['json_schema']['schema']
    output=stub.outputs[repair]
    canonical=p.call_records[repair].get('canonical_mapped_output')
    if canonical is None:canonical=AgentResult.model_validate(output,context={'llm':True}).model_dump(mode='json')
    return {'role':role,'interface':interface,
        'legacy_prompt_condition':'strategy-contract-v2/risk-context-v2/creative-contract-v3' if interface=='legacy' else None,
        'wire_schema_bytes':utf8(schema),'root_generated_fields':len(schema['properties']),
        'generated_field_slots_in_valid_fixture':field_slots(output),
        'system_prompt_bytes':len(request['messages'][0]['content'].encode()),
        'serialized_request_bytes':utf8(request),'conservative_input_byte_allowance':utf8(request)+512,
        'repair_request_bytes':utf8(stub.requests[repair]),'repair_input_byte_allowance':utf8(stub.requests[repair])+512,
        'canonical_output_bytes':utf8(canonical),'upstream_context_bytes':utf8(user.get('prior_results',{})),
        'runtime_user_json_bytes':len(request['messages'][1]['content'].encode()),
        'wire_schema_occurrences':'one response_format schema; system reminder refers to it',
        'fixture_only':True,'actual_tokenizer_tokens':None}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    def denied(*args,**kwargs):raise AssertionError('External network prohibited')
    with patch.object(socket.socket,'connect',denied),patch.object(socket,'create_connection',denied):
        acceptance=[]
        for case in ('SYS02','SYS09'):
            for architecture in ('single','static','agentic'):
                acceptance.append(scenario(case,architecture=architecture)[0])
        for cap in (6,8):
            acceptance.append(scenario('SYS09',cap=cap,repair=True,two_revisions=True)[0])
        acceptance.append(scenario('SYS09',cap=6,repair=True)[0])
        for case in ('SYS02','SYS09'):
            row=scenario(case,repair=True,two_revisions=case=='SYS09',
                proposed_budget=ROOT/f'evaluation/live/proposed-role-decision-v1-{case.lower()}-budget.json')[0]
            row['proposed_budget_verified']=True
            assert row['outcome']=='COMPLETE'
            acceptance.append(row)
        measurements=[measure(role,interface) for role in ('strategy','risk_cost','creative') for interface in ('legacy','role-decision-v1')]
    (a.output/'acceptance.json').write_text(json.dumps(acceptance,ensure_ascii=False,indent=2)+'\n')
    (a.output/'request-measurements.json').write_text(json.dumps(measurements,ensure_ascii=False,indent=2)+'\n')
    assert all(r['outcome']=='COMPLETE' for r in acceptance if r['architecture']=='agentic' and r['physical_attempts']!=6)
    print(json.dumps({'offline_scenarios':len(acceptance),'measurement_rows':len(measurements),
        'real_api_calls':0,'external_requests':0,'output':str(a.output)},ensure_ascii=False))


if __name__=='__main__':main()
