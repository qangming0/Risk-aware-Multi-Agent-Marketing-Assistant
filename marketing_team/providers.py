import os, json, base64, urllib.request, urllib.error, uuid, time, math, re
import hashlib
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from pydantic import ValidationError
from .policy import clean, redact
from .models import Analysis, AgentResult, AGENTS, Box, Need, ResearchPlan, ResearchReport, ResearchEvidence
from .coordinator import CONTEXT_REPAIR, validate_coordinator_context

BUDGET_ORDER = ('For a budgeted strategy, cost and risk review must follow strategy. '
                'Strategy cannot depend directly or indirectly on cost or risk. '
                'Keep necessary research dependencies. Never use clarification or direct_response as dependencies.')


def conflicts_with_budget_review(analysis, payload):
    budget = (payload.get('user_context') or {}).get('budget_vnd')
    if budget is None and analysis.budget_vnd is None:
        return False
    rows = {r.box: r for r in analysis.boxes}
    active = {r.box for r in analysis.boxes if r.necessity == Need.REQUIRED or
              (payload.get('execution_options') or {}).get('include_recommended') and r.necessity == Need.RECOMMENDED}
    pending = list(active)
    while pending:
        for dependency in rows[pending.pop()].dependencies:
            if dependency not in active:
                active.add(dependency)
                pending.append(dependency)
    if Box.STRATEGY not in active:
        return False
    pending = list(rows[Box.STRATEGY].dependencies)
    seen = set()
    while pending:
        box = pending.pop()
        if box in (Box.COST, Box.RISK):
            return True
        if box not in seen:
            seen.add(box)
            pending.extend(rows[box].dependencies)
    return False


# Trusted contract text only: never interpolate model output or validator messages.
ANALYSIS_BOX_REPAIR = (
    'Return exactly eight entries in boxes, one for each identity exactly once: '
    + ', '.join(box.value for box in Box) + '. '
    'Include inactive boxes with necessity ' + Need.NOT_NEEDED.value + ', origin NONE, '
    'empty objective and reason, and empty dependencies. Emit every schema field. '
    'Active or uncertain boxes still need meaningful objectives and reasons. '
    'Do not return only selected boxes or duplicate any box identity.'
)

SUPPORT_REPAIR = (
    'NEED_SUPPORT requires meaningful feedback explaining why help is needed, plus requested_boxes, '
    'support_requests, or reassessment_required=true. A status label alone is not an actionable reason. '
    'For targeted work prefer support_requests entries with box, objective, reason, affected_task and context. '
    'Do not target direct_response, clarification, or the affected task itself. '
    'Concrete support and semantic reassessment cannot be combined. Support fields require status NEED_SUPPORT. '
    'A nested strategy.support does not replace top-level routing; encode the same intended request consistently '
    'at both levels. Preserve genuine information gaps; SUFFICIENT cannot coexist with gaps, issues or support. '
    'Do not invent support work or merely relabel status to bypass validation.'
)
SUPPORT_FIELDS_REPAIR = (
    'requested_boxes lists additional work requests, not the currently assigned task. '
    'For COMPLETED with no additional support needed, return requested_boxes=[], support_requests=[], '
    'reassessment_required=false. Genuine support fields require NEED_SUPPORT and an actionable reason. '
    'Do not merely change status to justify listing the current task; preserve the actual work decision.'
)
STRATEGY_SUFFICIENCY_REPAIR = (
    'StrategyReport SUFFICIENT requires a selected_option_id referencing an existing non-INFEASIBLE option, '
    'empty plan.unknowns, empty assessment.issues and empty support. Keep the selection, sufficiency, '
    'top-level status, feedback and support routing consistent. Preserve unresolved information honestly; '
    'do not merely change labels, invent facts or delete real gaps to pass validation.'
)

NETWORK_WAIT_SECONDS = 5


class ProviderError(RuntimeError):
    def __init__(self, message='Provider request failed', *, category='provider', status=None, retry_after=None, rate_limit_headers=None, schema_details=None):
        super().__init__(message)
        self.category = category
        self.status = status
        self.retry_after = retry_after
        self.rate_limit_headers = rate_limit_headers or {}
        # Only controlled summaries produced below, never raw upstream error text.
        self.schema_details = schema_details or {}

    def diagnostic(self):
        result = {'category': self.category, 'http_status': self.status, 'retry_after_seconds': self.retry_after}
        if self.rate_limit_headers:
            result['rate_limit_headers'] = self.rate_limit_headers
        result.update(self.schema_details)
        return result


class ProviderStopped(ProviderError):
    """The provider stopped locally after a terminal upstream failure."""


class CallBudgetExceeded(ProviderError):
    """A local call limit stopped a request before network execution."""


def strict_schema(schema):
    """Keep the Pydantic contract; require explicit defaults on the API wire."""
    result = schema.model_json_schema()
    if schema is Analysis:
        # Array length is expressible in the existing strict-schema vocabulary.
        # uniqueItems compares whole objects, not the box identity; canonical
        # Analysis validation still enforces identity coverage and uniqueness.
        result['properties']['boxes'].update(
            minItems=len(Box), maxItems=len(Box), description=ANALYSIS_BOX_REPAIR)
    def walk(node):
        if isinstance(node, dict):
            node.pop('default', None)
            if node.get('type') == 'object' and 'properties' in node:
                node['additionalProperties'] = False
                node['required'] = list(node['properties'])
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)
    walk(result)
    return result


def groq_specialist_schema(schema, payload):
    """Constrain the wire to the role already enforced by validate_specialist.

    Return None outside an unambiguous specialist task. Never infer the role from
    free text. Other required fields remain explicit; canonical validation follows.
    """
    if schema is not AgentResult:
        return None
    tasks = payload.get('tasks', [])
    try:
        roles = {AGENTS[Box(task['box'])] for task in tasks}
    except (KeyError, ValueError, TypeError):
        return None
    if len(roles) != 1:
        return None
    role = roles.pop()
    field = {'strategy':'strategy', 'risk_cost':'review', 'creative':'creative'}.get(role)
    if field is None:
        return None
    return _groq_report_schema(field)


def groq_coordinator_schema(schema, payload):
    """Only the two existing internal Engine coordinator handoff shapes.

    Keep all canonical fields and financial/safety metadata, but foreign typed
    specialist reports must be null. Do not infer a role from user text.
    """
    if schema is AgentResult and set(payload) in (
            {'goal','findings','incomplete'}, {'query','history','analysis','conditions'}):
        return _groq_report_schema(None)
    return None


def _groq_report_schema(field):
    wire = strict_schema(AgentResult)
    for report in ('research', 'strategy', 'review', 'creative'):
        if report != field:
            wire['properties'][report] = {'type':'null'}
    # Keep precisely the transitive local definitions still reachable from the root.
    used = set()
    def visit(node):
        if isinstance(node, dict):
            ref = node.get('$ref')
            if ref and ref not in used:
                used.add(ref)
                visit(wire['$defs'][ref.split('/')[-1]])
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)
    for key, value in wire.items():
        if key != '$defs':
            visit(value)
    wire['$defs'] = {key:value for key,value in wire['$defs'].items() if '#/$defs/'+key in used}
    return wire

