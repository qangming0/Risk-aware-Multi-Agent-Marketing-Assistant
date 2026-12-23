"""Prepare model output for the unchanged validators (Live turns with product rules only).

Three rules keep this honest:
- A user fact is always stored in the user's own words. A value whose numbers differ from the
  user's message is never accepted.
- Other corrections only lower a claim (COMPLETE to PARTIAL, USER_STATED to ESTIMATE), fix a
  label that has one possible value, or make the plan wait for the research the user asked for. Findings, amounts and gaps are never deleted or invented.
- Every change is written to the call record, next to the model's original output.
With product rules off nothing here is called, so recorded experiments stay reproducible.
"""
from decimal import Decimal
import re

from .grounding import monetary_value, normalized
from .product import fold

_NUMBER = re.compile(r'(\d{1,2})\s*(?:h|:)\s*(\d{2})(?!\d)'
                     r'|(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(%|trieu\b|tr\b|nghin\b|ngan\b|k\b|million\b|thousand\b)?')
_SCALE = {'trieu': 1000000, 'tr': 1000000, 'million': 1000000, 'nghin': 1000, 'ngan': 1000, 'k': 1000, 'thousand': 1000}
_STOPWORDS = frozenset('va cua o tai la co cho mot cac nhung the and of a at in on is per'.split())


class FactBindingError(ValueError):
    """Facts at these positions do not match the user's message."""
    def __init__(self, indexes):
        super().__init__('Supervisor fact differs from the user message')
        self.indexes = list(indexes)

    def validation(self):
        return {'outcome': 'invalid', 'category': 'semantic_validation', 'errors': [
            {'code': 'value_error', 'path': ['facts', index, 'value'], 'category': 'semantic_validation',
             'constraint': 'user_fact_binding', 'repair_instruction':
                 f'facts[{index}].value does not match what the user wrote for that item. Copy the value '
                 "character by character from the user's message: same digits, separators, unit and language. "
                 'Do not translate, convert or reformat it. If the user did not state it, remove the fact.'}
            for index in self.indexes]}


def numbers(text):
    """Numeric values in a text, whatever the separators or scale: '12.000 đồng' equals '12,000 VND'."""
    found = set()
    for hour, minute, number, unit in _NUMBER.findall(fold(text)):
        if hour:
            found.add(('', Decimal(hour)))
            if int(minute):
                found.add(('', Decimal(minute)))
            continue
        if re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+', number) and unit not in ('trieu', 'tr', 'million'):
            value = Decimal(re.sub(r'[.,]', '', number))
        else:
            value = Decimal(number.replace(',', '.')) if number.count('.') + number.count(',') < 2 else Decimal(
                re.sub(r'[.,]', '', number))
        found.add(('%' if unit == '%' else '', (value * _SCALE.get(unit, 1)).normalize()))
    return found


def _words(text):
    return {w for w in re.findall(r'[a-z]+', fold(text)) if w not in _STOPWORDS}


def _statements(text):
    """(label, value, whole statement) spans copied from the user's message."""
    rows = []
    for line in re.split(r'[\r\n;]+|(?<=[^\d])[.!?](?=\s|$)|(?<=\d)[.!?](?=\s|$)', text):
        line = line.strip().rstrip('.!?').strip()
        if not line:
            continue
        label, colon, value = line.partition(':')
        if colon and value.strip() and len(label) <= 60 and not re.search(r'\d$', label):
            rows.append((label.strip(), value.strip(), line))
            continue
        for part in re.split(r',\s+', line):
            rows.append(('', part.strip(), part.strip()))
        if ', ' in line:
            rows.append(('', line, line))
    return rows


def _overlap(a, b):
    return len(a & b) / len(a) if a else 0.0


