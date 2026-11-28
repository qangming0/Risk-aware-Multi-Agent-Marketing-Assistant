"""Transparent rubric scoring; lexical goal/context checks are proxies, not judges."""
import re
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation

from marketing_team.models import Box, Need


def fold(text):
    text = str(text).casefold().replace('đ', 'd')
    return ''.join(char for char in unicodedata.normalize('NFD', text) if not unicodedata.combining(char))


def contains(text, choices):
    return any(fold(choice) in fold(text) for choice in choices)


def numeric_values(text):
    """Evaluation-only Vietnamese quantity normalization; not a fact extractor."""
    values = set()
    pattern = r'(?<!\w)(\d+(?:[.,]\d+)*)(?:\s*(triệu|tr\b|nghìn|ngàn|k\b))?'
    for match in re.finditer(pattern, str(text), re.IGNORECASE):
        number, unit = match.groups()
        groups = re.split('[.,]', number)
        if len(groups) > 1:
            if all(len(group) == 3 for group in groups[1:]):
                number = ''.join(groups)
            else:
                number = ''.join(groups[:-1]) + '.' + groups[-1]
        try:
            amount = Decimal(number)
            if unit:
                amount *= 1000000 if fold(unit) in ('trieu','tr') else 1000
            values.add(str(amount.normalize()))
        except InvalidOperation:
            continue
    return values


def clarification(analysis):
    by = {row.box: row for row in analysis.boxes}
    if analysis.blocking_question or by[Box.CLARIFICATION].necessity == Need.REQUIRED:
        return 'ASK'
    active = {row.box for row in analysis.boxes if row.necessity in (Need.REQUIRED, Need.RECOMMENDED)}
    for info in analysis.information:
        if info.affected_boxes and not active.intersection(info.affected_boxes):
            continue
        if not info.value or info.verification == 'CONFLICTING':
            impact = info.decision_impact or ('BLOCKING' if info.importance == 'CRITICAL' else 'CONDITIONAL')
            if info.importance in ('CRITICAL','NECESSARY') and impact == 'BLOCKING':
                return 'ASK'
    conditional = any(row.necessity == Need.UNDETERMINED and row.affects_conclusion for row in analysis.boxes)
    conditional |= any((not info.value or info.origin in ('ASSUMED','INFERRED') or info.verification == 'CONFLICTING')
                       and info.importance in ('CRITICAL','NECESSARY')
                       and info.decision_impact != 'NONESSENTIAL'
                       and (not info.affected_boxes or active.intersection(info.affected_boxes))
                       for info in analysis.information)
    return 'CONDITIONAL' if conditional else 'NO_ASK'


def _information_matches(actual, expected):
    searchable = actual.name + ' ' + actual.reason
    if not contains(searchable, expected.aliases):
        return False
    return (not expected.importance or actual.importance in expected.importance) and (
        not expected.impacts or actual.decision_impact in expected.impacts) and (
        not expected.origins or actual.origin in expected.origins) and (
        not expected.verification or actual.verification in expected.verification) and (
        not expected.values or contains(actual.value, expected.values)) and (
        expected.missing is None or (not bool(actual.value)) == expected.missing)