def safe_rate_limit_headers(headers):
    """Allow only numeric quotas/delays and duration strings, never arbitrary headers."""
    result = {}
    for name in ('retry-after', 'x-ratelimit-limit-tokens', 'x-ratelimit-remaining-tokens',
                 'x-ratelimit-reset-tokens', 'x-ratelimit-limit-requests',
                 'x-ratelimit-remaining-requests', 'x-ratelimit-reset-requests'):
        value = headers.get(name) if headers else None
        if not isinstance(value, str) or len(value) > 80:
            continue
        value = value.strip()
        if name == 'retry-after':
            seconds = retry_after_seconds(value)
            if seconds is not None:
                result[name] = seconds
        elif '-reset-' in name:
            if re.fullmatch(r'(?:\d+(?:\.\d+)?(?:ms|s|m|h|d))+|\d+(?:\.\d+)?', value):
                result[name] = value
        elif re.fullmatch(r'\d{1,20}', value):
            result[name] = int(value)
    return result


def safe_schema_error_details(code, message):
    """Retain actionable evidence without echoing user/model content from error bodies.

    Category 'schema' historically includes both rejection and constrained-generation
    failure. An ambiguous message must remain ambiguous, not a compiler diagnosis.
    """
    known_codes = {'json_validate_failed', 'invalid_json_schema', 'invalid_request_error',
                   'unsupported_schema', 'unsupported_response_format', 'schema_validation_error'}
    details = {}
    if code:
        details['provider_error_code'] = code if code in known_codes else 'other'
    if code == 'json_validate_failed':
        kind = 'constrained_generation_failure'
        summary = 'Provider reported failure to generate output conforming to the requested schema.'
    elif code in {'invalid_json_schema', 'unsupported_schema', 'unsupported_response_format'} or any(
            phrase in message for phrase in ('invalid schema', 'schema is invalid',
                                            'unsupported schema', 'unsupported keyword',
                                            'does not support response_format')):
        kind = 'schema_request_rejection'
        summary = 'Provider reported an invalid or unsupported schema/response format.'
    else:
        kind = 'schema_or_generation_unknown'
        summary = 'Provider reported a schema-related error; rejection versus generation failure is unknown.'
    keywords = [key for key in ('minLength', 'maxLength', 'minItems', 'maxItems',
        'minimum', 'maximum', 'additionalProperties', 'required', '$ref', 'anyOf',
        'uniqueItems', 'patternProperties') if re.search(
            r'(?<![a-zA-Z0-9_])' + re.escape(key.lower()) + r'(?![a-zA-Z0-9_])', message)]
    details.update(schema_failure_kind=kind, sanitized_error_message=summary)
    if keywords:
        details['schema_keywords_mentioned'] = keywords
    return details


class TransportResponse(dict):
    """Response JSON with out-of-band, sanitized HTTP telemetry."""
    def __init__(self, data, headers, http_status=None):
        super().__init__(data)
        self.http_status = http_status
        self.rate_limit_headers = safe_rate_limit_headers(headers)


class _NoSearchRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def post(url, key, payload):
    # Never log payloads, credentials or raw provider error bodies.
    if not key.strip(): raise ProviderError('Missing API key', category='authentication')
    req=urllib.request.Request(url, data=json.dumps(clean(payload),ensure_ascii=False).encode(),
        headers={'Content-Type':'application/json', 'Accept':'application/json',
                 'User-Agent':'CS311-Marketing-Assistant/0.4.1'},method='POST')
    # urllib must never forward a credential to a redirect target.
    req.add_unredirected_header('Authorization', 'Bearer ' + key)
    try:
        # Search reservations count physical attempts: redirects must not create
        # an unreserved second HTTP request. Other historical adapters unchanged.
        transport = (urllib.request.build_opener(_NoSearchRedirect()).open
                     if url == 'https://api.tavily.com/search' else urllib.request.urlopen)
        with transport(req, timeout=45) as r:
            data = json.load(r)
            return TransportResponse(data, getattr(r, 'headers', None), getattr(r, 'status', None)) if isinstance(data, dict) else data
    except urllib.error.HTTPError as exc:
        # Inspect a bounded body only for classification; never retain it or server messages.
        body = b''
        try:
            body = exc.read(262144)  # A failed generation is echoed in full, so a short read would lose the error code.
            error = json.loads(body).get('error', {})
            failed = error.get('failed_generation')
            code = str(error.get('code', '')).lower()
            message = str(error.get('message', '')).lower()
        except Exception:
            code = message = ''
            failed = None
        status = exc.code
        blocked = code if code in ('model_permission_blocked_org', 'model_permission_blocked_project') else ''
        if blocked:
            category = 'unsupported_model'  # The key works; this model is switched off in the organization or project settings.
        elif status == 403 and re.search(rb'\berror(?:\s+code)?\s*:?\s*1010\b', body, re.IGNORECASE):
            category = 'cloudflare_1010'
        elif status in (401, 403): category = 'authentication'
        elif status == 402 or code in ('insufficient_quota', 'quota_exceeded', 'billing_hard_limit_reached') or (
                status == 429 and any(term in message for term in ('quota', 'daily limit', 'tokens per day', 'requests per day'))):
            category = 'quota'
        elif status == 429: category = 'rate_limit'
        elif status in (400, 422) and any(term in code + ' ' + message for term in ('schema', 'response_format', 'json_validate_failed')):
            category = 'schema'
        elif code in ('model_not_found', 'model_not_supported') or (status in (400, 404) and 'model' in message):
            category = 'unsupported_model'
        elif status >= 500: category = 'server'
        else: category = 'request'
        retry_after = retry_after_seconds(exc.headers.get('Retry-After')) if exc.headers else None
        problem = ProviderError('External API failed: ' + category, category=category,
                            status=status, retry_after=retry_after,
                            rate_limit_headers=safe_rate_limit_headers(exc.headers),
                            schema_details=safe_schema_error_details(code, message) if category == 'schema' else None)
        problem.model_blocked = blocked
        if code == 'json_validate_failed':
            # Facts that tell a cut-off answer from a malformed one, without keeping any of its text.
            # Recorded for app turns only; the evaluation diagnostics keep their audited fields.
            problem.generation_failure = {'output_limit_mentioned': 'max completion tokens' in message,
                                          'failed_chars': len(failed) if isinstance(failed, str) else None}
        raise problem from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderError('External API failed: network', category='network') from None
    except Exception:
        raise ProviderError('External API failed: response', category='response') from None


def retry_after_seconds(value):
    if value is None:
        return None
    try:
        seconds = float(value)
    except (ValueError, TypeError):
        try:
            seconds = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            return None
    return max(0, seconds) if math.isfinite(seconds) else None


