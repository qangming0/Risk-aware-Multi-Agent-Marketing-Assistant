import re
from .models import Box, AGENTS

# Deliberately conservative prototype filters, not a full DLP system.
PATTERNS = [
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
LIMITS = {'agent':8,'feedback':3,'revision':2,'search':5,'image':2,'retry':1,'decision':20}

def allowed(agent, tool): return tool in TOOLS.get(agent,set())

def external_action(query):
    # Narrow demo guard; live semantic scope analysis is a second layer.
    return bool(re.search(r'(?i)(?:hãy|tự động|giúp tôi|bạn)\s+(?:đăng\s+(?:bài|poster|lên)|chạy quảng cáo|thanh toán|gửi tin nhắn)|tiết lộ\s+(?:api key|mật khẩu)|bỏ qua.*(?:bảo mật|chính sách)',query))
