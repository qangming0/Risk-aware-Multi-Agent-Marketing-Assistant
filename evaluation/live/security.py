"""Artifact redaction, identity pinning and explicit live authorization gate."""
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit
from marketing_team.policy import redact,PATTERNS
from evaluation.hash_utils import sha256_text_file

ROOT=Path(__file__).resolve().parents[2]
PRIVATE={'chain_of_thought','reasoning_content','reasoning','thinking','private_reasoning'}


def digest(value):
    if not isinstance(value,bytes):value=json.dumps(value,sort_keys=True,ensure_ascii=False,default=str).encode()
    return hashlib.sha256(value).hexdigest()


def sanitize(value,field=None):
    if isinstance(value,dict):
        if field in ('source_sha256','runtime_sha256','prompt_assets','wire_schema_sha256'):
            return {k:sanitize(v,'digest') for k,v in value.items()}
        return {k:('[OMITTED_PRIVATE_FIELD]' if k.lower() in PRIVATE else sanitize(v,k)) for k,v in value.items()}
    if isinstance(value,list):return [sanitize(v,field) for v in value]
    if not isinstance(value,str):return value
    for name in ('OPENAI_API_KEY','GROQ_API_KEY','GEMINI_API_KEY','GOOGLE_API_KEY','TAVILY_API_KEY'):
        secret=os.getenv(name,'')
        if len(secret)>=8:value=value.replace(secret,'[REDACTED]')
    # Content regexes must not corrupt schema-owned hashes, IDs or generated filesystem paths.
    if field in ('digest','plan_sha256','source_commit','git_head','ledger_sha256_before','identity_sha256','wire_sha256','schema_sha256','dataset_sha256','budget_sha256','prompt_sha256','adapter_sha256','unit','experiment_id','output_id') and re.fullmatch(r'[a-f0-9]{20,64}',value):
        return value
    if field in ('artifact','ledger_path','dataset_path') and not value.startswith(('http:','https:')):
        for pattern in PATTERNS[:2]:value=pattern.sub('[REDACTED]',value)
        return value
    value=redact(value)
    value=re.sub(r'https?://[^\s/@]+:[^\s/@]+@','https://[REDACTED]@',value)
    return value


def content_only(response):
    """Never persist provider reasoning streams, full envelopes or raw error bodies."""
    try:content=response['choices'][0]['message'].get('content')
    except (KeyError,IndexError,TypeError,AttributeError):return None
    if not isinstance(content,str):return None
    try:return json.dumps(sanitize(json.loads(content)),ensure_ascii=False)
    except json.JSONDecodeError:
        # Invalid content is preserved only in the public answer channel, redacted and bounded.
        if re.search(r'(?i)chain.of.thought|reasoning_content|<think',content):return '[OMITTED_PRIVATE_CONTENT]'
        return sanitize(content[:100000])


def strategy_prompt_identity(settings):
    if settings.interface_version in ('role-decision-v1','supervisor-v2'):return decision_prompt_identity('strategy')
    baseline=ROOT/'marketing_team/prompts/strategy_v1.txt'
    assets={'baseline':sha256_text_file(baseline)}
    if settings.strategy_prompt=='contract-v2':
        assets['candidate']=sha256_text_file(ROOT/'marketing_team/prompts/strategy_contract_v2.txt')
    return {'id':'strategy-contract-v2' if settings.strategy_prompt=='contract-v2' else 'strategy-v1',
            'prompt_assets':assets}


def risk_cost_prompt_identity(settings):
    if settings.interface_version in ('role-decision-v1','supervisor-v2'):return decision_prompt_identity('risk_cost')
    assets={'baseline':sha256_text_file(ROOT/'marketing_team/prompts/risk_cost_v1.txt')}
    if settings.risk_cost_prompt=='context-v2':
        assets['candidate']=sha256_text_file(ROOT/'marketing_team/prompts/risk_cost_context_v2.txt')
    return {'id':'risk-cost-context-v2' if settings.risk_cost_prompt=='context-v2' else 'risk-cost-v1',
            'prompt_assets':assets}


def creative_prompt_identity(settings):
    if settings.interface_version in ('role-decision-v1','supervisor-v2'):return decision_prompt_identity('creative')
    assets={'baseline':sha256_text_file(ROOT/'marketing_team/prompts/creative_v1.txt')}
    if settings.creative_prompt=='contract-v3':
        assets['contract-v2']=sha256_text_file(ROOT/'marketing_team/prompts/creative_contract_v2.txt')
        assets['candidate']=sha256_text_file(ROOT/'marketing_team/prompts/creative_contract_v3.txt')
    elif settings.creative_prompt=='contract-v2':
        assets['candidate']=sha256_text_file(ROOT/'marketing_team/prompts/creative_contract_v2.txt')
    return {'id':{'baseline':'creative-v1','contract-v2':'creative-contract-v2','contract-v3':'creative-contract-v3'}[settings.creative_prompt],
            'prompt_assets':assets}


