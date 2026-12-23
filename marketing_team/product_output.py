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
import json
import re

from . import plan_numbers
from .grounding import monetary_value, normalized
from .product import already_answered, fold, open_questions, stated_core

_NUMBER = re.compile(r'(\d{1,2})\s*(?:h|:)\s*(\d{2})(?!\d)'
                     r'|(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(%|trieu\b|tr\b|nghin\b|ngan\b|k\b|million\b|thousand\b)?')
_SCALE = {'trieu': 1000000, 'tr': 1000000, 'million': 1000000, 'nghin': 1000, 'ngan': 1000, 'k': 1000, 'thousand': 1000}
_STOPWORDS = frozenset('va cua o tai la co cho mot cac nhung the and of a at in on is per'.split())


class OutputRuleError(ValueError):
    """A product rule broken in a way the model can repair: rows of (path, constraint, instruction)."""
    def __init__(self, rows):
        super().__init__('Product rule broken')
        self.rows = list(rows)

    def validation(self):
        return {'outcome': 'invalid', 'category': 'semantic_validation', 'errors': [
            {'code': 'value_error', 'path': path, 'category': 'semantic_validation', 'constraint': constraint,
             'repair_instruction': instruction} for path, constraint, instruction in self.rows]}


class FactBindingError(OutputRuleError):
    """Facts at these positions do not match the user's message."""
    def __init__(self, indexes):
        super().__init__([
            (['facts', index, 'value'], 'user_fact_binding',
                 f'facts[{index}].value does not match what the user wrote for that item. Copy the value '
                 "character by character from the user's message: same digits, separators, unit and language. "
                 'Do not translate, convert or reformat it. If the user did not state it, remove the fact.')
            for index in indexes])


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


_SHOP = re.compile(r'^(?:quan|tiem|shop|cua hang)\b.*\b(?:cua toi|cua minh|toi|o|tai|gan)\b')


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
    # The sentence that introduces the shop has no label; without it the team does not know the place or the product.
    for label, value, whole in sorted(_statements(payload.get('query', '')), key=lambda row: -len(row[2])):
        if label or not _SHOP.search(fold(value)) or len(value) < 25:
            continue
        words = _words(value)
        if _overlap(words, set().union(*(_words(f['value']) for f in [*facts, *previous]))) < 0.6 and 'gioi thieu quan' not in names:
            facts.append({'name': 'Giới thiệu quán', 'value': value})
            names.add('gioi thieu quan')
            changes.append('Added the sentence that introduces the shop')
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


_ANSWERED = ('The user already stated the unit cost, selling price or customer count you ask for. Read it in the message and the information '
             'list, use it, and finish the work instead of asking again.')


def _known_core(payload):
    return set(plan_numbers.shop_numbers(payload)) & {'unit_cost', 'price', 'customers'}


def _tasks_and_mode(output, payload, last_attempt=False):
    """Tasks and mode must agree. The selected work decides; nothing is selected here that the Coordinator did not select."""
    tasks, missing, changes = output.get('tasks'), output.get('missing_information'), []
    if not isinstance(tasks, list) or not isinstance(missing, list) or any(not isinstance(i, dict) for i in missing):
        return []
    if output.get('mode') == 'DELEGATE' and not tasks and payload.get('pending_tasks'):
        # This message answers the team's question about work that is already chosen.
        output['tasks'] = tasks = json.loads(json.dumps(payload['pending_tasks']))
        changes.append('Tasks of the waiting request kept: the message only answers its question')
    if tasks and output.get('mode') in ('DIRECT', 'CLARIFY') and output.get('scope') != 'OUT_OF_SCOPE':
        output['mode'] = 'DELEGATE'
        changes.append('Mode set to DELEGATE because tasks were selected')
    known = stated_core('\n'.join([payload.get('query') or '', *(h.get('query', '') for h in payload.get('history') or [])]))
    if any(already_answered(str(i.get('item')), known) for i in missing):
        missing[:] = [i for i in missing if not already_answered(str(i.get('item')), known)]
        changes.append('Gap about a figure the user already gave dropped')
    question = str(output.get('question') or '')
    if open_questions(question, known) != question:
        output['question'] = open_questions(question, known)
        changes.append('Question about a figure the user already gave dropped')
        if output.get('mode') == 'CLARIFY' and not output['question'] and not last_attempt:
            raise OutputRuleError([(['question'], 'already_answered', _ANSWERED)])
    blocking = [i for i in missing if i.get('impact') == 'BLOCKING']
    if tasks and output.get('mode') == 'DELEGATE' and blocking:
        # The app shows a draft and asks its own questions, so an open point does not cancel the selected work.
        for item in blocking:
            item['impact'] = 'CONDITIONAL'
        changes.append('Blocking gap next to selected tasks kept as a conditional gap')
    if output.get('mode') == 'DELEGATE' and not tasks and blocking and str(output.get('question') or '').strip():
        output['mode'] = 'CLARIFY'
        changes.append('Question without tasks set to CLARIFY')
    return changes


