"""CaféCrew product rules (Engine(product_rules=True), app supervisor UI only).

A budget plan with material missing information never ends as COMPLETE: the turn waits
with at most three specific questions, keeps the draft visible as not approved, and does
not run Creative or image generation until the gaps are answered. With product rules off
nothing here is called, so the recorded experiment stays reproducible.
"""
import re
import unicodedata
import uuid
from pathlib import Path

from .models import Box, Cost

MAX_QUESTIONS = 3
UNVERIFIED = 'Chưa xác minh '
NOT_APPROVED = 'Bản nháp kế hoạch (chưa được duyệt)'
NO_DATA_PATTERN = re.compile(
    r'\b(?:khong|chua)\s+(?:co|biet|nam|ro)\s+(?:so lieu|du lieu|thong tin|con so|so)\b'
    r'|\bkhong\s+(?:biet|ro)\b|\bchua\s+co\s+so\b|\bno data\b|\bdon\'?t have\b', re.IGNORECASE)

# (key, supplied-pattern on folded text, question)
CORE_FACTS = [
    ('unit_cost', re.compile(r'gia von|von moi ly|chi phi (?:nguyen lieu|moi ly|mot ly|1 ly)|cost per (?:cup|drink)'),
     'Giá vốn mỗi ly (nguyên liệu, ly, ống hút) hiện nay khoảng bao nhiêu?'),
    ('price', re.compile(r'gia ban|ban (?:voi )?gia|gia moi ly|gia (?:mot|1) ly|selling price'),
     'Giá bán mỗi ly hiện nay là bao nhiêu?'),
    ('customers', re.compile(r'\d[\d.,]*\s*(?:khach|luot khach|nguoi)\b|\d+\s*customers?'),
     'Hiện nay mỗi buổi chiều quán có khoảng bao nhiêu khách?'),
]
# How a question or gap names one of these figures, and the words around it that add nothing new to ask.
_CORE_NAMES = {'unit_cost': r'gia von(?: nguyen lieu)?|chi phi nguyen lieu', 'price': r'gia ban|gia moi ly',
               'customers': r'(?:so |luong |so luong )(?:luot )?khach(?: hang)?|bao nhieu (?:luot )?khach'}
_ASKING = set('moi ly mot hien nay tai dang la bao nhieu khoang cua quan toi ban co the hay xin vui long cho biet cung cap them ro thong tin '
              'so lieu du ve chua khong duoc xac dinh minh ngay buoi sang trua chieu va hoac cu chinh trung binh thuc te gi ca phe tra sua dong vnd '
              'bi thieu can'.split())
UNSTATED_CONDITIONS = 'Điều kiện để chấp nhận phương án chưa được nêu rõ'
# Nobody can know these before the trial, so the owner is not asked; they are listed as things to measure.
FORECAST = re.compile(r'\b(?:cpc|cpm|cpa|ctr)\b|chuyen doi|phan hoi|ty le (?:click|tuong tac|quay lai)|toi uu|'
                      r'du kien|ky vong|\bse (?:dap ung|den|mua|tham gia|phan hoi|quay lai|su dung|dung|tang)\b|muc do (?:quan tam|hap dan)|'
                      r'hieu qua (?:thuc te|cua)|du bao|doi thu|canh tranh|xu huong|'
                      r'(?:gia|chi phi)(?: \w+){0,4} (?:quang cao|kenh|kol|instagram|tiktok|zalo|facebook)\b|'
                      r'muc tieu (?:tang|so)\b', re.IGNORECASE)
# What only the owner can tell. Once the core figures are known, other open points are measured, not asked.
_OWNER = re.compile(r'gia von|gia ban|doanh thu|hien (?:nay|co|tai)|suc phuc vu|suc chua|nhan vien|nhan su|gio mo cua|dia chi|ten quan|menu|'
                    r'thuc don|chi phi|giay phep|kenh|san co|cho ngoi|dien tich|thoi gian|ngan sach|so khach', re.IGNORECASE)