def validation_diagnostic(exc, wire_schema):
    """Keep codes and schema-owned paths only; omit inputs, contexts and messages."""
    fields = set()
    def collect(node):
        if isinstance(node, dict):
            fields.update(node.get('properties', {}))
            for child in node.values():
                collect(child)
        elif isinstance(node, list):
            for child in node:
                collect(child)
    collect(wire_schema)
    def resolve(node):
        seen=set()
        while isinstance(node,dict):
            ref=node.get('$ref')
            if ref:
                if ref in seen:return {}
                seen.add(ref);node=wire_schema.get('$defs',{}).get(ref.split('/')[-1],{})
            elif 'anyOf' in node:
                node=next((branch for branch in node['anyOf'] if branch.get('type')!='null'),{})
            else:break
        return node
    def at_path(path):
        node=wire_schema
        for part in path:
            node=resolve(node)
            node=node.get('items',{}) if isinstance(part,int) else node.get('properties',{}).get(part,{})
        return resolve(node)
    safe_codes = {'json_invalid', 'missing', 'extra_forbidden', 'enum', 'literal_error',
                  'int_type', 'int_parsing', 'int_from_float', 'greater_than_equal',
                  'string_type', 'string_too_short', 'list_type', 'model_type', 'dict_type',
                  'bool_type', 'bool_parsing', 'value_error', 'assertion_error', 'finite_number'}
    errors = []
    categories = set()
    for error in exc.errors(include_url=False, include_context=False, include_input=False)[:20]:
        code = error['type'] if error['type'] in safe_codes else 'validation_error'
        # The existing explicit-wire-fields validator raises ValueError before field validation.
        missing_fields = code == 'value_error' and error.get('msg', '').startswith('Value error, Missing output fields: ')
        category = ('json_parsing' if code == 'json_invalid' else 'semantic_validation'
                    if code in ('value_error', 'assertion_error') and not missing_fields else 'schema_validation')
        categories.add(category)
        path = [part if isinstance(part, int) or part in fields else '<field>' for part in error['loc']]
        diagnostic = {'code':'missing_explicit_fields' if missing_fields else code, 'path':path, 'category':category}
        node=at_path(error['loc'])
        if missing_fields:
            # The validator emits schema field names; intersect with this exact node,
            # never reflect arbitrary exception prose or fields from another model.
            names=set(error['msg'].removeprefix('Value error, Missing output fields: ').split(', '))
            missing=sorted(names & set(node.get('properties',{})))
            if missing:
                diagnostic['missing_fields']=missing
                diagnostic['missing_field_paths']=[path+[name] for name in missing]
        elif code=='missing' and path and path[-1]!='<field>':
            diagnostic['missing_fields']=[path[-1]]
            diagnostic['missing_field_paths']=[path]
        if diagnostic.get('missing_field_paths'):
            diagnostic['repair_instruction']=(
                'Return the complete response object with every required field, including nullable fields '
                'explicitly as null when unused. Missing schema paths: '
                +json.dumps(diagnostic['missing_field_paths'],ensure_ascii=False)+'.')
        message=error.get('msg','')
        if wire_schema.get('title') == 'CoordinatorDecisionV2':
            from .supervisor import REPAIR
            hint = REPAIR.get(message.removeprefix('Value error, '))
            if hint:
                diagnostic.update(constraint='supervisor_contract', repair_instruction=hint)
        if wire_schema.get('title') == 'RiskDecisionV1' and code == 'value_error':
            if ((node.get('title') == 'SupportRequest' and message == 'Value error, Invalid support target') or
                    (node.get('title') == 'ActionV1' and message == 'Value error, Requests require support intent')):
                diagnostic.update(constraint='risk_action_requests', repair_instruction=(
                    'Only SUPPORT may contain incomplete_action.requests. ASK_USER requires requests=[] '
                    'and an actionable question in message. clarification/direct_response are not specialist '
                    'support targets. Preserve genuine missing information and the justified incomplete intent.'))
            elif node.get('title') == 'RiskDecisionV1' and message == 'Value error, Acceptance contradicts unresolved review findings':
                diagnostic.update(constraint='risk_acceptance_findings', repair_instruction=(
                    'ACCEPTABLE and ACCEPTABLE_WITH_CONDITIONS cannot coexist with unresolved '
                    'missing_information, unsupported_claims, blocking issues or failed constraints. '
                    'Preserve genuine findings and choose a justified incomplete or revision verdict/action; '
                    'do not delete missing_information or invent facts to obtain acceptance.'))
        if (wire_schema.get('title') == 'Analysis' and node.get('title') == 'Requirement'
                and message == 'Value error, Invalid dependency'):
            diagnostic.update(constraint='specialist_dependency', repair_instruction=(
                'Check dependencies in every box. Only list necessary upstream specialist boxes. '
                'Never include clarification, direct_response or the box itself in dependencies. '
                'Use [] when no upstream work is required. Keep clarification as its own box.'))
        if node.get('title')=='AgentResult' and message in {
                'Value error, Support feedback needs a reason and requested work or reassessment',
                'Value error, Support fields require NEED_SUPPORT',
                'Value error, Use concrete support or semantic reassessment, not both'}:
            diagnostic.update(constraint='support_consistency',repair_instruction=SUPPORT_REPAIR)
            if message=='Value error, Support fields require NEED_SUPPORT':
                diagnostic['repair_instruction']=SUPPORT_FIELDS_REPAIR
        if node.get('title') in ('StrategyReport', 'StrategyDecisionV1') and message in {
                'Value error, Sufficient strategy needs a selection without unresolved gaps',
                'Value error, Support request contradicts sufficiency',
                'Value error, Select an available, non-infeasible option'}:
            diagnostic.update(constraint='strategy_sufficiency',repair_instruction=STRATEGY_SUFFICIENCY_REPAIR)
            if node.get('title') == 'StrategyDecisionV1':
                diagnostic['repair_instruction'] = ROLE_REPAIR_CHECKS['strategy']
        if (wire_schema.get('title') == 'Analysis' and not error['loc']
                and code == 'value_error'
                and error.get('msg') == 'Value error, Expected exactly eight unique boxes'):
            diagnostic.update(constraint='eight_unique_boxes', repair_instruction=ANALYSIS_BOX_REPAIR)
        if wire_schema.get('title') == 'Analysis' and code == 'value_error':
            message = error.get('msg', '').removeprefix('Value error, ')
            if message in CONTEXT_REPAIR:
                constraint, instruction = CONTEXT_REPAIR[message]
                diagnostic.update(constraint=constraint, repair_instruction=instruction)
            elif message == 'Cyclic dependency':
                diagnostic.update(constraint='acyclic_dependencies', repair_instruction=(
                    'Return an acyclic graph of necessary upstream specialist work. '
                    'Do not remove genuinely required work merely to pass validation.'))
        errors.append(diagnostic)
    category = ('json_parsing' if 'json_parsing' in categories else 'schema_validation'
                if 'schema_validation' in categories else 'semantic_validation')
    return {'outcome':'invalid', 'category':category, 'errors':errors}