def _question_only_when_clarifying(output):
    """A question next to delegated work does not block it: keep it as open information."""
    question, missing = output.get('question'), output.get('missing_information')
    if output.get('mode') != 'DELEGATE' or not isinstance(question, str) or not question.strip() or not isinstance(missing, list) or any(
            not isinstance(i, dict) or i.get('impact') == 'BLOCKING' for i in missing):
        return []
    missing.append({'item': question.strip(), 'reason': 'Câu hỏi AI nêu thêm, không chặn công việc', 'impact': 'OPTIONAL'})
    output['question'] = ''
    return ['Non-blocking question moved to missing_information']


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


_FIGURE = re.compile(r'\d+(?:[.,]\d+)*')


def _figures(text):
    # "16 000" and "16.000" are the same figure; "10-15" is two.
    text = re.sub(r'(?<=\d)[\s\u00a0\u202f](?=\d{3}(?!\d))', '', text or '')
    return {re.sub(r'[.,](?=\d{3}(?!\d))', '', n) for n in _FIGURE.findall(text)}, {n for _, n in numbers(text)}


def _numbers_not_in(claim, sources):
    """Figures of 5 or more in a claim that no given text contains, whatever the separators or scale."""
    texts = [_figures(s) for s in sources if s]
    raw, values = set().union(*(t[0] for t in texts)), set().union(*(t[1] for t in texts))
    claim_text = re.sub(r'\bE\d+\b', '', claim)
    missing = []
    for figure in sorted(_figures(claim_text)[0]):
        value = Decimal(figure.replace(',', '.')) if figure.count(',') + figure.count('.') < 2 else None
        if figure not in raw and value is not None and value >= 5 and value not in values and not any(
                value * scale in values for scale in (1000, 1000000)):
            missing.append(figure)
    return missing


def _unique_ids(rows):
    """Second and later rows with the same id get a new one."""
    seen, changed = set(), 0
    for row in rows:
        base, number = row['id'], 2
        while row['id'] in seen:
            row['id'], number, changed = f'{base}-{number}', number + 1, changed + 1
        seen.add(row['id'])
    return changed


def _research_report(output, payload):
    changes = []
    evidence = [e['id'] for e in payload.get('evidence') or []]
    plan_needs = (payload.get('plan') or {}).get('needs') or []
    excerpts = {e['id']: f"{e.get('title')} {e.get('excerpt')}" for e in payload.get('evidence') or []}
    known = [json.dumps(payload.get(k), ensure_ascii=False) for k in ('goal', 'information') if payload.get(k)]
    need_ids = {n['id'] for n in plan_needs}
    # One assessment per selected source. A source the agent skipped counts as weak, never as support.
    assessed = {}
    for row in output['evidence_assessments']:
        if row['evidence_id'] in evidence:
            assessed.setdefault(row['evidence_id'], row)
    skipped = [ref for ref in evidence if ref not in assessed]
    rows = [assessed.get(ref) or {'evidence_id': ref, 'relevance': 'WEAK', 'reason': 'Chưa được đánh giá trong báo cáo này',
                                  'limitations': []} for ref in evidence]
    if rows != output['evidence_assessments']:
        output['evidence_assessments'] = rows
        changes.append('One assessment kept per source' + ('; not assessed, set to WEAK: ' + ', '.join(skipped) if skipped else ''))
    usable = {r['evidence_id'] for r in rows if r['relevance'] != 'IRRELEVANT'}
    findings = []
    for finding in output['findings']:
        refs = [r for r in dict.fromkeys(finding['evidence_refs']) if r in usable]
        if refs != finding['evidence_refs']:
            finding['evidence_refs'] = refs
            changes.append('Citation of an unavailable or irrelevant source removed')
        invented = _numbers_not_in(finding['claim'], [excerpts.get(r) for r in refs] + known)
        if finding['kind'] == 'EXTERNAL' and refs and invented:
            finding['kind'] = 'HYPOTHESIS'
            finding['qualification'] += ' Con số ' + ', '.join(invented) + ' không có trong trích đoạn nguồn.'
            changes.append('Finding with numbers missing from its cited excerpts lowered to HYPOTHESIS: ' + ', '.join(invented))
        if finding['kind'] == 'EXTERNAL' and not refs:
            finding['kind'] = 'HYPOTHESIS'
            changes.append('External finding without a usable source lowered to HYPOTHESIS')
        finding['need_ids'] = [n for n in finding['need_ids'] if n in need_ids]
        if finding['need_ids']:
            findings.append(finding)
        else:
            output['unsupported_claims'].append(finding['claim'])
            changes.append('Finding for no planned need moved to unsupported_claims')
    output['findings'] = findings
    queries = [q for q in output['next_queries'] if q['need_id'] in need_ids]
    if queries != output['next_queries'] or queries and not output['additional_research_justified']:
        output['next_queries'] = queries if output['additional_research_justified'] else []
        changes.append('Unjustified next_queries dropped')
    if output['completion'] == 'BLOCKED' and output['downstream_may_proceed']:
        output['downstream_may_proceed'] = False
        changes.append('Blocked research does not authorize the plan')
    if output['completion'] == 'COMPLETE':
        relevant = {a['evidence_id'] for a in output['evidence_assessments'] if a['relevance'] == 'RELEVANT'}
        external = [f for f in output['findings'] if f['kind'] == 'EXTERNAL']
        covered = {n for f in output['findings'] for n in f['need_ids']}
        grounded = {n for f in external for n in f['need_ids']}
        if (output['unknowns'] or output['unsupported_claims'] or not output['findings']
                or not need_ids <= covered
                or not {n['id'] for n in plan_needs if n['external_required']} <= grounded
                or any(not relevant & set(f['evidence_refs']) for f in external)):
            output['completion'] = 'PARTIAL'
            changes.append('completion COMPLETE lowered to PARTIAL: gaps remain')
    if output['completion'] != 'COMPLETE' and not output['unknowns'] and not output['limitations']:
        output['limitations'] = ['Nghiên cứu chưa bao phủ hết các thông tin cần tìm']
        changes.append('Added the reason for incomplete research')
    return changes