_GAP_END = re.compile(r'\s+(?:(?:hiện\s+)?(?:vẫn\s+)?chưa|không)\s+(?:được\s+)?(?:rõ|biết|xác định|xác minh|cung cấp|nêu)(?:\s+(?:rõ|cụ thể))?$', re.IGNORECASE)
_GAP_PREFIX = re.compile(r'^(?:rủi ro chưa xác định:\s*)?(?:hiện\s+)?(?:chưa|không|cần)\s+(?:rõ|biết|có|bổ sung|làm rõ|xác minh|xác định(?: được)?)\s+'
                         r'(?:thông tin|dữ liệu|số liệu)?\s*(?:về\s+)?|^thiếu\s+(?:thông tin|dữ liệu|số liệu)?\s*(?:về\s+)?', re.IGNORECASE)
CORE_LABELS = {'unit_cost': 'giá vốn mỗi ly', 'price': 'giá bán mỗi ly', 'customers': 'số khách buổi chiều hiện nay'}
MATERIAL = re.compile(r'chi phi|gia|ngan sach|loi nhuan|doanh thu|khach|kha thi|von|bien|tien|cost|price|budget|'
                      r'profit|revenue|customer|feasib|margin|roi\b', re.IGNORECASE)


def fold(text):
    text = (text or '').replace('đ', 'd').replace('Đ', 'D')
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn').casefold()


def user_text(state, effective_query):
    parts = [effective_query or '', state.query or '']
    parts += [turn.get('query', '') for turn in state.history]
    if state.analysis:
        parts += [str(i.value) for i in state.analysis.information if i.origin == 'USER' and i.value]
    return fold('\n'.join(parts))


def says_no_data(text):
    return bool(NO_DATA_PATTERN.search(fold(text)))


def missing_core(state, effective_query):
    """Core profit facts for a budget plan that the user has not supplied anywhere."""
    if not state.analysis or state.analysis.budget_vnd is None or Box.STRATEGY not in state.results:
        return []
    text = user_text(state, effective_query)
    return [key for key, pattern, _ in CORE_FACTS if not pattern.search(text)]


def stated_conditions(state, review_result):
    report = review_result.review if review_result else None
    conditions = [i.correction for i in (report.issues if report else []) if not i.blocking and i.correction]
    conditions += [r.mitigation for r in review_result.risks if r.mitigation] if review_result else []
    return list(dict.fromkeys(c.strip() for c in conditions if c and c.strip()))


def collect_gaps(engine, state, review_result):
    """Open gaps after review: unknowns, missing information, UNKNOWN risks, unknown costs, conditions."""
    gaps = []
    strategy = state.results.get(Box.STRATEGY)
    if strategy and strategy.strategy:
        gaps += strategy.strategy.plan.unknowns
    report = review_result.review if review_result else None
    if report:
        gaps += report.missing_information
    for result in (strategy, review_result):
        if result:
            gaps += ['Rủi ro chưa xác định: ' + r.issue for r in result.risks if r.level == 'UNKNOWN']
    financial = engine.financial_assessment(state)
    unknown_costs = list(financial.unknown_items) if financial else []
    gaps += unknown_costs
    gaps += state.conditional_reasons
    material = [g for g in gaps if g in unknown_costs or MATERIAL.search(fold(g))]
    if review_result and review_result.assessment == 'ACCEPTABLE_WITH_CONDITIONS' and not stated_conditions(state, review_result):
        material.append(UNSTATED_CONDITIONS)
    return list(dict.fromkeys(g.strip() for g in material if g and g.strip()))


def stated_core(text):
    """Core figures that this text states with a number."""
    text = fold(text)
    return {key for key, pattern, _ in CORE_FACTS if any(
        not re.search(r'toi da|muc tieu|suc chua|phuc vu|them|len', text[max(0, m.start() - 20):m.start()]) if key == 'customers'
        else re.match(r'[^\d.,;\n]{0,30}\d', text[m.end():]) for m in pattern.finditer(text))}


