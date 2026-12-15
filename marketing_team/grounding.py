"""Scoped structural/literal guards, not a semantic factuality or entailment judge."""
import re
import unicodedata


def normalized(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


# Anchored business assertions, deliberately finite. Local qualification is allowed;
# neither an earlier proposal nor a USER_FACT covering a whole paragraph is a bypass.
_ASSERTIONS = (
    ('tên quán', r'(?:tên quán|business name)\s*[:：]\s*(?P<value>[^.;!\n]+)'),
    ('địa chỉ', r'(?:địa chỉ|address)\s*[:：]\s*(?P<value>[^;!\n]+?)(?=\.(?:\s|$)|[;!\n]|$)'),
    ('liên hệ', r'(?:liên hệ|contact|hotline)\s*[:：]\s*(?P<value>[^;!\n]+?)(?=\.(?:\s|$)|[;!\n]|$)'),
    ('cơ sở thực tế', r"(?:our caf[eé]'s actual (?:renovated )?interior|nội thất thực tế của quán|cơ sở thực tế đã cải tạo)"),
    ('giờ hoạt động', r'(?:giờ\s+mở\s+cửa|mở\s+cửa|open(?:ing hours)?)\s*[:：]?\s*(?P<value>\d{1,2}(?:(?::\d{2})|h(?:\d{2})?)?\s*(?:[-–—]|đến|to)\s*\d{1,2}(?:(?::\d{2})|h(?:\d{2})?)?)'),
    ('thực đơn', r'(?:menu gồm|thực đơn gồm|menu includes)\s*[:：]?\s*(?P<value>[^.;!\n]+)'),
    ('giá hoặc ưu đãi', r'(?:giảm|ưu đãi|khuyến mãi|giá|discount|price)\s*[:：]?\s*(?P<value>\d[\d.,]*\s*(?:%|đồng|vnđ|vnd|đ|₫|k|triệu))(?!\w)'),
    ('đánh giá khách hàng', r'(?:khách hàng đánh giá|customer rating)\s*[:：]?\s*(?P<value>\d(?:[.,]\d)?\s*(?:sao|stars?))'),
    ('lượng khách', r'(?:phục vụ|đón|serves?)\s+(?P<value>\d[\d.,]*\s*(?:khách|customers?)(?:\s+mỗi\s+ngày)?)'),
    ('kết quả kinh doanh', r'(?:(?:cam kết|đảm bảo|guarantee)\s+)?(?:doanh thu|doanh số|revenue|sales)\s*(?:tăng|increases?)\s*(?P<value>\d[\d.,]*\s*%)|(?:cam kết|đảm bảo)\s+tăng\s+(?:doanh số|doanh thu)\s*(?P<growth>\d[\d.,]*\s*%)'),
)
PATTERNS = [(category, re.compile(r'(?<!\w)' + pattern, re.I)) for category, pattern in _ASSERTIONS]
_QUALIFIED = re.compile(r'\b(?:đề xuất|gợi ý|ước tính|giả định|concept minh họa|hình minh họa|proposed|estimate|hypothetical|illustration)\b', re.I)


def qualified_clause(prefix):
    return bool(_QUALIFIED.search(re.split(r'[;.!?\n]', prefix)[-1]))
_ALIASES = {
    'tên quán': ('tên quán', 'business name', 'name'), 'địa chỉ': ('địa chỉ', 'address'),
    'liên hệ': ('liên hệ', 'contact', 'hotline'), 'giờ hoạt động': ('giờ', 'hours', 'schedule'),
    'thực đơn': ('menu', 'thực đơn'), 'giá hoặc ưu đãi': ('giá', 'price', 'ưu đãi', 'discount', 'khuyến mãi'),
}


def assertion_spans(text):
    """Return exact original spans even with decomposed Vietnamese Unicode."""
    chunks = re.finditer(r'.[\u0300-\u036f]*', text, re.S)
    normalized_text, offsets = '', []
    for chunk in chunks:
        value = unicodedata.normalize('NFC', chunk.group())
        normalized_text += value
        offsets.extend([(chunk.start(), chunk.end())] * len(value))
    for category, pattern in PATTERNS:
        for match in pattern.finditer(normalized_text):
            start, end = offsets[match.start()][0], offsets[match.end()-1][1]
            # Qualification applies to the current clause only.
            qualified = qualified_clause(normalized_text[:match.start()])
            value = match.groupdict().get('value') or match.groupdict().get('growth') or match.group()
            yield category, text[start:end], value, qualified


def _hours(value):
    value = normalized(value).replace('h', ':').replace('–', '-').replace('—', '-').replace('đến', '-').replace('to', '-')
    parts = re.findall(r'\d{1,2}(?::\d{2})?', value)
    return [p.split(':')[0].lstrip('0') + ':' + (p.split(':')[1] if ':' in p else '00') for p in parts]


def supplied_fact_covers(category, fragment, value, facts):
    aliases = _ALIASES.get(category, (category,))
    for fact in facts:
        if not any(alias in normalized(fact.name) for alias in aliases) or not fact.value:
            continue
        if category == 'giờ hoạt động':
            left, right = _hours(value), _hours(fact.value)
            if len(left) == len(right) == 2 and left == right:
                return True
        elif category == 'giá hoặc ưu đãi' and monetary_value(value) is not None and monetary_value(value) == monetary_value(fact.value):
            return True
        elif normalized(value).strip(' .:') == normalized(fact.value).strip(' .:'):
            return True
    return False


def monetary_value(value):
    """Strict VND representation; no concatenating unrelated digits into provenance."""
    from decimal import Decimal, InvalidOperation
    match = re.fullmatch(r'\s*(\d+(?:[.,]\d+)*)\s*(đồng|vnđ|vnd|đ|₫|k|triệu)?\s*', normalized(value))
    if not match:
        return None
    number, unit = match.groups()
    if re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+', number):
        number = number.replace('.', '').replace(',', '')
    else:
        number = number.replace(',', '.')
    try:
        amount = Decimal(number) * {'k':1000, 'triệu':1000000}.get(unit, 1)
        return int(amount) if amount == int(amount) else None
    except (InvalidOperation, ValueError):
        return None


def validate_research_grounding(report):
    """Do not claim complete coverage from evidence explicitly assessed weak/conflicting."""
    if report.completion != 'COMPLETE':
        return
    relevance = {a.evidence_id:a.relevance for a in report.evidence_assessments}
    for finding in report.findings:
        if finding.kind == 'EXTERNAL' and not any(relevance.get(r) == 'RELEVANT' for r in finding.evidence_refs):
            raise ValueError('Complete research requires relevant support for external findings')


def validate_synthesis(summary, state, original):
    """Reject demonstrated new contracts/facts; retain validated details on fallback."""
    if (summary.costs or summary.material_risk or summary.risks or summary.assessment or
            not set(summary.evidence_refs) <= set(state.evidence)):
        raise ValueError('Synthesis introduces unreviewed assertions')
    # Synthesis may summarize, but its contract does not authorize a new approval
    # or new numerical decision. Financial turns already use deterministic output.
    approvals = re.compile(r'đã được duyệt|đã phê duyệt|hoàn toàn khả thi|unconditionally approved|guaranteed', re.I)
    if any(normalized(m.group()) not in normalized(original) for m in approvals.finditer(summary.text)):
        raise ValueError('Synthesis introduces unreviewed approval')
    numbers = lambda text: {re.sub(r'(?<=\d)[.,](?=\d{3}(?:\D|$))', '', n) for n in re.findall(r'\d+(?:[.,]\d+)*', text)}
    if not numbers(summary.text) <= numbers(original):
        raise ValueError('Synthesis introduces new numerical assertions')
    facts = [i for i in state.analysis.information if i.origin == 'USER' and i.verification == 'USER_STATED']
    for category, fragment, value, qualified in assertion_spans(summary.text):
        if not qualified and normalized(fragment) not in normalized(original) and not supplied_fact_covers(category, fragment, value, facts):
            raise ValueError('Synthesis introduces unsupported business assertion')
    from .creative import _UNVERIFIED_BUSINESS_PATTERNS
    for category, pattern in _UNVERIFIED_BUSINESS_PATTERNS:
        for match in pattern.finditer(summary.text):
            if (not qualified_clause(summary.text[:match.start()]) and
                    normalized(match.group()) not in normalized(original) and
                    not supplied_fact_covers(category, match.group(), match.group(), facts)):
                raise ValueError('Synthesis introduces unsupported business assertion')
    # New explicit locators/citation tokens must come from validated context.
    for locator in re.findall(r'https?://[^\s]+|\bE\d+\b', summary.text):
        if locator not in original:
            raise ValueError('Synthesis introduces unavailable citation')