# Role-decision repairs use schema-owned paths and fixed instructions. Never copy
# exception prose, input values, or rejected model output into the next prompt.
ROLE_REPAIR_HINTS = {
    'model_type': 'Use a JSON object, not a string containing JSON.',
    'dict_type': 'Use a JSON object, not a string or list.',
    'list_type': 'Use a JSON array.',
    'string_type': 'Use a JSON string.',
    'string_too_short': 'Supply a nonempty meaningful string satisfying minLength.',
    'bool_type': 'Use a JSON boolean.',
    'bool_parsing': 'Use a JSON boolean.',
    'int_type': 'Use an integer.',
    'int_parsing': 'Use an integer.',
    'int_from_float': 'Use an integer without a fractional part.',
    'greater_than_equal': 'Respect the schema minimum.',
    'enum': 'Use an allowed enum value from the schema.',
    'literal_error': 'Use an allowed literal from the schema.',
    'extra_forbidden': 'Remove fields not declared by this schema.',
    'json_invalid': 'Return one valid JSON object without prose or code fences.',
    'finite_number': 'Use a finite number.'
}

# Exact allowlisted exceptions from existing guards. Unknown exceptions are not
# given invented explanations. Unknown contextual failures are not retried.
ROLE_GUARD_REPAIR = {
    'Evidence-dependent conclusion has no supporting evidence': ('evidence_required',
        'Use actual supplied supporting evidence or request one actionable Research support round. If unavailable, return PARTIAL/ASK_USER for a genuine blocker, not a complete unsupported conclusion.'),
    'Complete research requires relevant support for external findings': ('research_grounding',
        'Do not mark external findings COMPLETE using only WEAK or CONFLICTING evidence. Preserve uncertainty and qualify the actual incomplete result.'),
    'Strategy cost has no user-stated provenance': ('cost_provenance',
        'Use USER_STATED only for an amount and item actually supplied in current user information. Keep estimates ESTIMATE and absent quotes UNKNOWN.'),
    'Result references unavailable evidence': ('handoff_references',
        'Use only evidence IDs available in the invocation context, consistently in the typed report and top-level handoff. Do not invent or silently replace sources.'),
    'Creative uses stale/missing upstream decision': ('creative_binding',
        'Use the current supplied strategy_id and review_id exactly, including null when absent. Do not invent upstream decisions.'),
    'Review targets stale/unavailable proposal': ('review_binding',
        'Review only the supplied current proposal_id; do not reuse a prior approval or invent an identity.'),
    'Review verdict and handoff disagree': ('review_handoff',
        'Keep the typed review verdict and top-level assessment consistent with the actual unresolved findings.'),
    'Revision request and result disagree': ('revision_handoff',
        'Keep revision_target, status and the typed revision consistent with the actual current proposal owner.'),
    'Review total disagrees with deterministic financial total': ('review_arithmetic',
        'Use the supplied current cost components and deterministic known total. Preserve unknown costs, never substitute zero.'),
    'Review omits/changes proposal cost components': ('review_costs',
        'Preserve the actual supplied proposal cost components and their provenance; do not remove, replace or relabel costs.'),
    'Review feasibility disagrees with deterministic financial assessment': ('review_feasibility',
        'Preserve the supplied financial feasibility and unknowns; do not assert affordability from an incomplete total.'),
    'Production specialist requires its typed report': ('typed_handoff',
        'Return the complete typed report for the assigned role and every schema field. Do not invent missing facts or approval.'),
    'Selected option and top-level costs disagree': ('strategy_handoff',
        'Top-level costs must match the actually selected option, including estimates and unknowns; never invent a selection.'),
    'Strategy handoff references disagree': ('strategy_handoff',
        'Preserve the selected option evidence references consistently in the handoff; use only available sources.'),
    'Assess each selected evidence ID exactly once': ('research_assessments',
        'Assess every selected evidence ID exactly once; do not add sources or omit their limitations.'),
    'Research finding references unavailable need/evidence': ('research_references',
        'Use only information-need IDs from the supplied plan and selected evidence IDs; preserve real gaps instead of inventing citations.'),
    'Irrelevant evidence cannot support external claims': ('research_relevance',
        'Do not cite evidence you assessed IRRELEVANT for an external finding; qualify genuine insufficiency instead.'),
    'Refinement references unavailable information need': ('research_refinement',
        'Refinement queries must name an existing plan information need and a real remaining gap.'),
    'Complete research must cover information needs': ('research_coverage',
        'COMPLETE requires coverage of supplied needs. Return an honest incomplete report when coverage is missing.'),
    'External information needs require cited external findings': ('research_coverage',
        'External needs require actual selected external evidence, not hypotheses relabelled as verified findings.'),
    'Declared creative claim not present in draft': ('claim_span',
        'Each draft.claims[].text must be an exact substring of draft.text or draft.image_prompt. '
        'Use actual placeholder spans for unknown facts. Do not invent a fact or omit a real factual claim to pass.'),
    'Creative user fact lacks supplied provenance': ('user_fact_provenance',
        'USER_FACT requires an existing supplied fact_name and the supplied value in the exact claim span. '
        'Qualify or omit unsupported assertions; never invent provenance.'),
    'Creative reference unavailable': ('creative_reference',
        'Use only supplied evidence IDs for actual supporting evidence; qualify unsupported claims.'),
    'Creative image prompt without active image task': ('image_authorization',
        'Return an empty image_prompt unless the assigned tasks explicitly include image.'),
    'Unauthorized image request': ('image_authorization',
        'Return an empty draft.image_prompt unless the assigned tasks explicitly include image.'),
    'Strategy cites unavailable evidence': ('strategy_reference',
        'Use only supplied evidence IDs and preserve genuine uncertainty.'),
    'Unsupported feasibility claim': ('strategy_feasibility',
        'Do not label an over-budget option or an option with unknown costs FEASIBLE. Preserve all costs and uncertainty.'),
    'Completed strategy needs a selected option': ('strategy_selection',
        'DELIVER requires a genuine selected feasible option; if none is justified, express the actual incomplete intent.'),
    'Do not repeat already completed Research support; qualify limitations or ask user': ('repeat_research_support',
        'Research is already completed in the supplied context. Use its limitations or ask the user when genuinely necessary.'),
    'Review references unavailable evidence': ('review_reference',
        'Use only supplied evidence IDs; do not invent supporting facts.'),
    'Addressed issues must refer to actual prior review feedback': ('review_issue_identity',
        'Use only issue IDs from actual prior revision feedback in addressed_issue_ids.'),
    'An unresolved blocking issue cannot be marked addressed': ('review_issue_unresolved',
        'Keep unresolved blocking issues open; do not mark them addressed or approve an unresolved proposal.'),
    'Revision target does not own the bound proposal': ('revision_owner',
        'Revision target must own the supplied proposal. Do not invent an owner or correction.'),
    'Reviewer cost has no user-stated provenance': ('cost_provenance',
        'Do not label a new or modified estimate USER_STATED. Preserve amounts, provenance, and unknowns.'),
    'Acceptance contradicts financial guard': ('financial_acceptance',
        'Do not approve over-cap or unknown-cost proposals. Preserve real costs; choose a justified verdict and next action.'),
    'Support must target additional work and an assigned affected task': ('support_target',
        'Request only additional work for an assigned affected task, not the current task itself.')
}