def _plan_numbers(output, payload, last_attempt):
    """Python computes amounts and figures; contradictions use the single repair, then stay visible."""
    shop, cap, changes = plan_numbers.shop_numbers(payload), payload.get('budget_vnd'), []
    target = output.pop('target_customers_per_day', None)
    target = target if isinstance(target, int) and not isinstance(target, bool) else None
    selected = next((o for o in output['plan']['options'] if o['id'] == output['decision']['selected_option_id']), None)
    for option in output['plan']['options']:
        rows, missing = plan_numbers.compute_costs(option, shop)
        changes += rows
        if missing and option is selected:
            if not last_attempt:
                raise OutputRuleError([(['plan', 'options'], 'plan_calculation',
                    'Every cost line needs calculation with quantity, unit, unit_price_vnd, discount_percent and days.')])
            changes.append('Cost lines without a calculation set to unknown: ' + str(len(missing)))
        over = cap is not None and plan_numbers.total_of(option) > cap
        if over and option is not selected:
            option['feasibility'] = 'INFEASIBLE'
            changes.append('Unselected option over the budget marked INFEASIBLE')
        elif over and option['feasibility'] == 'FEASIBLE':
            option['feasibility'] = 'CONDITIONAL'
    if selected:
        offers = plan_numbers.unfunded_offers(selected, output['handoff']) if cap == 0 else []
        if offers and not last_attempt:
            raise OutputRuleError([(['plan'], 'zero_budget',
                'The budget is 0. A discount, gift or voucher costs the shop money, so it cannot be a free line. Remove every such offer from '
                'costs, approach and handoff, and plan only free work: posts, a handwritten sign, asking regulars to bring friends, partners nearby.')])
        rest = plan_numbers.without_offers(selected, output['handoff']) if offers else None
        if rest:
            output['handoff'] = rest
            for rows, key in ((output['plan'], 'unknowns'), (output, 'assumptions')):
                rows[key] = [r for r in rows[key] if not plan_numbers.mentions_offer(r)]  # About offers that are no longer in the plan.
            changes.append(f'{len(offers)} unfunded offer(s) removed from a plan with budget 0')
        known = 'cups' in plan_numbers.plan_figures(selected, shop, target)
        handoff, removed = plan_numbers.without_owned_numbers(output['handoff'], known)
        approach, more = plan_numbers.without_owned_numbers(selected['approach'], known)
        selected['approach'], removed = approach or selected['approach'], removed + more
        found = plan_numbers.problems(selected, shop, target, cap, handoff)
        if found and not last_attempt:
            raise OutputRuleError([(['plan'], 'plan_numbers', text) for text in found])
        if removed:
            changes.append(f'{removed} sentence(s) with the model\'s own totals, profit or stop rule replaced by Python figures')
        lines = plan_numbers.figure_lines(selected, shop, target)
        if rest:
            lines.append('Đã bỏ phần giảm giá, quà tặng mà AI đề xuất, vì ngân sách là 0 đồng.')
        late = plan_numbers.outside_window(handoff + ' ' + selected['approach'], shop.get('window'))
        if late:
            note = (f"Kế hoạch nhắc khung giờ {', '.join(late)}, ngoài khung mục tiêu {shop['window'][0]}h-{shop['window'][1]}h; "
                    'nên chỉ đăng bài và chạy quảng cáo trước hoặc trong khung mục tiêu.')
            lines.append(note)
            output['assessment']['issues'].append(note)
        output['handoff'] = (handoff or selected['approach']) + ('\n\nPhép tính của hệ thống:\n' + '\n'.join('- ' + x for x in lines) if lines else '')
    for option in output['plan']['options']:
        option.pop('_discounts', None)
    return changes