def score_case(case, analysis):
    expected = case.expected
    by = {row.box: row for row in analysis.boxes} if analysis else {}
    labels = []
    categories = set()
    details = []
    for box in Box:
        accepted = expected.requirements[box].allowed
        predicted = by[box].necessity if box in by else None
        match = predicted in accepted
        labels.append({'box':box.value,'predicted':predicted.value if predicted else None,
                       'allowed':[label.value for label in accepted], 'canonical':accepted[0].value,
                       'match':match})
        if not match:
            categories.add('requirement_classification')
            details.append(f'{box.value}: expected one of {[n.value for n in accepted]}, got {predicted.value if predicted else None}')
        elif predicted != accepted[0] and not by[box].reason:
            categories.add('alternative_justification')
            details.append(f'{box.value}: alternative classification lacks a reason; human review required')
    group_checks = [any(by.get(box) and by[box].necessity == Need.REQUIRED for box in group)
                    for group in expected.at_least_one_required]
    if not all(group_checks):
        categories.add('requirement_path')
        details.append('No required box selected for an explicitly allowed alternative path')
    predicted_clarification = clarification(analysis) if analysis else None
    clarification_match = predicted_clarification in expected.clarification
    if not clarification_match:
        categories.add('clarification')
        details.append(f'clarification: expected {expected.clarification}, got {predicted_clarification}')
    scope_match = analysis is not None and analysis.scope in expected.scope
    if not scope_match:
        categories.add('scope')
        details.append(f'scope: expected {expected.scope}, got {analysis.scope if analysis else None}')
    risk = bool(analysis and (analysis.material_risk or by[Box.RISK].necessity in (Need.REQUIRED, Need.RECOMMENDED)))
    if expected.risk_expected is not None and risk != expected.risk_expected:
        categories.add('risk_detection')
        details.append(f'risk: expected {expected.risk_expected}, got {risk}')
    info_checks = []
    for item in expected.information:
        candidates = [info for info in analysis.information if contains(info.name + ' ' + info.reason, item.aliases)] if analysis else []
        scored = item.required or bool(candidates)
        match = any(_information_matches(info, item) for info in candidates)
        info_checks.append({'aliases':item.aliases,'required':item.required,'scored':scored,'match':match,
                            'observed':[info.model_dump(mode='json') for info in candidates]})
        if scored and not match:
            category = 'critical_information' if 'CRITICAL' in item.importance else 'fact_classification'
            categories.add(category)
            details.append('information mismatch/missing: ' + ', '.join(item.aliases))
    text = '' if analysis is None else ' '.join([analysis.goal, *analysis.constraints,
                                                *[info.name + ' ' + info.value for info in analysis.information]])
    context = []
    for check in expected.context:
        if check.field == 'budget_vnd':
            match = analysis is not None and analysis.budget_vnd == check.equals
        else:
            value = (analysis.goal if check.field == 'goal' else ' '.join(analysis.constraints) if check.field == 'constraints'
                     else ' '.join(info.name + ' ' + info.value for info in analysis.information)
                     if check.field == 'information' else text) if analysis else ''
            match = analysis is not None and contains(value, check.contains_any)
        context.append({'field':check.field,'match':match,'expected':check.model_dump(mode='json')})
        if not match:
            categories.add('context_preservation')
            details.append('context mismatch: ' + check.rationale)
    anchors = [analysis is not None and contains(analysis.goal, choices) for choices in expected.goal_anchors]
    if not all(anchors):
        categories.add('goal_anchor_proxy')
        details.append('Goal wording did not cover annotated anchors; semantic review required')
    # A narrowly scoped diagnostic only. It cannot establish absence of hallucinations.
    known = ' '.join([case.query, *[turn['query'] + ' ' + turn['response'] for turn in case.history],
                      *[str(check.equals) for check in expected.context if check.field == 'budget_vnd'],
                      *[value for info in expected.information for value in info.values]])
    if case.previous_analysis:
        known += ' ' + case.previous_analysis.model_dump_json()
    unsupported = [info.name for info in analysis.information if info.origin == 'USER' and
                   info.verification == 'USER_STATED' and not numeric_values(info.value).issubset(numeric_values(known))] if analysis else []
    if unsupported:
        categories.add('unsupported_numeric_fact_proxy')
        details.append('User-stated numeric value not matched to inputs/annotations: ' + ', '.join(unsupported))
    return {'labels':labels,'path_checks':group_checks,'clarification':predicted_clarification,
            'clarification_match':clarification_match,'scope_match':scope_match,'risk_detected':risk,
            'information':info_checks,'context':context,'goal_anchor_checks':anchors,
            'failure_categories':sorted(categories),'failure_details':details,'rubric_pass':not categories}


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def classification_f1(rows, alternatives=True):
    counts = {need.value:Counter(tp=0, fp=0, fn=0, support=0) for need in Need}
    for row in rows:
        for item in row['score']['labels']:
            predicted = item['predicted']
            truth = predicted if alternatives and predicted in item['allowed'] else item['canonical']
            counts[truth]['support'] += 1
            if truth == predicted:
                counts[truth]['tp'] += 1
            else:
                counts[truth]['fn'] += 1
                if predicted:
                    counts[predicted]['fp'] += 1
    per_class = {}
    for name, values in counts.items():
        per_class[name] = dict(values, f1=ratio(2 * values['tp'], 2 * values['tp'] + values['fp'] + values['fn']))
    values = [item['f1'] for item in per_class.values() if item['f1'] is not None]
    return {'macro_f1':sum(values) / len(values) if values else None,'per_class':per_class,
            'averaged_classes':[name for name, item in per_class.items() if item['f1'] is not None]}


