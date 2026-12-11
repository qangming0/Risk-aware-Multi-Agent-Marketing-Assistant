import re
from .models import Box, AGENTS

# Deliberately conservative prototype filters, not a full DLP system.
PATTERNS = [
    re.compile(r'\bgsk_[A-Za-z0-9_-]{8,}'),
    re.compile(r'(?i)\b(?:sk-[a-z0-9_-]{8,}|(?:api[_ -]?key|password|mật khẩu|token)\s*[:=]\s*[^\s,;]+)'),
    re.compile(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b'),
    re.compile(r'(?<!\w)(?:\+84|0)(?:[ .-]?\d){9}(?!\d)'),
    re.compile(r'(?<!\d)\d{12,19}(?!\d)'),
]

def redact(text: str) -> str:
    for p in PATTERNS: text = p.sub('[REDACTED]', text)
    return text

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
    for clause in clauses:
        clause = clause.strip(' ,')
        if not clause:
            continue
        matches = list(action.finditer(clause))
        positive = [m for m in matches if not negation.search(clause[:m.start()].rstrip())]
        if positive and not advice.search(clause[:positive[0].start()]):
            forbidden.append(clause)
        else:
            permitted.append(clause)
    if not forbidden:
        return query.strip(), False, False
    return '; '.join(permitted), True, bool(permitted)

# Shared turn-level decisions and specialist refinements. HTTP caps live in ExecutionControls.
LIMITS.update(llm=32, strategy_refinements=2, creative_refinements=1, risk_cost_refinements=0, review=3)