def bind_fact(name, value, text):
    """The user's own words for this fact, or None when the message does not support it."""
    rows = _statements(text)
    wanted, name_words, value_words = numbers(value), _words(name), _words(value)
    label_score = {row: max(_overlap(_words(row[0]), name_words), _overlap(name_words, _words(row[0])))
                   for row in rows if row[0]}
    best = max(label_score.values(), default=0)
    labelled = [row for row in rows if best >= 0.6 and label_score.get(row) == best]
    if labelled:
        # The user labelled this item: only that line can support it.
        for row in labelled:
            if wanted and wanted <= numbers(row[1]):
                return value if value.casefold() in row[1].casefold() else row[1]
            if not wanted and (_overlap(value_words, _words(row[1])) >= 0.5 or value.casefold() in row[1].casefold()):
                return value if value.casefold() in row[1].casefold() else row[1]
        if wanted or len(labelled) == 1 and numbers(labelled[0][1]):
            return None
    if value.casefold() in text.casefold():
        return value
    candidates = []
    for label, content, whole in rows:
        have = _words(whole)
        if wanted:
            # A shared word is needed, unless the amount is large enough to identify one statement.
            shared = (name_words | value_words) & have
            if wanted <= numbers(content) and (shared or max(n for _, n in wanted) >= 1000):
                candidates.append((len(shared), -len(whole), whole))
        elif _overlap(value_words, have) >= 0.75 and len(value_words) > 1:
            candidates.append((_overlap(value_words, have), -len(whole), whole))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    if wanted and len(candidates) > 1 and candidates[0][0] == candidates[1][0] and \
            candidates[0][2] not in candidates[1][2] and candidates[1][2] not in candidates[0][2]:
        return None
    return candidates[0][2]


def bind_user_facts(output, payload, *, last_attempt):
    """Replace each fact value with the user's words; reject what the message does not support."""
    text = '\n'.join([payload.get('query', ''), *(h.get('query', '') for h in payload.get('history', []))])
    context = {fold(f['name']).strip(): f for f in (payload.get('user_context') or {}).get('facts', []) if f.get('value')}
    previous = [f for f in (payload.get('previous_brief') or {}).get('facts', []) if f.get('value')]
    known = {fold(f['name']).strip(): f['value'] for f in previous}
    by_value = {normalized(f['value']): f['name'] for f in previous}
    facts, failed, changes = [], [], []
    for index, fact in enumerate(output.get('facts') or []):
        if not isinstance(fact, dict) or not all(isinstance(fact.get(k), str) for k in ('name', 'value')):
            return []  # The schema validator reports the shape.
        key = fold(fact['name']).strip()
        if key in context or known.get(key) == fact['value']:
            facts.append(fact)
            continue
        value = bind_fact(fact['name'], fact['value'], text)
        if value is None:
            failed.append(index)
            continue
        value = value.rstrip(' .;,') or value
        name = by_value.get(normalized(value), fact['name'])
        if value != fact['value'] or name != fact['name']:
            changes.append(f'facts[{index}] stored in the user\'s own words')
        facts.append({**fact, 'name': name, 'value': value})
    if failed and not last_attempt:
        raise FactBindingError(failed)
    changes += [f'facts[{index}] rejected: not supported by the user message' for index in failed]
    # Lines the user wrote as "Label: value" are never lost because of a model mistake.
    stored = {normalized(f['value']) for f in facts} | {normalized(f['value']) for f in previous}
    names = {fold(f['name']).strip() for f in facts} | set(context) | set(known)
    for label, value, _ in _statements(payload.get('query', '')):
        if not label or fold(label).strip() in names or fold(label).startswith('ngan sach'):
            continue
        if any(normalized(value) in v or v in normalized(value) for v in stored):
            continue
        facts.append({'name': label, 'value': value})
        names.add(fold(label).strip())
        stored.add(normalized(value))
        changes.append('Added a labelled line from the user message: ' + label)
    unique, seen, budget = [], set(), False
    for fact in facts:
        key = fold(fact['name']).strip()
        if key.startswith('ngan sach') and key not in context:
            # budget_vnd holds the amount; one quoted budget line is enough.
            if budget:
                changes.append('Repeated budget fact dropped')
                continue
            budget = True
        if key not in seen:
            seen.add(key)
            unique.append(fact)
    output['facts'] = unique
    return changes


