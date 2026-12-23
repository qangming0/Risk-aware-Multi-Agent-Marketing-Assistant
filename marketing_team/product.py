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
MEASURE = 'Cần đo khi chạy thử: '
UNSTATED_CONDITIONS = 'Điều kiện để chấp nhận phương án chưa được nêu rõ'
# Nobody can know these before the trial, so the owner is not asked; they are listed as things to measure.
FORECAST = re.compile(r'\b(?:cpc|cpm|cpa|ctr)\b|chuyen doi|phan hoi|ty le (?:click|tuong tac|quay lai)|toi uu|'
                      r'hieu qua (?:thuc te|cua)|hap dan|huong ung|muc do quan tam|moi (?:click|luot (?:click|nhap|bam))|'
                      r'(?:se|ty le|so nguoi|luong khach) (?:thuc te )?(?:se )?(?:dung|su dung) (?:ma|voucher|uu dai)|khach thuc te se|du bao|doi thu|canh tranh|xu huong|'
                      r'(?:gia|chi phi)(?: \w+){0,4} (?:quang cao|kenh|kol)\b', re.IGNORECASE)
_GAP_PREFIX = re.compile(r'^(?:rủi ro chưa xác định:\s*)?(?:hiện\s+)?(?:chưa|không)\s+(?:rõ|biết|có|xác định(?: được)?)\s+'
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


SYSTEM_NOTE = ' Hệ thống lưu ý:'


def _same_advice(a, b, *, part=False):
    """Two wordings of one piece of advice: the same figures and mostly the same words.

    With `part`, `b` may say more than `a`: a short mitigation next to the full condition.
    """
    from .product_output import numbers
    a, b = (t.split(SYSTEM_NOTE)[0] for t in (a, b))
    if part:
        a_words, b_words = (set(re.findall(r'[a-z]+', fold(t))) for t in (a, b))
        return bool(a_words) and numbers(a) <= numbers(b) and len(a_words & b_words) >= 0.6 * len(a_words)
    a_words, b_words = (set(re.findall(r'[a-z]+', fold(t))) for t in (a, b))
    small = min(len(a_words), len(b_words))
    return numbers(a) == numbers(b) and bool(small) and len(a_words & b_words) >= 0.75 * small


def shown_conditions(state, review_result):
    """Conditions to print, each once: the reviewer's corrections, or the mitigations when there are none."""
    report = review_result.review if review_result else None
    rows = [i.correction for i in (report.issues if report else []) if not i.blocking and i.correction]
    kept = []
    for row in rows or stated_conditions(state, review_result):
        if row.strip() and not any(_same_advice(row, k) for k in kept):
            text, _, note = row.strip().partition(SYSTEM_NOTE)
            kept.append(text if note and any(note in k for k in kept) else row.strip())  # One note is enough.
    return kept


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


def review_gaps(review_result, gaps):
    """The gaps that the independent review itself raised."""
    report = review_result.review if review_result else None
    raised = {g.strip() for g in (report.missing_information if report else [])}
    raised |= {'Rủi ro chưa xác định: ' + r.issue for r in review_result.risks if r.level == 'UNKNOWN'} if review_result else set()
    return [g for g in gaps if g in raised or g.strip() in raised]


def is_forecast(gap):
    return bool(FORECAST.search(fold(gap))) and not re.search(r'gia von|gia ban', fold(gap))


def questions_for(core_keys, gaps):
    from .owner_answer import plain_words
    questions = [q for key, _, q in CORE_FACTS if key in core_keys]
    if questions:
        # Other profit gaps follow from these facts; ask only the specific core questions.
        return questions[:MAX_QUESTIONS]
    for gap in gaps:
        if len(questions) >= MAX_QUESTIONS:
            break
        if gap == UNSTATED_CONDITIONS:
            continue  # The reviewer owes this, not the user; it stays listed as unconfirmed.
        text = plain_words(gap).strip().rstrip(' .')
        if not text.endswith('?'):
            text = _GAP_PREFIX.sub('', text).strip() or text
            text = 'Bạn có thông tin về ' + text[0].lower() + text[1:] + ' không?'
        question = text
        if question not in questions:
            questions.append(question)
    return questions[:MAX_QUESTIONS]


def measure_text(state):
    items = state.product.get('measure') or []
    return 'Cần đo trong lúc chạy thử, vì chưa ai biết trước:\n' + '\n'.join('- ' + i for i in measure_items(state)) if items else ''


def measure_items(state):
    from .owner_answer import plain_words
    rows = (plain_words(i).removeprefix(MEASURE).removeprefix('Chưa xác minh ').strip() for i in state.product.get('measure') or [])
    return list(dict.fromkeys(r[0].upper() + r[1:] for r in rows if r))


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
        strategy = owner_view(strategy)
        lines.append(strategy.text)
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
             'Poster sẽ được tạo sau khi bạn trả lời, để không tốn chi phí tạo ảnh cho một kế hoạch chưa duyệt. '
             'Nếu chưa có số liệu, hãy trả lời "không có số liệu" để đội ngũ tiếp tục với giả định.']
    return '\n\n'.join(p for p in parts if p)


def conditions_text(state):
    review = state.results.get(Box.RISK) or state.results.get(Box.COST)
    if not review or review.assessment != 'ACCEPTABLE_WITH_CONDITIONS':
        return ''
    from .owner_answer import plain_words
    conditions = shown_conditions(state, review)
    if not conditions:
        return ''
    return 'Điều kiện để chấp nhận phương án:\n' + '\n'.join('- ' + plain_words(c) for c in conditions)


def mock_cost_lines(cap):
    """Generic Mock fixture: three itemised lines adding up to 80% of the cap; 20% stays reserve."""
    if cap is None:
        return [Cost(item='Ngân sách thử nghiệm (chưa có mức trần)', amount_vnd=None, basis='UNKNOWN')]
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
    reserve = '' if cap is None else ' Dự phòng chưa phân bổ: ' + f'{cap - cap * 4 // 5:,}'.replace(',', '.') + ' đ (20%).'
    return '[Mock] Phương án thử nghiệm có điều kiện, chia thành ba khoản; chưa xác minh hiệu quả.' + reserve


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