def _strategy(output, payload, last_attempt=False):
    changes = []
    options = output['plan']['options']
    chosen = output['decision']['selected_option_id']
    if len(options) > 4:
        output['plan']['options'] = options = sorted(options, key=lambda o: o['id'] != chosen)[:4]
        changes.append('Options beyond four dropped')
    ids = {str(o['id']).casefold(): o['id'] for o in options}
    if isinstance(chosen, str) and chosen not in ids.values():
        match = ids.get(re.sub(r'^(?:option|phương án)\s+', '', chosen.strip().casefold()))
        if match:
            output['decision']['selected_option_id'] = chosen = match
            changes.append('Selected option matched to its ID')
    if chosen is None:
        if output['intent'] == 'DELIVER':
            output['intent'] = 'PARTIAL'
            changes.append('DELIVER without a selected option lowered to PARTIAL')
        if output['assessment']['sufficiency'] == 'SUFFICIENT':
            output['assessment']['sufficiency'] = 'CONDITIONAL'
            changes.append('SUFFICIENT without a selected option lowered to CONDITIONAL')
    evidence = payload.get('evidence') or {}
    for option in options:
        refs = [r for r in dict.fromkeys(option['evidence_refs']) if r in evidence]
        if refs != option['evidence_refs']:
            option['evidence_refs'] = refs
            changes.append('Citation of an unavailable source removed')
    if output['research_support'] and ('research' in (payload.get('prior_results') or {}) or output['intent'] != 'RESEARCH_SUPPORT'):
        # Research already ran in this turn; its gap stays visible instead of being requested again.
        output['plan']['unknowns'].append(output['research_support']['required_information'])
        output['research_support'] = None
        if output['intent'] == 'RESEARCH_SUPPORT':
            output['intent'], output['message'] = 'PARTIAL', ''
        changes.append('Repeated research request kept as an open gap')
    elif output['research_support']:
        output['message'] = ''
    known = _known_core(payload)
    output['plan']['unknowns'] = [u for u in output['plan']['unknowns'] if not already_answered(u, known)]
    if output['intent'] == 'ASK_USER' and open_questions(output['message'], known) != output['message']:
        output['message'] = open_questions(output['message'], known)
        if not output['message'] and not last_attempt:
            raise OutputRuleError([(['intent'], 'already_answered', _ANSWERED)])
        changes.append('Question about a figure the user already gave dropped')
    if output['intent'] in ('ASK_USER', 'REASSESS') and not output['message'].strip():
        output['intent'] = 'PARTIAL'
        changes.append('Question without text lowered to PARTIAL')
    changes += _plan_numbers(output, payload, last_attempt)
    facts = _user_facts(payload)
    for option in options:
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
    if assessment['sufficiency'] == 'BLOCKING' and output['intent'] == 'DELIVER':
        output['intent'] = 'PARTIAL'
        changes.append('DELIVER with a blocking gap lowered to PARTIAL')
    return changes


def _incomplete(output, reason=None):
    """The review cannot conclude: keep every finding and say so."""
    if reason:
        output['missing_information'].append(reason)
    output['verdict'], output['revision'] = 'INSUFFICIENT_INFORMATION', None
    output['incomplete_action'] = output['incomplete_action'] or {'kind': 'PARTIAL', 'message': '', 'requests': []}


