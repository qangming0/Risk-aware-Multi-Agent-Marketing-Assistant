import argparse
import json
import sqlite3
from pathlib import Path
from .cases import load
from .models import ExperimentBudget,RunSettings,GenerationSettings
from .runner import run,plan
from .schemas import inventory
from .security import ROOT,sanitize
from .review import analyze


def main(argv=None):
    p=argparse.ArgumentParser(description='Gated live preparation. Mock default; dry-run never constructs a live provider.')
    p.add_argument('--suite',choices=['coordinator','research','strategy','risk_cost','creative','specialists','system'],default='coordinator')
    p.add_argument('--provider',choices=['mock','groq','openai','gemini'],default='mock')
    p.add_argument('--model')
    p.add_argument('--interface-version',choices=['legacy','role-decision-v1','supervisor-v2'],default='legacy')
    p.add_argument('--research-plan-schema-mode',choices=['strict','best-effort'],default='strict')
    p.add_argument('--strategy-prompt',choices=['baseline','contract-v2'],default='baseline')
    p.add_argument('--risk-cost-prompt',choices=['baseline','context-v2'],default='baseline')
    p.add_argument('--creative-prompt',choices=['baseline','contract-v2','contract-v3'],default='baseline')
    p.add_argument('--groq-compatibility',choices=['strict','shared-best-effort'],default='strict',
                   help='Explicit Groq preset for ResearchPlan and AgentResult; other schemas stay strict')
    p.add_argument('--dataset',type=Path)
    p.add_argument('--split',choices=['dev','held_out','all'],default='dev')
    p.add_argument('--case',action='append',default=[])
    p.add_argument('--limit',type=int,default=1)
    p.add_argument('--configuration',action='append',choices=['single','static','agentic'])
    p.add_argument('--protocol',choices=['matched','natural'],default='matched')
    p.add_argument('--ablation',action='append',choices=['research_refinement','cross_agent_feedback','dynamic_support'],default=[])
    p.add_argument('--repetitions',type=int,default=1)
    p.add_argument('--temperature',type=float)
    p.add_argument('--seed',type=int)
    p.add_argument('--budget',type=Path)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--authorize-live',action='store_true')
    p.add_argument('--approval-budget-sha256',default='')
    p.add_argument('--authorization-id',default='')
    p.add_argument('--allow-external-search',action='store_true')
    p.add_argument('--allow-external-images',action='store_true')
    p.add_argument('--image-model',default='gpt-image-1')
    p.add_argument('--output',type=Path)
    p.add_argument('--ledger',type=Path,default=ROOT/'artifacts/live-usage.sqlite3')
    p.add_argument('--quota-scope',default='local-default')
    p.add_argument('--per-case-requests',type=int)
    p.add_argument('--per-case-logical-calls',type=int)
    p.add_argument('--resume',type=Path)
    p.add_argument('--retry-incomplete',action='store_true')
    p.add_argument('--schema-report',action='store_true')
    p.add_argument('--analyze',type=Path)
    p.add_argument('--annotations',type=Path)
    p.add_argument('--analysis-output',type=Path)
    a=p.parse_args(argv)
    if a.analyze:
        try:
            result=analyze(a.analyze,a.annotations)
            if a.analysis_output:
                a.analysis_output.mkdir(parents=True,exist_ok=False)
                (a.analysis_output/'analysis.json').write_text(json.dumps(sanitize(result),ensure_ascii=False,indent=2)+'\n')
                (a.analysis_output/'report.md').write_text('# Descriptive experiment analysis\n\nNo statistical significance or semantic superiority is inferred.\n\n```json\n'+json.dumps(sanitize(result),ensure_ascii=False,indent=2)+'\n```\n')
            print(json.dumps(sanitize(result),ensure_ascii=False,indent=2))
        except (ValueError,OSError):p.error('Invalid review/analysis inputs')
        return 0
    if a.schema_report:
        data={name:{k:v for k,v in report.items() if k!='schema'} for name,report in inventory().items()}
        print(json.dumps(data,indent=2));return 0
    try:
        if a.limit<1:raise ValueError('Positive case limit required')
        if a.provider!='mock' and not a.model:raise ValueError('Explicit live model required')
        if a.provider!='mock' and not a.budget:raise ValueError('Explicit resource budget file required')
        budget=ExperimentBudget.model_validate_json(a.budget.read_text()) if a.budget else (
            ExperimentBudget.model_validate_json(Path(__file__).with_name('proposed-smoke-budget.json').read_text()))
        settings=RunSettings(suite=a.suite,provider=a.provider,model=a.model or 'offline-script',
                  interface_version=a.interface_version,
                  research_plan_schema_mode=a.research_plan_schema_mode,
                  groq_compatibility=a.groq_compatibility,
                  strategy_prompt=a.strategy_prompt,
                  risk_cost_prompt=a.risk_cost_prompt,
                  creative_prompt=a.creative_prompt,
                  configurations=a.configuration or ['agentic'],protocol=a.protocol,ablations=a.ablation,repetitions=a.repetitions,
                  generation=GenerationSettings(temperature=a.temperature,seed=a.seed),
                  allow_external_search=a.allow_external_search,allow_external_images=a.allow_external_images,image_model=a.image_model,quota_scope=a.quota_scope,
                  per_case_requests=a.per_case_requests,per_case_logical_calls=a.per_case_logical_calls)
        path,cases=load(a.suite,a.dataset)
        if a.case and set(a.case)-{c.id for c in cases}:raise ValueError('Unknown case selection')
        cases=[c for c in cases if (a.split=='all' or c.split==a.split) and (not a.case or c.id in a.case)][:a.limit]
        if not cases:raise ValueError('No cases selected')
        if a.dry_run:
            data=plan(cases,settings,budget,path)
            if a.output:
                a.output.mkdir(parents=True,exist_ok=False)
                (a.output/'dry-run.json').write_text(json.dumps(sanitize(data),ensure_ascii=False,indent=2)+'\n')
            print(json.dumps(sanitize(data),ensure_ascii=False,indent=2));return 0
        output=a.resume or a.output
        if output is None:raise ValueError('New output or resume directory required')
        result=run(cases,settings,budget,path,output,a.ledger,opt_in=a.authorize_live,
                approval_sha=a.approval_budget_sha256,authorization_id=a.authorization_id,
                resume=bool(a.resume),retry_incomplete=a.retry_incomplete)
        print(json.dumps(sanitize(result),ensure_ascii=False,indent=2))
        return 0 if result['not_completed_units']==0 else 1
    except (ValueError,OSError,sqlite3.Error):
        # Pydantic/transport errors can contain raw values: never echo them in CLI diagnostics.
        p.error('Invalid or unauthorized experiment: verify selection, credentials, budget approval, resume identity and output path')


if __name__=='__main__':raise SystemExit(main())