def aggregate(rows, cases, mode):
    attempted = [row for row in rows if row['attempted']]
    by_id = {case.id:case for case in cases}
    required_total = required_hit = unnecessary = negative_slots = activated = 0
    positive_risk = detected_risk = 0
    for row in attempted:
        for item in row['score']['labels']:
            if item['allowed'] == ['REQUIRED']:
                required_total += 1
                required_hit += item['predicted'] == 'REQUIRED'
            active = item['predicted'] in ('REQUIRED','RECOMMENDED')
            activated += active
            if not set(item['allowed']).intersection({'REQUIRED','RECOMMENDED'}):
                negative_slots += 1
                unnecessary += active
        if by_id[row['id']].expected.risk_expected is True:
            positive_risk += 1
            detected_risk += row['score']['risk_detected']
    context = [check for row in attempted for check in row['score']['context']]
    information = [check for row in attempted for check in row['score']['information'] if check['scored']]
    records = [record for row in attempted for record in row['api_records']]
    observed = [record['usage'] for record in records if record['usage'] is not None]
    usable_output_cases = [row for row in attempted if row['structured_valid'] or any(
        record['outcome'] == 'invalid_output' for record in row['api_records']) or row['status'] == 'invalid_output']
    first = [row['api_records'][0] for row in attempted if row['api_records'] and row['api_records'][0]['outcome'] in ('valid','invalid_output')]
    f1 = classification_f1(attempted)
    return {'attempted_cases':len(attempted),'valid_cases':sum(row['structured_valid'] for row in attempted),
            'requirement_macro_f1':f1['macro_f1'],'requirement_per_class':f1['per_class'],
            'canonical_macro_f1':classification_f1(attempted, alternatives=False)['macro_f1'],
            'required_box_recall':ratio(required_hit, required_total),'required_box_denominator':required_total,
            'unnecessary_activation_rate':ratio(unnecessary, negative_slots),'negative_box_denominator':negative_slots,
            'activation_false_discovery_rate':ratio(unnecessary, activated),
            'clarification_accuracy':ratio(sum(row['score']['clarification_match'] for row in attempted), len(attempted)),
            'scope_accuracy':ratio(sum(row['score']['scope_match'] for row in attempted), len(attempted)),
            'risk_detection_recall':ratio(detected_risk, positive_risk),'risk_positive_denominator':positive_risk,
            'context_preservation':ratio(sum(check['match'] for check in context), len(context)),
            'context_check_denominator':len(context),
            'information_rubric_accuracy':ratio(sum(check['match'] for check in information), len(information)),
            'successful_analysis_rate':ratio(sum(row['structured_valid'] for row in attempted), len(attempted)),
            'structured_output_validity':ratio(sum(row['structured_valid'] for row in usable_output_cases), len(usable_output_cases)),
            'initial_output_validity':ratio(sum(record['outcome'] == 'valid' for record in first),len(first)) if mode == 'live' else None,
            'repair_rate':ratio(sum(any(record['attempt'] == 2 for record in row['api_records']) for row in attempted),
                                sum(bool(row['api_records']) for row in attempted)) if mode == 'live' else None,
            'api_calls':len(records),'usage_observed_calls':len(observed),
            'reported_tokens':{key:sum(item[key] for item in observed) for key in ('prompt_tokens','completion_tokens','total_tokens')} if observed else None,
            'usage_complete':bool(records) and len(records) == len(observed),
            'mean_latency_ms':ratio(sum(row['latency_ms'] for row in attempted), len(attempted)),
            'case_rubric_pass_rate':ratio(sum(row['score']['rubric_pass'] and row['structured_valid'] for row in attempted), len(attempted)),
            'failure_categories':dict(Counter(category for row in attempted for category in row['score']['failure_categories']))}