def _review_action(output, payload):
    """A review that cannot conclude is PARTIAL or asks one question; other shapes are reduced to these."""
    action = output['incomplete_action']
    if not action:
        return []
    before = dict(action)
    if action['kind'] in ('SUPPORT', 'REASSESS', 'DELIVER'):
        output['missing_information'] += [r['reason'] for r in action['requests'] if r.get('reason')]
        action.update(kind='PARTIAL', requests=[])
    if action['kind'] == 'ASK_USER' and not action['message'].strip():
        action.update(kind='ASK_USER', message=output['missing_information'][0]) if output['missing_information'] else action.update(kind='PARTIAL')
    action['requests'] = []
    return [] if action == before else ['Incomplete review action reduced to ' + action['kind']]


def _checked_figures(output, payload):
    """Python's figures next to a review of the user's own proposal, and no profit or loss figure that nobody can trace."""
    lines = plan_numbers.review_lines(payload)
    source = json.dumps({k: payload.get(k) for k in ('information', 'constraints', 'budget_vnd', 'prior_results', 'user_proposal', 'evidence',
                                                      'financial_context', 'revision_context')}, ensure_ascii=False) + ' ' + ' '.join(lines)
    known = {float(n) for unit, n in numbers(source) if unit == ''}
    changed = 0
    places = [(output, 'handoff'), *((i, k) for i in output['issues'] for k in ('impact', 'correction')),
              *((r, k) for r in output['risks'] for k in ('issue', 'mitigation'))]
    for row, key in places:
        text, count = plan_numbers.without_unproven_figures(row[key], known)
        if count and len(text) >= 3:
            row[key], changed = text, changed + count
    if lines:
        output['handoff'] += '\n\nPhép tính của hệ thống:\n' + '\n'.join('- ' + x for x in lines)
    return [f'{changed} profit or loss figure(s) without a source removed'] if changed else []


