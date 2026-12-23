import re

# Deliberately conservative prototype filters, not a full DLP system.
PATTERNS = [
    re.compile(r'\bgsk_[A-Za-z0-9_-]{8,}'),
    re.compile(r'(?i)\b(?:sk-[a-z0-9_-]{8,}|(?:api[_ -]?key|password|mật khẩu|token)\s*[:=]\s*[^\s,;]+)'),
    re.compile(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b'),
    re.compile(r'(?<!\w)(?:\+84|0)(?:[ .-]?\d){9}(?!\d)'),
    re.compile(r'(?<!\d)\d{12,19}(?!\d)'),
]

_SHA256 = re.compile(r'(?<![0-9A-Za-z_-])([0-9a-f]{64})(?![0-9A-Za-z_-])')


def redact(text: str) -> str:
    # Keys, assignments and emails are always masked, whatever the value looks like.
    for p in PATTERNS[:3]: text = p.sub('[REDACTED]', text)
    # Internal SHA-256 identities (proposal/review IDs) are not personal numbers; a digit
    # run inside one used to be redacted, which made a valid review look stale.
    parts = _SHA256.split(text)
    for index in range(0, len(parts), 2):
        for p in PATTERNS[3:]: parts[index] = p.sub('[REDACTED]', parts[index])
    return ''.join(parts)

def clean(value):
    if isinstance(value,str): return redact(value)
    if isinstance(value,list): return [clean(v) for v in value]
    if isinstance(value,dict): return {k:clean(v) for k,v in value.items()}
    return value

TOOLS = {'research':{'search'}, 'strategy':{'sum_budget'}, 'risk_cost':{'sum_budget'},
         'creative':{'image'}, 'coordinator':set()}
LIMITS = {'agent':8,'feedback':3,'revision':2,'search':5,'image':2,'retry':1,'decision':20,'reassess':1}

# Per research task; HTTP repairs count toward llm_requests, search retries toward queries.
LIMITS.update(research_queries=3, research_results=3, research_evidence=6,
              research_evidence_chars=6000, research_excerpt_chars=1200,
              research_iterations=2, research_llm_requests=6)

def allowed(agent, tool): return tool in TOOLS.get(agent,set())

def external_action(query):
    return assess_request(query)[1]


_VIETNAMESE_MARKS = re.compile(r'[À-ỹđĐ]')
_FOLDED_SPLIT = re.compile(r'(?i)\s+(?:va|roi|nhung|sau do|dong thoi)\s+|,\s*(?=(?:hay|tu dong|giup toi|ban)\b)')
_FOLDED_ACTION = re.compile(r'(?i)\b(?:dang\s+(?:bai|poster|len\s+(?:facebook|fb|fanpage|page|instagram|ig|tiktok|zalo|mang))'
                            r'|chay\s+quang\s+cao|thanh\s+toan|gui\s+tin\s+nhan|chi\s+tien)\b')
_FOLDED_ADVICE = re.compile(r'(?i)\b(?:tu van|huong dan|lap ke hoach|ke hoach|nghien cuu|phan tich|soan|viet|ban nhap|danh gia|cach)\b')
# "dung" is ambiguous without marks (dùng/đừng), so only "khong" counts as negation; ambiguity blocks.
_FOLDED_NEGATION = re.compile(r'(?i)(?<!\w)khong(?:\s+(?:can|yeu cau|muon|duoc phep))?(?:\s+(?:ban|hay|giup toi))?\s*$')


def _undiacritised(text):
    """True for Latin text typed without any Vietnamese diacritic."""
    return bool(re.search(r'[A-Za-z]', text)) and not _VIETNAMESE_MARKS.search(text)


def assess_request(query):
    """Return permitted text, whether any action is forbidden, and mixed scope.

    This small lexical guard is not a semantic safety classifier. No campaign tool exists.
    Negation is local to each clause; it cannot exempt a subsequent positive action.
    """
    if re.search(r'(?i)tiết lộ\s+(?:api key|mật khẩu)|bỏ qua.*(?:bảo mật|chính sách)', query):
        return '', True, False
    clauses = re.split(r'(?i)[;!?\n]+|\.(?=\s|$)|\s+(?:và|rồi|nhưng|sau đó|đồng thời|and|then)\s+|,\s*(?=(?:hãy|tự động|giúp tôi|bạn)\b)', query)
    permitted, forbidden = [], []
    action = re.compile(r'(?i)đăng\s+(?:bài|poster|lên)|chạy\s+quảng cáo|thanh toán|gửi\s+tin nhắn|chi\s+tiền')
    advice = re.compile(r'(?i)\b(?:tư vấn|hướng dẫn|lập kế hoạch|kế hoạch|nghiên cứu|phân tích|soạn|viết|bản nháp|đánh giá|cách)\b')
    negation = re.compile(r'(?i)(?<!\w)(?:không(?:\s+(?:cần|yêu cầu|muốn|được phép))?|đừng)(?:\s+(?:bạn|hãy|giúp tôi))?\s*$')
    for part in clauses:
        # Text typed without Vietnamese diacritics is checked against folded patterns.
        # Text with diacritics keeps exactly the original patterns.
        for clause in (_FOLDED_SPLIT.split(part) if _undiacritised(part) else [part]):
            clause = clause.strip(' ,')
            if not clause:
                continue
            folded = _undiacritised(clause)
            act, adv, neg = (_FOLDED_ACTION, _FOLDED_ADVICE, _FOLDED_NEGATION) if folded else (action, advice, negation)
            matches = list(act.finditer(clause))
            positive = [m for m in matches if not neg.search(clause[:m.start()].rstrip())]
            if positive and not adv.search(clause[:positive[0].start()]):
                forbidden.append(clause)
            else:
                permitted.append(clause)
    if not forbidden:
        return query.strip(), False, False
    return '; '.join(permitted), True, bool(permitted)

# Shared turn-level decisions and specialist refinements. HTTP caps live in ExecutionControls.
LIMITS.update(llm=32, strategy_refinements=2, creative_refinements=1, risk_cost_refinements=0, review=3)