def _plan_uses_research(output):
    """When both are selected, the plan must wait for the research and cite it."""
    tasks = {t.get('task'): t for t in output.get('tasks') or [] if isinstance(t, dict)}
    if 'research' in tasks and tasks.get('strategy', {}).get('needs_evidence') is False:
        tasks['strategy']['needs_evidence'] = True
        return ['Strategy set to use the requested research']
    return []


def _synonyms(value):
    """MEDIUM and MODERATE are the same level under two field names."""
    changes = 0
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ('likelihood', 'confidence') and item == 'MEDIUM':
                value[key], changes = 'MODERATE', changes + 1
            elif key in ('severity', 'level') and item == 'MODERATE':
                value[key], changes = 'MEDIUM', changes + 1
            else:
                changes += _synonyms(item)
    elif isinstance(value, list):
        changes = sum(_synonyms(item) for item in value)
    return changes


def _user_facts(payload):
    return [i for i in payload.get('information') or [] if i.get('origin') == 'USER' and
            i.get('verification') == 'USER_STATED' and i.get('value')]


def _estimate_unproven_costs(costs, supplied):
    changed = 0
    for cost in costs or []:
        if cost.get('basis') == 'USER_STATED' and not supplied(cost):
            cost['basis'] = 'ESTIMATE' if cost.get('amount_vnd') is not None else 'UNKNOWN'
            changed += 1
    return changed


def _research_report(output, payload):
    changes = []
    if output['next_queries'] and not output['additional_research_justified']:
        output['next_queries'] = []
        changes.append('Unjustified next_queries dropped')
    if output['completion'] == 'COMPLETE':
        needs = (payload.get('plan') or {}).get('needs') or []
        relevant = {a['evidence_id'] for a in output['evidence_assessments'] if a['relevance'] == 'RELEVANT'}
        external = [f for f in output['findings'] if f['kind'] == 'EXTERNAL']
        covered = {n for f in output['findings'] for n in f['need_ids']}
        grounded = {n for f in external for n in f['need_ids']}
        if (output['unknowns'] or output['unsupported_claims'] or not output['findings']
                or not {n['id'] for n in needs} <= covered
                or not {n['id'] for n in needs if n['external_required']} <= grounded
                or any(not relevant & set(f['evidence_refs']) for f in external)):
            output['completion'] = 'PARTIAL'
            changes.append('completion COMPLETE lowered to PARTIAL: gaps remain')
    if output['completion'] != 'COMPLETE' and not output['unknowns'] and not output['limitations']:
        output['limitations'] = ['Nghiên cứu chưa bao phủ hết các thông tin cần tìm']
        changes.append('Added the reason for incomplete research')
    return changes


def _strategy(output, payload):
    changes = []
    facts = _user_facts(payload)
    for option in output['plan']['options']:
        if _estimate_unproven_costs(option['costs'], lambda cost: any(
                normalized(cost['item']) == normalized(f['name']) and cost['amount_vnd'] == monetary_value(f['value'])
                for f in facts)):
            changes.append('USER_STATED cost without a user statement lowered to ESTIMATE')
        if option['feasibility'] == 'FEASIBLE' and any(
                c['amount_vnd'] is None or c['basis'] == 'UNKNOWN' for c in option['costs']):
            option['feasibility'] = 'CONDITIONAL'
            changes.append('FEASIBLE with unknown costs lowered to CONDITIONAL')
    assessment = output['assessment']
    if assessment['sufficiency'] == 'SUFFICIENT' and (output['plan']['unknowns'] or assessment['issues']):
        assessment['sufficiency'] = 'CONDITIONAL'
        changes.append('SUFFICIENT with open gaps lowered to CONDITIONAL')
    return changes