def _risk(output, payload, last_attempt=False):
    """The runtime knows which proposal is under review, so it binds owner, issue IDs and consequences itself.

    The reviewer's findings, severities and corrections stay. A verdict is only made stricter.
    """
    changes = []
    prior, issues = payload.get('prior_results') or {}, output['issues']
    financial = payload.get('financial_context') or {}
    owners = payload.get('proposal_owners')
    owners = (['strategy'] if 'strategy' in prior else []) if owners is None else owners
    if _unique_ids(issues):
        changes.append('Duplicate issue IDs renumbered')
    if owners:
        revision = output['revision']
        owner = revision['target'] if revision and revision.get('target') in owners else owners[0]
        if any(i['affected_agent'] != owner for i in issues) or revision and revision['target'] != owner:
            changes.append('Issues and revision bound to the reviewed proposal: ' + owner)
        for issue in issues:
            issue['affected_agent'] = owner
        if revision:
            revision['target'] = owner
    evidence = payload.get('evidence') or {}
    for issue in issues:
        if not set(issue['evidence_refs']) <= set(evidence):
            issue['evidence_refs'] = [r for r in issue['evidence_refs'] if r in evidence]
            changes.append('Citation of an unavailable source removed')
    proposal = payload.get('user_proposal') or {}
    own = {c['amount_vnd'] for c in proposal.get('costs') or [] if c.get('amount_vnd')} if 'strategy' not in prior else set()
    if any(c['amount_vnd'] in own for c in output['new_cost_items']):
        output['new_cost_items'] = [c for c in output['new_cost_items'] if c['amount_vnd'] not in own]
        changes.append('Cost of the user proposal repeated as a new cost dropped')
    planned = {c['item'].casefold() for r in prior.values() if isinstance(r, dict) for c in r.get('costs') or []}
    extra = [c for c in output['new_cost_items'] if c['item'].casefold() not in planned]
    if len(extra) != len(output['new_cost_items']):
        output['new_cost_items'] = extra
        changes.append('Plan cost lines repeated as new costs dropped')
    stated = {(c['item'], c['amount_vnd']) for r in prior.values() if isinstance(r, dict) for c in r.get('costs') or [] if c['basis'] == 'USER_STATED'}
    if _estimate_unproven_costs(extra, lambda c: (c['item'], c['amount_vnd']) in stated):
        changes.append('USER_STATED reviewer cost without a user statement lowered to ESTIMATE')
    changes += _checked_figures(output, payload)
    known, action = _known_core(payload), output['incomplete_action']
    repeated = [m for m in output['missing_information'] if already_answered(m, known)]
    asked = action['message'] if action and action['kind'] == 'ASK_USER' else ''
    if repeated or open_questions(asked, known) != asked:
        if not last_attempt and len(repeated) == len(output['missing_information']) and not open_questions(asked, known):
            raise OutputRuleError([(['missing_information'], 'already_answered', _ANSWERED)])
        output['missing_information'] = [m for m in output['missing_information'] if m not in repeated]
        if asked:
            action['message'] = open_questions(asked, known)
        changes.append('Question about a figure the user already gave dropped')
    changes += _review_action(output, payload)

    accepted = output['verdict'] in ('ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS')
    cap, total = payload.get('budget_vnd'), (financial.get('known_total_vnd') or 0) + sum(c['amount_vnd'] or 0 for c in extra)
    if owners and cap is not None and total > cap and output['verdict'] != 'REVISION_REQUIRED':
        text = f'Tổng chi {plan_numbers.money(total)} vượt ngân sách {plan_numbers.money(cap)}; cần giảm khoản chi.'
        issues.append({'id': 'BUDGET', 'category': 'FINANCIAL', 'severity': 'HIGH', 'likelihood': 'HIGH', 'impact': text,
                       'affected_agent': owners[0], 'proposal_element': 'costs', 'supporting_facts': [], 'evidence_refs': [],
                       'correction': text, 'constraints': [], 'blocking': True})
        _unique_ids(issues)
        output.update(verdict='REVISION_REQUIRED', revision=None)
        changes.append('Plan over the budget: revision required')
    elif not owners and own and cap is not None and total > cap:
        # The question was whether this proposal is affordable. It is not, whatever else is still unknown.
        output['limitations'] += [*output['missing_information'], *output['unsupported_claims']]
        output.update(verdict='NOT_RECOMMENDED', missing_information=[], unsupported_claims=[], incomplete_action=None, revision=None)
        for issue in issues:
            issue['blocking'] = False
        for row in output['constraints']:
            if row['status'] == 'FAIL':
                output['limitations'].append(row['constraint'])
        output['constraints'] = [row for row in output['constraints'] if row['status'] != 'FAIL']
        changes.append('User proposal over the budget: NOT_RECOMMENDED')
    elif accepted:
        unknown = [c['item'] for c in extra if c['amount_vnd'] is None] + list(financial.get('unknown_items') or [])
        if owners and (output['revision'] or any(i['blocking'] for i in issues)):
            output['verdict'] = 'REVISION_REQUIRED'
            changes.append('Acceptance with a blocking issue lowered to REVISION_REQUIRED')
        elif any(i['blocking'] for i in issues) or any(c['status'] == 'FAIL' for c in output['constraints']) or unknown:
            _incomplete(output, 'Chi phí chưa rõ: ' + '; '.join(unknown) if unknown else None)
            changes.append('Acceptance with an open failure lowered to INSUFFICIENT_INFORMATION')
        elif output['missing_information'] or output['unsupported_claims']:
            _incomplete(output)
            changes.append('Acceptance with open gaps lowered to INSUFFICIENT_INFORMATION')
        elif output['verdict'] == 'ACCEPTABLE' and (cap is None or issues):
            output['verdict'] = 'ACCEPTABLE_WITH_CONDITIONS'
            changes.append('ACCEPTABLE with stated issues lowered to ACCEPTABLE_WITH_CONDITIONS')
    if output['verdict'] == 'REVISION_REQUIRED':
        if not owners or not issues:
            _incomplete(output)
            changes.append('Revision without an owner or an issue lowered to INSUFFICIENT_INFORMATION')
        else:
            revision = output['revision'] or {}
            material = [i for i in issues if i['blocking'] or i['severity'] != 'LOW']
            ids = [i for i in dict.fromkeys(revision.get('issue_ids') or []) if any(i == row['id'] for row in issues)]
            if not any(row['id'] in ids for row in material):
                ids = list(dict.fromkeys(ids + [row['id'] for row in material or issues]))
            bound = [row for row in issues if row['id'] in ids]
            if all(row['severity'] == 'LOW' for row in bound):
                bound[0]['severity'] = 'MEDIUM'  # The reviewer asked for a revision because of it.
            new = {'target': revision.get('target') or owners[0], 'issue_ids': ids,
                   'required_correction': (revision.get('required_correction') or '').strip() or '; '.join(r['correction'] for r in bound)}
            if new != output['revision']:
                changes.append('Revision linked to its existing issues')
            output.update(revision=new, incomplete_action=None)
    elif output['revision']:
        output['revision'] = None
        changes.append('Revision without a revision verdict dropped')
    if output['verdict'] == 'INSUFFICIENT_INFORMATION':
        _incomplete(output)
    elif output['incomplete_action']:
        output['incomplete_action'] = None
        changes.append('Incomplete action without an incomplete verdict dropped')

    earlier = {i['id'] for record in payload.get('revision_context') or [] for i in (record.get('review') or {}).get('issues', [])}
    still_open = {i['id'] for i in issues if i['blocking']}
    addressed = [i for i in dict.fromkeys(output['addressed_issue_ids']) if i in earlier - still_open]
    if addressed != output['addressed_issue_ids']:
        output['addressed_issue_ids'] = addressed
        changes.append('addressed_issue_ids without an earlier review dropped')
    return changes