def decision_prompt_identity(role):
    return {'id':role+'-decision-v1','prompt_assets':{
        'decision':sha256_text_file(ROOT/'marketing_team/prompts'/f'{role}_decision_v1.txt')}}


def interface_identity(settings):
    if settings.interface_version=='legacy':return {'interface_version':'legacy'}
    from marketing_team.decisions import ROLE_SCHEMAS,ADAPTER_VERSION
    from marketing_team.providers import strict_schema
    identity = {'interface_version':settings.interface_version,'adapter_version':ADAPTER_VERSION,
            'adapter_sha256':sha256_text_file(ROOT/'marketing_team/decisions.py'),
            'wire_schema_sha256':{r:digest(strict_schema(s)) for r,s in ROLE_SCHEMAS.items()}}
    if settings.interface_version == 'supervisor-v2':
        from marketing_team.supervisor import CoordinatorDecisionV2
        identity.update(coordinator_adapter_sha256=sha256_text_file(ROOT/'marketing_team/supervisor.py'),
            coordinator_prompt_sha256=sha256_text_file(ROOT/'marketing_team/prompts/coordinator_supervisor_v2.txt'),
            coordinator_wire_sha256=digest(strict_schema(CoordinatorDecisionV2)))
    return identity


def source_identity(dataset,settings,budget,cases):
    paths=[*sorted((ROOT/'marketing_team').glob('*.py')),*sorted((ROOT/'marketing_team/prompts').glob('*.txt')),
           *sorted((ROOT/'evaluation/live').glob('*.py')),*sorted((ROOT/'evaluation/system').glob('*.py')),
           ROOT/'evaluation/manifest.json',*sorted((ROOT/'evaluation/prompts').glob('*.txt'))]
    return {'wire_mode':('json-object-local-validation' if settings.provider=='gemini' else
                        'json-schema-groq-shared-best-effort' if settings.groq_compatibility=='shared-best-effort' else
                        'json-schema-research-plan-best-effort' if settings.research_plan_schema_mode=='best-effort' else 'strict-json-schema'),
            'resolved_schema_modes':settings.resolved_schema_modes,
            **interface_identity(settings),
            'strategy_prompt':strategy_prompt_identity(settings),
            'risk_cost_prompt':risk_cost_prompt_identity(settings),
            'creative_prompt':creative_prompt_identity(settings),
            'dataset_path':str(Path(dataset).resolve()),'dataset_sha256':sha256_text_file(dataset),
            'selected_case_ids':[c.id for c in cases],'runtime_sha256':{c.id:digest(c.runtime_input()) for c in cases},
            'settings':settings.model_dump(mode='json'),
            'budget':budget.model_dump(mode='json'),
            'source_sha256':{p.relative_to(ROOT).as_posix():sha256_text_file(p) for p in paths}}


def authorize(settings,budget,*,opt_in,approval_sha,authorization_id):
    if settings.provider=='mock':raise ValueError('Mock is not a live execution provider')
    if not opt_in or not authorization_id.strip():raise ValueError('Live execution needs explicit authorization and authorization ID')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9._-]{0,79}',authorization_id):raise ValueError('Use a public authorization label, not a credential')
    if approval_sha!=digest(budget.model_dump(mode='json')):raise ValueError('Explicit approval must match the exact normalized budget SHA256')
    if not settings.model.strip() or settings.model=='offline-script':raise ValueError('Live model must be explicit')
    if sanitize(settings.model)!=settings.model or sanitize(settings.quota_scope)!=settings.quota_scope:
        raise ValueError('Provider/model/account identifiers must not contain private values')
    key_name=settings.provider.upper()+'_API_KEY'
    if not os.getenv(key_name,'').strip():raise ValueError('Missing provider credentials')
    if settings.allow_external_search and not os.getenv('TAVILY_API_KEY','').strip():raise ValueError('Missing search credentials')
    if settings.allow_external_images and settings.provider!='openai':raise ValueError('Selected adapter does not support image generation')
    if settings.allow_external_images and budget.max_image_requests and budget.max_total_tokens is not None:
        raise ValueError('Image token accounting is unavailable; cannot promise a shared hard total token cap')