def _risk(output, payload):
    changes = []
    prior = payload.get('prior_results') or {}
    stated = {(c['item'], c['amount_vnd']) for r in prior.values() for c in r.get('costs') or [] if c['basis'] == 'USER_STATED'}
    if _estimate_unproven_costs(output['new_cost_items'], lambda c: (c['item'], c['amount_vnd']) in stated):
        changes.append('USER_STATED reviewer cost without a user statement lowered to ESTIMATE')
    if output['verdict'] in ('ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS') and (
            output['missing_information'] or output['unsupported_claims']):
        output['verdict'] = 'INSUFFICIENT_INFORMATION'
        output['incomplete_action'] = output['incomplete_action'] or {'kind': 'PARTIAL', 'message': '', 'requests': []}
        changes.append('Acceptance with open gaps lowered to INSUFFICIENT_INFORMATION')
    revision = output['revision']
    if revision and revision['target'] in ('risk', 'cost') and 'strategy' in prior:
        # The reviewer cannot revise itself; the reviewed plan has one owner.
        for issue in output['issues']:
            if issue['id'] in revision['issue_ids']:
                issue['affected_agent'] = 'strategy'
        revision['target'] = 'strategy'
        changes.append('Revision sent to the owner of the reviewed plan')
    earlier = {i['id'] for record in payload.get('revision_context') or [] for i in (record.get('review') or {}).get('issues', [])}
    if not set(output['addressed_issue_ids']) <= earlier:
        output['addressed_issue_ids'] = [i for i in output['addressed_issue_ids'] if i in earlier]
        changes.append('addressed_issue_ids without an earlier review dropped')
    return changes


def _span(claim, draft):
    """The exact draft text for a claim that differs only in case, spacing or end punctuation."""
    words = claim.strip().rstrip('.!?…').split()
    if not words:
        return None
    match = re.search(r'\s+'.join(re.escape(w) for w in words), draft, re.IGNORECASE)
    return match.group() if match else None


def _creative(output, payload):
    changes = []
    draft = output['draft']
    tasks = {t['box'] for t in payload.get('tasks') or []}
    if draft['image_prompt'] and 'image' not in tasks:
        draft['image_prompt'] = ''
        changes.append('image_prompt removed: no image task')
    facts = {f['name']: f['value'] for f in _user_facts(payload)}
    claims = []
    for claim in draft['claims']:
        if claim['text'] not in draft['text'] and claim['text'] not in draft['image_prompt']:
            span = _span(claim['text'], draft['text']) or _span(claim['text'], draft['image_prompt'])
            if span:
                claim['text'] = span
                changes.append('Claim text set to the exact draft words')
            elif claim['kind'] == 'PLACEHOLDER':
                changes.append('Placeholder claim that is not in the draft dropped')
                continue
        if claim['kind'] == 'USER_FACT':
            exact = next((n for n, v in facts.items() if normalized(v) in normalized(claim['text'])), None)
            if exact:
                if claim['fact_name'] not in facts or normalized(facts[claim['fact_name']]) not in normalized(claim['text']):
                    claim['fact_name'] = exact
                    changes.append('USER_FACT linked to the fact it quotes')
            else:
                source = next((n for n, v in facts.items() if numbers(claim['text']) <= numbers(v) and
                               len(_words(claim['text']) & _words(v)) >= 2), None)
                if source:
                    # A paraphrase is not a verbatim fact; keep it visible as unverified wording.
                    claim.update(kind='HYPOTHESIS', fact_name=None,
                                 qualification='Diễn đạt lại thông tin người dùng cung cấp ở mục ' + source + '; cần kiểm tra lại')
                    changes.append('Paraphrased USER_FACT lowered to HYPOTHESIS')
                elif not numbers(claim['text']):
                    # No supplied fact supports it: report it as unsupported instead of as the user's fact.
                    claim.update(kind='HYPOTHESIS', fact_name=None,
                                 qualification='Không thấy trong thông tin người dùng đã cung cấp; cần xác nhận')
                    output['assessment']['unsupported_claims'].append(claim['text'])
                    changes.append('USER_FACT without a supplied fact reported as unsupported')
        claims.append(claim)
    draft['claims'] = claims
    assessment = output['assessment']
    if output['action']['kind'] == 'DELIVER' and (
            not assessment['aligned'] or assessment['issues'] or assessment['unsupported_claims']):
        output['action'] = {'kind': 'PARTIAL', 'message': output['action']['message'], 'requests': []}
        changes.append('DELIVER with open issues lowered to PARTIAL')
    return changes