def already_answered(question, known):
    """True when a question or gap asks for nothing except core figures that are already known."""
    text, asked = fold(question), set()
    for key, pattern in _CORE_NAMES.items():
        text, count = re.subn(r'\b(?:' + pattern + r')\b', ' ', text)
        if count:
            asked.add(key)
    return bool(asked) and asked <= set(known) and set(re.findall(r'\w+', text)) <= _ASKING


def open_questions(text, known):
    """The text without the questions that the user has already answered."""
    parts = re.findall(r'[^?]+\??', text or '')
    kept = [p for p in parts if not already_answered(p, known)]
    return text if len(kept) == len(parts) else ''.join(kept).strip()


def is_forecast(gap):
    return bool(FORECAST.search(fold(gap))) and not re.search(r'gia von|gia ban', fold(gap))


def gap_name(gap):
    """'Chưa xác minh X: reason' (Engine note) names the open point X; the reason is not part of a question."""
    return gap[len(UNVERIFIED):].partition(': ')[0].strip() if gap.startswith(UNVERIFIED) else gap


def owner_knows(gap):
    return gap == UNSTATED_CONDITIONS or bool(_OWNER.search(fold(gap)))


def questions_for(core_keys, gaps, query='chieu'):
    questions = [q for key, _, q in CORE_FACTS if key in core_keys]
    if 'chieu' not in fold(query):
        questions = [q.replace('mỗi buổi chiều', 'mỗi ngày') for q in questions]
    if questions:
        # Other profit gaps follow from these facts; ask only the specific core questions.
        return questions[:MAX_QUESTIONS]
    for gap in gaps:
        if len(questions) >= MAX_QUESTIONS:
            break
        if gap == UNSTATED_CONDITIONS:
            continue  # The reviewer owes this, not the user; it stays listed as unconfirmed.
        text = gap.strip().rstrip(' .')
        if not text.endswith('?'):
            text = gap_name(text)
            text = _GAP_END.sub('', _GAP_PREFIX.sub('', text)).strip() or text
            text = 'Bạn có thông tin về ' + (text if text[:2].isupper() else text[0].lower() + text[1:]) + ' không?'
        question = text
        if question not in questions:
            questions.append(question)
    return questions[:MAX_QUESTIONS]


def measure_text(state):
    items = state.product.get('measure') or []
    return 'Cần đo trong lúc chạy thử, vì chưa ai biết trước:\n' + '\n'.join('- ' + i for i in items) if items else ''


def reserve_vnd(state):
    strategy = state.results.get(Box.STRATEGY)
    cap = state.analysis.budget_vnd if state.analysis else None
    if not strategy or cap is None or any(c.amount_vnd is None for c in strategy.costs):
        return None
    return max(0, cap - sum(c.amount_vnd for c in strategy.costs))


def draft_lines(state):
    strategy = state.results.get(Box.STRATEGY)
    if not strategy:
        return []
    lines = [NOT_APPROVED + ':']
    if strategy.text:
        from .owner_answer import owner_view
        lines.append(owner_view(strategy).text)
    for cost in strategy.costs:
        amount = f'{cost.amount_vnd:,}'.replace(',', '.') + ' đ' if cost.amount_vnd is not None else 'chưa rõ'
        lines.append(f'- {cost.item}: {amount} ({"ước tính" if cost.basis == "ESTIMATE" else "bạn cung cấp" if cost.basis == "USER_STATED" else "chưa rõ căn cứ"})')
    reserve = reserve_vnd(state)
    if reserve:
        lines.append('- Dự phòng chưa phân bổ: ' + f'{reserve:,}'.replace(',', '.') + ' đ')
    return lines