def role_guard_diagnostic(exc, category):
    # Exact matches only, no arbitrary exception text leaves the process.
    hint = ROLE_GUARD_REPAIR.get(str(exc)) if type(exc) is ValueError else None
    errors = [] if hint is None else [{'code':'value_error', 'path':[], 'category':category,
                                      'constraint':hint[0], 'repair_instruction':hint[1]}]
    return {'outcome':'invalid', 'category':category, 'errors':errors}


def role_repair_feedback(validation):
    instructions = []
    for error in validation['errors']:
        if error.get('repair_instruction'):
            instructions.append(error['repair_instruction'])
            continue
        hint = ROLE_REPAIR_HINTS.get(error['code'])
        if hint:
            instructions.append('Schema path ' + json.dumps(error['path'],ensure_ascii=False) + ': ' + hint)
    return ' '.join(dict.fromkeys(instructions))


ROLE_REPAIR_CHECKS = {
    'creative': ('Check every draft.claims entry is an object whose text is an exact draft span; '
                 'use actual placeholder spans, not paraphrases or unsupported business assertions. '
                 'Do not invent facts or omit material factual claims. Only assigned image tasks permit image_prompt. '
                 'Give an actual nonempty termination_reason.'),
    'strategy': ('SUFFICIENT requires decision.selected_option_id matching an existing non-INFEASIBLE option, '
                 'empty plan.unknowns, empty assessment.issues and null research_support. '
                 'Preserve gaps. Use CONDITIONAL for a usable draft with unresolved issues or BLOCKING '
                 'with an incomplete intent when gaps prevent a decision. Never invent a selection or evidence.'),
    'risk_cost': ('Keep verdict, revision ownership, issue IDs, cost provenance, and incomplete action consistent. '
                  'Never approve unresolved financial or safety issues.')
}


PRODUCT_ADDENDA = {'strategy': 'product_strategy_v1.txt', 'risk_cost': 'product_risk_cost_v1.txt',
                   'creative': 'product_creative_v1.txt', 'coordinator': 'product_coordinator_v1.txt',
                   'research': 'product_research_v1.txt'}