_HANDLERS = {'ResearchReport': _research_report, 'StrategyDecisionV1': _strategy,
             'RiskDecisionV1': _risk, 'CreativeDecisionV1': _creative}


def prepare_output(schema_name, output, payload, *, last_attempt=False):
    """Adjust parsed output in place and return the list of changes.

    An incomplete or malformed object is left for the schema validator to report.
    """
    if not isinstance(output, dict):
        return []
    if schema_name == 'CoordinatorDecisionV2':
        return bind_user_facts(output, payload, last_attempt=last_attempt) + _plan_uses_research(output)
    changes = ['MEDIUM/MODERATE spelling matched to the schema'] if _synonyms(output) else []
    handler = _HANDLERS.get(schema_name)
    if handler:
        try:
            changes += handler(output, payload)
        except (KeyError, TypeError, AttributeError):
            pass
    return changes


# Fixed messages of the local validators that had no repair instruction. They contain no model output.
EXPLAINED = frozenset({
    'A priced basis needs an amount; missing costs use UNKNOWN',
    'Blocked research cannot authorize handoff',
    'Blocking strategy cannot complete',
    'Complete research cannot have unresolved gaps or unsupported claims',
    'Completed result has no deliverable',
    'Cost items in one result need distinct names',
    'Cost needs a meaningful item',
    'Creative refinement requires reason',
    'Delivery contradicts unresolved creative assessment',
    'Delivery requires a selected non-blocking strategy',
    'Duplicate option IDs',
    'Duplicate review issues',
    'External creative claims require evidence',
    'External findings require evidence',
    'Incomplete research needs an explanation',
    'Insufficient review cannot deliver a completed result',
    'Insufficient review needs an explicit incomplete action',
    'No-search plan cannot request searches',
    'Query refinement needs justification',
    'Question or reassessment requires an actionable message',
    'Refinement requires an actionable reason',
    'Research queries require unique existing information needs',
    'Research support and intent must agree',
    'Research support requires meaningful decision-specific work',
    'Revision and verdict must agree',
    'Revision needs existing issues and actionable correction',
    'Revision requires a material issue',
    'Revision target must match affected proposal',
    'Risk needs a meaningful issue',
    'Search decision needs actionable queries',
    'Support needs explicit requests and no duplicate message',
    'Support reason must have one authoritative source',
    'Unconditional acceptance contradicts unresolved constraints',
    'User fact requires provenance',
})


def explain(exc, validation):
    """Give every failed rule an instruction, so the single repair is never blind."""
    if hasattr(exc, 'errors'):
        messages = [e.get('msg', '').removeprefix('Value error, ')
                    for e in exc.errors(include_url=False, include_context=False, include_input=False)[:20]]
    else:
        messages = [str(exc)]
    errors = validation['errors']
    for index, message in enumerate(messages):
        if message not in EXPLAINED:
            continue
        if index >= len(errors):
            errors.append({'code': 'value_error', 'path': [], 'category': validation['category']})
        if not errors[index].get('repair_instruction'):
            errors[index].update(constraint='local_rule', repair_instruction='Rule broken: ' + message + '.')
    return validation