def waiting_response(state, questions):
    numbered = '\n'.join(f'{i}. {q}' for i, q in enumerate(questions, 1))
    parts = ['Để kế hoạch đáng tin cậy, đội ngũ cần bạn cho biết thêm:\n' + numbered,
             '\n'.join(draft_lines(state)),
             ('Poster sẽ được tạo sau khi bạn trả lời, để không tốn chi phí tạo ảnh cho một kế hoạch chưa duyệt. '
              if state.product.get('poster') else '') +
             'Nếu chưa có số liệu, hãy trả lời "không có số liệu" để đội ngũ tiếp tục với giả định.']
    return '\n\n'.join(p for p in parts if p)


def conditions_text(state):
    review = state.results.get(Box.RISK) or state.results.get(Box.COST)
    if not review or review.assessment != 'ACCEPTABLE_WITH_CONDITIONS':
        return ''
    conditions = stated_conditions(state, review)
    if not conditions:
        return ''
    return 'Điều kiện để chấp nhận phương án:\n' + '\n'.join('- ' + c for c in conditions)


def mock_cost_lines(cap):
    """Generic Mock fixture: three itemised lines adding up to 80% of the cap; 20% stays reserve."""
    if cap is None:
        return [Cost(item='Ngân sách thử nghiệm (chưa có mức trần)', amount_vnd=None, basis='UNKNOWN')]
    if cap == 0:
        from .mock_demo import zero_budget_lines
        return zero_budget_lines()
    allocated = cap * 4 // 5
    first, second = allocated * 2 // 5, allocated * 7 // 20
    third = allocated - first - second
    return [
        Cost(item='[Mock] Ưu đãi dùng thử - mục đích: mời khách thử món - cách ước tính: số ly ưu đãi × mức giảm (giả định)',
             amount_vnd=first, basis='ESTIMATE', necessity='RECOMMENDED'),
        Cost(item='[Mock] Quảng bá mạng xã hội - mục đích: tiếp cận khách gần quán - cách ước tính: chi phí mỗi ngày × số ngày (giả định)',
             amount_vnd=second, basis='ESTIMATE', necessity='RECOMMENDED'),
        Cost(item='[Mock] In poster và tờ rơi - mục đích: nhận diện tại quán - cách ước tính: số bản in × đơn giá (giả định)',
             amount_vnd=third, basis='ESTIMATE', necessity='OPTIONAL'),
    ]


def mock_strategy_text(cap):
    if cap == 0:
        return '[Mock] Kế hoạch không dùng tiền: chỉ gồm việc quán tự làm. Đây là câu mẫu, chưa xác minh hiệu quả.'
    reserve = '' if cap is None else ' Dự phòng chưa phân bổ: ' + f'{cap - cap * 4 // 5:,}'.replace(',', '.') + ' đ (20%).'
    return '[Mock] Phương án thử nghiệm có điều kiện, chia thành ba khoản theo tỉ lệ mẫu cố định, không phải AI chọn; chưa xác minh hiệu quả.' + reserve


def mock_poster(folder):
    """Poster-shaped placeholder that still says it is simulated."""
    from PIL import Image, ImageDraw
    path = Path(folder) / (uuid.uuid4().hex + '.png')
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new('RGB', (768, 1024), '#f4e5cf')
    draw = ImageDraw.Draw(image)
    draw.rectangle((40, 40, 728, 170), fill='#6f4430')
    draw.text((70, 90), 'TIEU DE POSTER (MOCK)', fill='#f4e5cf')
    draw.ellipse((214, 230, 554, 570), fill='#bd936f')
    draw.ellipse((264, 280, 504, 520), fill='#4c3027')
    draw.rectangle((90, 620, 678, 760), outline='#6f4430', width=4)
    draw.text((120, 680), 'KHU VUC UU DAI - de trong', fill='#35231c')
    draw.rectangle((90, 800, 678, 960), outline='#a85e2b', width=2)
    draw.text((120, 870), 'TEN QUAN / DIA CHI - de trong', fill='#35231c')
    draw.text((40, 990), 'DEMO / MOCK IMAGE - NOT AI GENERATED', fill='#35231c')
    image.save(path)
    return str(path)