class LiveProvider:
    mode='live'
    require_specialist_reports = True
    def __init__(self, max_api_calls=None, max_completion_tokens=None, provider=None, min_request_interval_seconds=0):
        if max_api_calls is not None and (not isinstance(max_api_calls, int) or isinstance(max_api_calls, bool) or max_api_calls < 0):
            raise ValueError('API call limit must be nonnegative')
        if max_completion_tokens is not None and (not isinstance(max_completion_tokens, int) or isinstance(max_completion_tokens, bool) or max_completion_tokens <= 0):
            raise ValueError('Completion token limit must be positive')
        if (isinstance(min_request_interval_seconds, bool) or not isinstance(min_request_interval_seconds, (int, float))
                or not math.isfinite(min_request_interval_seconds) or min_request_interval_seconds < 0):
            raise ValueError('Request interval must be finite and nonnegative')
        self.name = (provider or os.getenv('LLM_PROVIDER', 'openai')).strip().lower()
        endpoints = {
            'openai': ('https://api.openai.com/v1', 'gpt-4o-mini'),
            'groq': ('https://api.groq.com/openai/v1', 'openai/gpt-oss-120b'),
            'gemini': ('https://generativelanguage.googleapis.com/v1beta/openai', 'gemini-3.1-flash-lite'),
        }
        if self.name not in endpoints:
            raise ValueError('Live provider must be openai, groq or gemini')
        self.base_url, default_model = endpoints[self.name]
        self.key = os.getenv(self.name.upper() + '_API_KEY', '')
        self.model = os.getenv(self.name.upper() + '_MODEL', default_model)
        self.image_model=os.getenv('OPENAI_IMAGE_MODEL','gpt-image-2.6-flare')  # gpt-image-1 shut down 2026-10-23
        self.search_key=os.getenv('TAVILY_API_KEY','')
        # Set false for an explicitly selected legacy model without schema support.
        self.schema_enforcement = self.name != 'openai' or os.getenv('OPENAI_SCHEMA_ENFORCEMENT','true').lower() != 'false'
        self.research_plan_schema_mode='strict'
        self.schema_modes={}
        self.interface_version='legacy'
        self._decision_binding=None
        self.bind_legacy_context=True
        self.max_api_calls = max_api_calls
        self.max_completion_tokens = max_completion_tokens
        self.call_records = []
        self.stopped = None
        self.min_request_interval_seconds = min_request_interval_seconds
        self._last_request_start = None
        # App Live turns only (marketing_team.live_config); None keeps historical behaviour.
        self.pacer = None
        self.compact_payload = None
        self.request_options = {}
        self.research_limits = None
        self.search_options = {}
        self.product_rules = False
        self._last_response_at = None

    def _completion(self, payload, attempt, schema_name):
        if self.stopped is not None:
            raise ProviderStopped('Provider stopped; start a new run after resolving the failure',
                                  category=self.stopped.category, status=self.stopped.status,
                                  retry_after=self.stopped.retry_after,
                                  rate_limit_headers=self.stopped.rate_limit_headers,
                                  schema_details=self.stopped.schema_details)
        if self.max_api_calls is not None and len(self.call_records) >= self.max_api_calls:
            raise CallBudgetExceeded('Configured API call limit reached')
        pacing_wait_ms = 0
        if self._last_request_start is not None and self.min_request_interval_seconds:
            remaining = self.min_request_interval_seconds - (time.monotonic() - self._last_request_start)
            while remaining > 0:
                wait_start = time.monotonic()
                time.sleep(remaining)
                pacing_wait_ms += (time.monotonic() - wait_start) * 1000
                remaining = self.min_request_interval_seconds - (time.monotonic() - self._last_request_start)
        pacer_tokens = None
        if self.pacer is not None:
            headers = self.call_records[-1].get('rate_limit_headers') if self.call_records else None
            try:
                key = 'max_tokens' if 'max_tokens' in payload else 'max_completion_tokens'
                fitted = self.pacer.fit_completion(payload, payload.get(key, self.max_completion_tokens), headers)
                if fitted is not None and key in payload and fitted != payload[key]:
                    # Lower this request's completion cap so it fits the per-minute token limit.
                    payload[key] = fitted
                pacer_tokens, waited = self.pacer.before(payload, fitted, headers, self._last_response_at)
            except ProviderError as exc:
                # Not sent. Later calls in this turn would face the same limit.
                self.stopped = exc
                raise
            pacing_wait_ms += waited * 1000
        record = {'attempt':attempt + 1, 'schema':schema_name, 'outcome':'provider_error',
                  'provider':self.name, 'model':clean(self.model),
                  'phase':'initial' if attempt == 0 else 'repair', 'response_received':False,
                  'pacing_wait_ms':round(pacing_wait_ms, 3), 'rate_limit_headers':{},
                  'latency_ms':None, 'usage':None}
        if pacer_tokens is not None:
            record['pacing_tokens_counted'] = pacer_tokens
            record['completion_cap'] = payload.get('max_completion_tokens', payload.get('max_tokens'))
        wire = payload.get('response_format', {}).get('json_schema', {}).get('schema')
        if wire is not None:
            record['schema_mode'] = ('strict' if payload['response_format']['json_schema']['strict'] else 'best-effort')
            record['schema_sha256'] = hashlib.sha256(json.dumps(
                wire, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.call_records.append(record)
        self._last_request_start = time.monotonic()
        start = time.perf_counter()
        try:
            data = post(self.base_url + '/chat/completions', self.key, payload)
            record['response_received'] = True
            record['rate_limit_headers'] = getattr(data, 'rate_limit_headers', {})
            record['response_model'] = clean(data.get('model')) if isinstance(data, dict) and isinstance(data.get('model'), str) else None
            usage = data.get('usage') if isinstance(data, dict) else None
            if isinstance(usage, dict):
                observed = {name:usage.get(name) for name in ('prompt_tokens','completion_tokens','total_tokens')}
                if all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in observed.values()):
                    record['usage'] = observed
            if self.pacer is not None:
                self._last_response_at = self.pacer.clock()
                self.pacer.after(record['usage'])
            return data, record
        except ProviderError as exc:
            record['diagnostic'] = exc.diagnostic()
            if self.product_rules and getattr(exc, 'generation_failure', None):
                record['generation_failure'] = exc.generation_failure
            if self.product_rules and getattr(exc, 'model_blocked', ''):
                record['model_blocked'] = exc.model_blocked
            record['rate_limit_headers'] = exc.rate_limit_headers
            if self.pacer is not None:
                self._last_response_at = self.pacer.clock()
            if (exc.category in ('authentication', 'quota', 'rate_limit', 'unsupported_model', 'schema', 'cloudflare_1010')
                    and not self._failed_generation(exc)):
                # No automatic retry, sleep, or provider fallback. In particular, a 429
                # stops this instance even after Retry-After, avoiding daily-quota loops.
                self.stopped = exc
            raise
        finally:
            record['latency_ms'] = round((time.perf_counter() - start) * 1000, 3)

    def _failed_generation(self, exc):
        """App turns only: Groq could not finish one JSON answer. The key, model and schema still work,
        so this call may use its single repair and the other agents may continue."""
        return (self.product_rules and self.name == 'groq' and exc.category == 'schema'
                and (exc.schema_details or {}).get('schema_failure_kind') == 'constrained_generation_failure')

    def _may_resend(self, exc):
        """App turns only: no usable answer arrived, for a reason that one more request can fix."""
        return self._failed_generation(exc) or (self.product_rules and not isinstance(exc, ProviderStopped)
                                                and exc.category in ('server', 'network', 'response'))

    def structured_bound(self, instructions, payload, schema, *, state, group):
        """Bind a snapshot outside the model payload; restore it even on quota failure."""
        previous = self._decision_binding
        self._decision_binding = (state.model_copy(deep=True), list(group or []))
        try:
            return self.structured(instructions, payload, schema)
        finally:
            self._decision_binding = previous

    def structured(self, instructions, payload, schema):
        from .decisions import ROLE_SCHEMAS, INTERFACE_VERSION, ADAPTER_VERSION, specialist_role, adapt_decision
        from .supervisor import CoordinatorDecisionV2, adapt_supervisor, REPAIR as SUPERVISOR_REPAIR
        from .product_output import OutputRuleError, explain
        role = specialist_role(schema, payload) if self.interface_version in (INTERFACE_VERSION, 'supervisor-v2') else None
        canonical_schema = schema
        legacy_role = specialist_role(schema, payload) if not role and self._decision_binding else None
        if role:
            schema = ROLE_SCHEMAS[role]
            instructions = (Path(__file__).with_name('prompts') / (role + '_decision_v1.txt')).read_text()
        product_role = (role or legacy_role) if self.product_rules else None
        if self.product_rules and schema in (CoordinatorDecisionV2, ResearchPlan, ResearchReport):
            product_role = 'coordinator' if schema is CoordinatorDecisionV2 else 'research'
        if product_role in PRODUCT_ADDENDA:
            # Versioned product addendum, appended only when the app enables product rules.
            instructions += '\n' + (Path(__file__).with_name('prompts') / PRODUCT_ADDENDA[product_role]).read_text()
        adapted = (groq_specialist_schema(schema, payload)
                   if self.name == 'groq' and self.schema_enforcement else None)
        if adapted is None and self.name == 'groq' and self.schema_enforcement:
            adapted = groq_coordinator_schema(schema,payload)
        wire_schema = adapted if adapted is not None else strict_schema(schema)
        if product_role == 'strategy' and role:
            # The model states quantities and unit prices; product_output computes every amount.
            from .plan_numbers import hint, with_calculation
            wire_schema = with_calculation(wire_schema)
            instructions += '\n' + hint(payload)
        if product_role == 'risk_cost' and role:
            from .plan_numbers import review_lines
            lines = review_lines(payload)
            if lines:
                instructions += '\nFigures computed by the application; use them and state no other profit, loss or break-even figure: ' + ' '.join(lines)
        owners = None
        if role == 'risk_cost' and self._decision_binding and self._decision_binding[0] is not None:
            from .decisions import revision_owners
            owners = sorted(b.value for b in revision_owners(self._decision_binding[0]))
            if owners:
                wire_schema['$defs']['RevisionRequest']['properties']['target'] = {
                    'type': 'string', 'enum': owners}
                instructions += '\nFor REVISION_REQUIRED, revision.target must be one of: ' + ', '.join(owners)
            else:
                instructions += '\nNo proposal owner exists. Do not request revision.'
        if schema is Analysis and (payload.get('user_context') or {}).get('budget_vnd') is not None:
            instructions += '\n' + BUDGET_ORDER
        # Explicit per-schema modes only; failures never change the selected mode.
        schema_mode = (self.schema_modes.get(schema.__name__,
            self.research_plan_schema_mode if schema is ResearchPlan else 'strict')
            if self.name == 'groq' else 'strict')
        response_format = ({'type':'json_schema','json_schema':{'name':schema.__name__,
                            'strict':schema_mode == 'strict',
                            'schema':wire_schema}} if self.schema_enforcement
                           else {'type':'json_object'})
        if self.name == 'gemini':
            # Nested role schemas contain constraints outside Gemini's JSON Schema subset.
            # Send the full contract as instructions and validate the response locally.
            response_format = {'type':'json_object'}
        schema_instruction = (' Return only a JSON object matching the response_format schema, including every field.'
            if (adapted is not None or role) and self.name != 'gemini' else
            ' Return only a JSON object matching this schema, including all fields: ' + json.dumps(wire_schema,ensure_ascii=False))
        # App Live turns on Groq may send a smaller copy; validators below keep the full payload.
        wire_payload = self.compact_payload(payload) if role and self.compact_payload else payload
        messages = [{'role':'system','content':instructions + schema_instruction},
                    {'role':'user','content':json.dumps(clean(wire_payload),ensure_ascii=False)}]
        # One semantic repair as before. App turns may also resend once when no finished answer arrived,
        # so one call uses at most three requests.
        attempt, sent, resent = 0, 0, False
        prepared = {**payload, 'proposal_owners': owners} if owners is not None else payload
        resend_note = ('The previous attempt did not produce a finished JSON object. Return one complete valid JSON object '
                       'that matches the schema. Keep every text field short and do not repeat the input. '
                       'Do not invent missing information.')
        def relax():
            # Constrained decoding may fail; the local validators check the complete contract in either mode.
            if response_format['type'] != 'json_schema':
                return response_format
            return {**response_format, 'json_schema': {**response_format['json_schema'], 'strict': False}}
        while True:
            # Authentication, quota, rate-limit failures and refusals are not repaired or retried here.
            request = {'model':self.model,'response_format':response_format,'messages':messages, **self.request_options}
            if self.max_completion_tokens is not None:
                request['max_tokens' if self.name == 'gemini' else 'max_completion_tokens'] = self.max_completion_tokens
            try:
                data, record = self._completion(request, sent, schema.__name__)
                sent += 1
            except ProviderError as exc:
                sent += 1
                if resent or not self._may_resend(exc):
                    raise
                resent = True
                if exc.category == 'network' and self.pacer is not None:
                    self.pacer.sleep(NETWORK_WAIT_SECONDS)  # A short outage is often over by then; still one resend only.
                if self._failed_generation(exc):
                    response_format = relax()
                    messages.append({'role': 'user', 'content': resend_note})
                continue
            if self.name == 'gemini':
                record['schema_mode'] = 'json-object-local-validation'
                record['schema_sha256'] = hashlib.sha256(json.dumps(
                    wire_schema, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            if role:
                record.update(interface_version=INTERFACE_VERSION, adapter_version=ADAPTER_VERSION,
                    canonical_schema=canonical_schema.__name__,
                    prompt_sha256=hashlib.sha256(instructions.encode()).hexdigest())
            failure_category = 'response_envelope'
            try:
                choice = data['choices'][0]
                message = choice['message']
                finish_reason = choice.get('finish_reason')
                record['finish_reason'] = finish_reason if finish_reason in (None, 'stop', 'length', 'content_filter', 'tool_calls', 'function_call') else 'other'
                if not isinstance(message, dict):
                    raise ValueError('Invalid message envelope')
                if message.get('refusal'):
                    record['outcome'] = 'refused'
                    record['validation'] = {'outcome':'not_validated', 'category':'refusal', 'errors':[]}
                    raise ProviderError('Provider refused structured request', category='refusal')
                if choice.get('finish_reason') == 'content_filter':
                    record['outcome'] = 'filtered'
                    record['validation'] = {'outcome':'not_validated', 'category':'refusal', 'errors':[]}
                    raise ProviderError('Provider filtered structured request', category='refusal')
                if choice.get('finish_reason') not in (None, 'stop'):
                    failure_category = 'completion_truncated' if finish_reason == 'length' else 'completion_incomplete'
                    raise ValueError('Incomplete model output')
                content = message.get('content')
                if not isinstance(content, str) or not content.strip():
                    failure_category = 'empty_response'
                    raise ValueError('Missing model content')
                if self.product_rules:
                    content = self._prepared_content(schema.__name__, content, prepared, record, attempt, wire_schema)
                result = schema.model_validate_json(content, context={'llm':True})
                if schema is CoordinatorDecisionV2:
                    record['raw_coordinator_decision'] = clean(json.loads(content))
                    projection = adapt_supervisor(result, payload)
                    record.update(coordinator_interface='supervisor-v2',
                        canonical_analysis=projection.analysis.model_dump(mode='json'),
                        prompt_sha256=hashlib.sha256(instructions.encode()).hexdigest())
                if schema is Analysis:
                    failure_category = 'semantic_validation'
                    validate_coordinator_context(result, payload)
                if schema is Analysis and conflicts_with_budget_review(result, payload):
                    failure_category = 'semantic_validation'
                    raise ValueError('Budget review dependency cycle')
                if role:
                    record['raw_decision'] = result.model_dump(mode='json')
                    binding = self._decision_binding or (None, None)
                    failure_category = 'adapter_validation'
                    result = adapt_decision(result, payload, state=binding[0], group=binding[1])
                    record['canonical_mapped_output'] = result.model_dump(mode='json')
                    if binding[0] is not None and binding[1] is not None:
                        from .specialists import validate_bound_specialist
                        failure_category = 'contextual_validation'
                        validate_bound_specialist(self, binding[0], binding[1], role, result)
                        record['contextual_validation'] = {'outcome':'valid','category':None,'role':role}
                elif legacy_role:
                    from .specialists import validate_bound_specialist
                    binding = self._decision_binding
                    failure_category = 'contextual_validation'
                    validate_bound_specialist(self, binding[0], binding[1], legacy_role, result)
                    record['handoff_validation'] = {'outcome':'valid','role':legacy_role,'version':'legacy-bound-v2'}
                elif schema is ResearchReport and payload.get('plan') is not None:
                    from .research import validate_references
                    failure_category = 'contextual_validation'
                    plan = ResearchPlan.model_validate(payload['plan'])
                    evidence = {r['id']:ResearchEvidence.model_validate(r) for r in payload.get('evidence', [])}
                    validate_references(result, plan, evidence)
                    from .grounding import validate_research_grounding
                    validate_research_grounding(result)
                    record['research_context_validation'] = {'outcome':'valid','version':'research-bound-v2'}
                record['outcome'] = 'valid'
                record['validation'] = {'outcome':'valid', 'category':None, 'errors':[]}
                return result
            except (ValidationError, ValueError, KeyError, IndexError, TypeError) as exc:
                record['outcome'] = 'invalid_output'
                unfinished = failure_category in ('completion_truncated', 'completion_incomplete', 'empty_response') or (
                    isinstance(exc, ValidationError) and exc.errors(include_url=False, include_input=False)[0]['type'] == 'json_invalid')
                if isinstance(exc, OutputRuleError):
                    record['validation'] = exc.validation()
                elif schema is Analysis and type(exc) is ValueError and str(exc) == 'Budget review dependency cycle':
                    record['validation'] = {'outcome':'invalid', 'category':failure_category, 'errors':[
                        {'code':'value_error', 'path':['boxes'], 'category':failure_category,
                         'constraint':'budget_review_order', 'repair_instruction':BUDGET_ORDER}]}
                elif schema is Analysis and type(exc) is ValueError and str(exc) in CONTEXT_REPAIR:
                    constraint, instruction = CONTEXT_REPAIR[str(exc)]
                    record['validation'] = {'outcome':'invalid', 'category':'semantic_validation', 'errors':[
                        {'code':'value_error', 'path':[], 'category':'semantic_validation',
                         'constraint':constraint, 'repair_instruction':instruction}]}
                elif schema is CoordinatorDecisionV2 and type(exc) is ValueError and str(exc) in SUPERVISOR_REPAIR:
                    record['validation'] = {'outcome':'invalid', 'category':'semantic_validation', 'errors':[
                        {'code':'value_error', 'path':[], 'category':'semantic_validation',
                         'constraint':'supervisor_context', 'repair_instruction':SUPERVISOR_REPAIR[str(exc)]}]}
                elif (role or legacy_role or schema is ResearchReport) and failure_category in ('adapter_validation','contextual_validation'):
                    record['validation'] = role_guard_diagnostic(exc, failure_category)
                    if self.product_rules:
                        explain(exc, record['validation'])
                    if failure_category == 'contextual_validation':
                        record['contextual_validation'] = {'outcome':'invalid','category':failure_category,'role':role}
                        # Unknown runtime/integrity failures remain fail-closed; do not
                        # spend a model repair on a defect with no actionable model hint.
                        if not record['validation']['errors']:
                            raise
                else:
                    record['validation'] = validation_diagnostic(exc, wire_schema) if isinstance(exc, ValidationError) else {
                        'outcome':'invalid','category':failure_category,'errors':[]}
                if self.product_rules:
                    explain(exc, record['validation'])
                if self.product_rules and self.name == 'groq':
                    response_format = relax()
                    if unfinished and not resent:
                        # Nothing to repair in a cut-off answer: ask again and keep the semantic repair.
                        resent = True
                        messages.append({'role': 'user', 'content': resend_note})
                        continue
                if attempt:
                    raise ProviderError('Invalid structured output after one repair', category='structured_output') from None
                contract_feedback = ' '.join(dict.fromkeys(
                    error['repair_instruction'] for error in record['validation']['errors']
                    if error.get('repair_instruction')))
                if schema is CoordinatorDecisionV2 or self.product_rules:
                    contract_feedback = role_repair_feedback(record['validation'])
                if role:
                    feedback = role_repair_feedback(record['validation'])
                    checks = ROLE_REPAIR_CHECKS[role]
                    contract_feedback = feedback if checks in feedback else feedback + ' ' + checks
                    if role == 'creative':
                        # A repair is a fresh response, not a patch to the rejected object.
                        contract_feedback += ' Required keys for the full replacement: ' + '; '.join(
                            name + ': ' + ', '.join(model.model_fields)
                            for name, model in [('root', schema)] + [
                                (key, schema.model_fields[key].annotation)
                                for key in ('action', 'plan', 'draft', 'assessment')])
                # Do not echo untrusted output, validation values, or provider error bodies.
                messages.append({'role':'user','content':
                    'The previous response failed JSON, schema, or semantic validation. '
                    'Re-evaluate the original request and return a complete valid JSON object. '
                    + ('Follow the decision intent and the actual response_format fields. ' if role else
                       'Include objectives and reasons for active requirements; obey feedback contracts. ')
                    + 'Do not invent missing information. This is the only repair attempt.'
                    ' Preserve supported decisions where possible; correct contract violations and return the complete object.'
                    + (' ' + contract_feedback if contract_feedback else '')})
                attempt = 1
    @staticmethod
    def _prepared_content(schema_name, content, payload, record, attempt, wire_schema):
        """Product rules only: see product_output. The original output stays in the call record."""
        from .answer_shape import fit_shape, parse
        from .product_output import prepare_output
        try:
            original = parse(content)
        except ValueError:
            return content
        # Kept for every answer, also a rejected one, so a real run can be replayed offline.
        record['model_output'] = clean(original)
        # Packaging first, then content rules, which stay as strict as before.
        output, changes = fit_shape(json.loads(json.dumps(original)), wire_schema)
        record['output_changes'] = clean(changes)
        changes = changes + prepare_output(schema_name, output, payload, last_attempt=bool(attempt))
        record['output_changes'] = clean(changes)
        if not changes:
            del record['output_changes']
        if output == original:
            return json.dumps(original, ensure_ascii=False)
        return json.dumps(output, ensure_ascii=False)

    def search(self, query):
        return self.search_limited(query, 4)

    def search_limited(self, query, max_results):
        from .external_tools import TavilySearch
        return TavilySearch(self.search_key, self.search_options).search_limited(query, max_results)
    def image(self,prompt,folder):
        if self.name != 'openai':
            raise ProviderError(self.name.title() + ' image generation is unavailable', category='unsupported_capability')
        data=post('https://api.openai.com/v1/images/generations',self.key,{'model':self.image_model,'prompt':redact(prompt),'size':'1024x1024','n':1})
        path=Path(folder)/(uuid.uuid4().hex+'.png'); path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(base64.b64decode(data['data'][0]['b64_json']))
        return str(path)

class MockProvider:
    mode='mock'
    name='mock'
    def structured(self, instructions, payload, schema):
        # Explicit deterministic fixtures; the engine still plans/tools/validates normally.
        from .research_fixtures import mock_research
        return mock_research(payload, schema)
    def search(self,query):
        return [{'title':'DEMO fixture – not a real market source','url':'','snippet':'Synthetic example: a coffee shop may test a limited student offer during quiet hours. No current market claim.'}]
    def image(self,prompt,folder):
        from PIL import Image, ImageDraw
        path=Path(folder)/(uuid.uuid4().hex+'.png'); path.parent.mkdir(parents=True,exist_ok=True)
        im=Image.new('RGB',(768,768),'#f4e5cf'); d=ImageDraw.Draw(im)
        d.ellipse((225,170,560,505),fill='#6f4430'); d.ellipse((250,195,535,480),fill='#bd936f'); d.ellipse((285,230,500,445),fill='#4c3027')
        d.text((40,40),'DEMO / MOCK IMAGE',fill='#35231c'); d.text((40,650),'COFFEE CONCEPT - NOT AI GENERATED',fill='#35231c')
        im.save(path); return str(path)


class OpenAIProvider(LiveProvider):
    def __init__(self, **kwargs):
        super().__init__(provider='openai', **kwargs)


class GroqProvider(LiveProvider):
    def __init__(self, **kwargs):
        super().__init__(provider='groq', **kwargs)


def create_provider(name=None, **kwargs):
    selected = (name or os.getenv('LLM_PROVIDER', 'openai')).strip().lower()
    if selected == 'mock':
        provider = MockProvider()
    elif selected == 'openai':
        provider = OpenAIProvider(**kwargs)
    elif selected == 'groq':
        provider = GroqProvider(**kwargs)
    elif selected == 'gemini':
        provider = LiveProvider(provider='gemini', **kwargs)
    else:
        raise ValueError('Unknown LLM_PROVIDER; choose mock, openai, groq or gemini')
    provider.interface_version = 'supervisor-v2'
    return provider