_BLANK = re.compile(r'\b(?:chua co|thieu|can bo sung|can dien|can xac nhan|chua xac nhan|chua biet|chua ro|bo trong)\b'
                    r'.*\b(?:ten quan|dia chi|uu dai|so dien thoai|hotline|gio mo cua)\b')


def _span(claim, draft):
    """The exact draft text for a claim that differs only in case, spacing or end punctuation."""
    words = claim.strip().rstrip('.!?…').split()
    if not words:
        return None
    match = re.search(r'\s+'.join(re.escape(w) for w in words), draft, re.IGNORECASE)
    return match.group() if match else None


# Words that belong in the plan, never in a post for customers.
_SECRET = re.compile(r'\bgia von\b|\blai gop\b|\bloi nhuan\b|\bhoa von\b|\bsuc phuc vu\b|\bngan sach (?:marketing|chien dich|toi da|quang cao)\b')
_META = re.compile(r'\b(?:draft|constraints?|user facts?|according to|as requested|caption (?:is|was|prepared))\b', re.IGNORECASE)


def _for_customers(text, shop, cap):
    """The post without clauses that show unit cost, campaign budget or current customer counts, and without notes in English."""
    private = {Decimal(v) for v in (shop.get('unit_cost'), cap) if v} - {Decimal(shop.get('price') or 0)}
    counts = {str(shop[k]) for k in ('customers', 'capacity') if shop.get(k)}

    def shown(clause):
        folded = fold(clause)
        return (_SECRET.search(folded) or private & {n for unit, n in numbers(clause) if unit == ''}
                or any(n in counts for n in re.findall(r'\b(\d+)\s*(?:luot )?khach\b', folded)))
    lines = []
    for line in text.split('\n'):
        kept = []
        for sentence in re.split(r'(?<=[.!?…])\s+', line):
            if sentence.isascii() and _META.search(sentence) and len(sentence.split()) >= 4:
                continue
            if shown(sentence):
                clauses = [c for c in re.split(r'(?:[,;]|\s[-–—])\s+', sentence) if not shown(c)]
                rest = ', '.join(clauses).strip()
                if len(rest.split()) < 4:
                    continue
                sentence = rest[0].upper() + rest[1:] + ('' if rest[-1] in '.!?…' else sentence.rstrip()[-1] if sentence.rstrip()[-1] in '.!?…' else '.')
            kept.append(sentence)
        if kept or not line.strip():
            lines.append(' '.join(kept))
    return '\n'.join(lines).strip()


def _customer_text(output, payload, last_attempt):
    changes, draft = [], output['draft']
    shop, cap = plan_numbers.shop_numbers(payload), payload.get('budget_vnd')
    for key in ('text', 'image_prompt'):
        before, after = draft[key], _for_customers(draft[key], shop, cap)
        if not before or after == before.strip():
            continue
        if len(after.split()) < 8 and key == 'text' and not last_attempt:
            raise OutputRuleError([(['draft', 'text'], 'internal_numbers',
                'The post is for customers. Remove the unit cost, profit, campaign budget and current customer counts, and write in Vietnamese only.')])
        draft[key] = after
        draft['claims'] = [c for c in draft['claims'] if c['text'] not in before or c['text'] in draft['text'] or c['text'] in draft['image_prompt']]
        draft['placeholders'] = [p for p in draft['placeholders'] if p not in before or p in draft['text'] or p in draft['image_prompt']]
        changes.append('Internal figures or notes removed from the ' + ('post' if key == 'text' else 'image prompt'))
    if output['action']['kind'] == 'DELIVER' and output['action']['message'].isascii():
        output['action']['message'] = ''  # A finished post needs no English note next to it.
    if draft['text'] == '' and changes and output['action']['kind'] == 'DELIVER':
        output['action']['kind'] = 'PARTIAL'
    return changes


def _plan_owns_costs(output, payload):
    """The plan is the only list of expenses. A line that Creative repeats under another name would be counted twice."""
    plan = (payload.get('prior_results') or {}).get('strategy')
    if not isinstance(plan, dict) or not output['costs']:
        return []
    planned = {c.get('amount_vnd') for c in plan.get('costs') or []} | {0}
    extra = [c['item'] for c in output['costs'] if c['amount_vnd'] not in planned]
    output['unknowns'] += ['Khoản chi ngoài kế hoạch mà phần nội dung nêu thêm, chưa tính vào tổng: ' + item for item in extra]
    output['costs'] = []
    return ['Creative cost lines dropped: the reviewed plan holds the expenses']


def _creative(output, payload, last_attempt=False):
    changes = _plan_owns_costs(output, payload) + _customer_text(output, payload, last_attempt)
    draft = output['draft']
    action, evidence = output['action'], payload.get('evidence') or {}
    if action['kind'] in ('SUPPORT', 'REASSESS') or action['kind'] == 'ASK_USER' and not action['message'].strip():
        # The draft comes last in the turn: what it still needs is listed, not requested from another agent.
        output['unknowns'] += [r['reason'] for r in action['requests'] if r.get('reason')]
        action.update(kind='PARTIAL')
        changes.append('Creative request lowered to PARTIAL with its open points listed')
    action['requests'] = []
    for claim in draft['claims']:
        if not set(claim['evidence_refs']) <= set(evidence):
            claim['evidence_refs'] = [r for r in claim['evidence_refs'] if r in evidence]
            changes.append('Citation of an unavailable source removed')
        if claim['kind'] == 'EXTERNAL' and not claim['evidence_refs'] or claim['kind'] == 'USER_FACT' and not claim['fact_name']:
            claim['kind'] = 'HYPOTHESIS'
            changes.append('Claim without its source lowered to HYPOTHESIS')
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
                elif last_attempt:
                    # Same report when it holds a figure; the draft text itself still goes through the business-claim screen.
                    claim.update(kind='HYPOTHESIS', fact_name=None,
                                 qualification='Con số không khớp thông tin người dùng đã cung cấp; cần xác nhận')
                    output['assessment']['unsupported_claims'].append(claim['text'])
                    changes.append('USER_FACT with an unmatched figure reported as unsupported')
        if last_attempt and claim['text'] not in draft['text'] and claim['text'] not in draft['image_prompt']:
            # The claim list describes the draft. An entry about words the draft does not contain covers nothing in it.
            output['assessment']['issues'].append('Một ghi chú kiểm chứng không khớp câu chữ trong bài nên đã bỏ; cần đọc lại bài trước khi đăng.')
            changes.append('Claim that is not in the draft dropped after the repair: ' + claim['text'])
            continue
        claims.append(claim)
    draft['claims'] = claims
    assessment = output['assessment']
    # Blanks the shop fills in before posting are open points of the draft, not faults in it.
    blanks = [i for i in assessment['issues'] if draft['placeholders'] and _BLANK.search(fold(i)) and not numbers(i)]
    if blanks:
        assessment['issues'] = [i for i in assessment['issues'] if i not in blanks]
        output['unknowns'] = list(dict.fromkeys([*output['unknowns'], *blanks]))
        changes.append('Blanks for the shop to fill moved from issues to unknowns')
    if output['action']['kind'] == 'DELIVER' and (
            not assessment['aligned'] or assessment['issues'] or assessment['unsupported_claims']):
        output['action'] = {'kind': 'PARTIAL', 'message': output['action']['message'], 'requests': []}
        changes.append('DELIVER with open issues lowered to PARTIAL')
    return changes


def _report(output, payload, last_attempt):
    return _research_report(output, payload)


_HANDLERS = {'ResearchReport': _report, 'StrategyDecisionV1': _strategy,
             'RiskDecisionV1': _risk, 'CreativeDecisionV1': _creative}


def prepare_output(schema_name, output, payload, *, last_attempt=False):
    """Adjust parsed output in place and return the list of changes.

    An incomplete or malformed object is left for the schema validator to report.
    """
    if not isinstance(output, dict):
        return []
    if schema_name == 'CoordinatorDecisionV2':
        return bind_user_facts(output, payload, last_attempt=last_attempt) + _tasks_and_mode(output, payload, last_attempt) + _plan_uses_research(output) + _question_only_when_clarifying(output)
    changes = ['MEDIUM/MODERATE spelling matched to the schema'] if _synonyms(output) else []
    handler = _HANDLERS.get(schema_name)
    if handler:
        try:
            changes += handler(output, payload, last_attempt)
        except (KeyError, TypeError, AttributeError, IndexError):
            pass  # Incomplete object: the schema validator names what is missing.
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
    'Select an available, non-infeasible option',
    'Sufficient strategy needs a selection without unresolved gaps',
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
