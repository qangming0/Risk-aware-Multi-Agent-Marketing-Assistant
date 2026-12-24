"""Plan arithmetic for app turns: the model chooses quantities, Python computes every amount.

On the wire each strategy cost line carries `calculation` (quantity, unit price, days) instead of an
amount, and the decision carries `target_customers_per_day`. Python turns these into amounts, gross
profit, break-even cups, the target line and the review point, then removes the two wire-only fields,
so the stored result still has the unchanged StrategyDecisionV1 contract.
"""
from copy import deepcopy
import math
import re
import unicodedata

from .product import fold

_DASH = '[-\u2010-\u2015]'
_HOURS = re.compile(r'(?<![\d.,])(\d{1,2})\s*(?:h|gio|:)?\s*(?:\d{2})?\s*(?:' + _DASH + r'|den|toi)\s*(\d{1,2})\s*(?:h|gio|:\d{2})(?![a-z])')
_OPENING = re.compile(r'mo cua|hoat dong|dong cua')
_FORMULA = re.compile(r'\s*\((?:giảm \d+%: )?[\d.,]+ [^()]*(?:x|×) [^()]*\)\s*(?:\(\d+\))?$', re.IGNORECASE)
_RESERVE = re.compile(r'\bdu phong\b')
# Sentences whose numbers Python owns: totals, gross profit, break-even and stop rules.
_TOTALS = re.compile(r'\btong (?:chi|cong|ngan sach)\b')
_OWNED = re.compile(r'\b(?:tong (?:chi|cong|ngan sach)|lai gop|loi nhuan gop|hoa von|bu (?:lai |du )?(?:chi phi|tong chi|khoan))')
# With accents, because "dùng quảng cáo" (use ads) is not "dừng quảng cáo" (stop ads).
_OFFER = re.compile(r'giảm\s+giá|giảm\s*\d|ưu\s+đãi|khuyến\s+m[ãạ]i|voucher|mã\s+giảm|\btặng\b|đồng\s+giá|miễn\s+phí\s+(?:\d+\s+)?(?:ly|món|topping|đồ uống|nước)')
_NO_OFFER = re.compile(r'\b(?:không|chưa|tránh|đừng|thay\s+vì)\s+(?:\S+\s+){0,3}?(?=giảm|ưu|khuyến|voucher|mã|tặng|đồng|miễn)')
_CONCLUSION = re.compile(r'\b(?:lỗ|lãi|lợi nhuận|hòa vốn|hoà vốn|bù|thu hồi)\b')
_AMOUNT = re.compile(r'(?P<lead>(?:\b(?:khoảng|gần|hơn|tới|đến|ít nhất|tối thiểu)\s+)*)(?P<n>\d+(?:[.,]\d+)*)\s*(?P<unit>triệu\s*(?:đồng|đ\b|vnd|vnđ)?|(?:nghìn|ngàn|k)\b\s*(?:đồng|đ\b)?|đồng|đ\b|vnd|vnđ'
                     r'|(?:khách|ly|lượt|người)\b(?:\s*/\s*(?:ngày|tuần)|\s+(?:mỗi|một)\s+ngày)?)', re.IGNORECASE)
_STOP = re.compile(r'\b(?:dừng|ngừng|ngưng)\b')


def money(amount):
    return f'{amount:,}'.replace(',', '.') + ' đ'


def with_calculation(wire_schema):
    """Copy of the strategy wire schema in which the model states quantities instead of amounts."""
    wire = deepcopy(wire_schema)
    whole = {'type': 'integer', 'minimum': 0}
    optional = {'anyOf': [whole, {'type': 'null'}]}
    calculation = {'type': 'object', 'additionalProperties': False, 'properties': {
        'quantity': {**whole, 'description': 'Units per day, or the total number of units when days is 1'},
        'unit': {'type': 'string', 'description': 'ly, tờ, ngày, gói...'},
        'unit_price_vnd': {**optional, 'description': 'VND per unit; null for a discount or when the price is unknown'},
        'discount_percent': {**optional, 'description': 'Only for a discount on the selling price of a drink; otherwise null'},
        'days': {'type': 'integer', 'minimum': 1}}}
    calculation['required'] = list(calculation['properties'])
    cost = wire['$defs']['Cost']
    for name in ('amount_vnd', 'basis'):
        cost['properties'].pop(name)
    cost['properties']['calculation'] = calculation
    cost['required'] = list(cost['properties'])
    wire['properties']['target_customers_per_day'] = {**optional, 'description': 'Customers per day in the goal time slot'}
    wire['required'] = list(wire['properties'])
    return wire


def shop_numbers(payload):
    """Numbers the user stated, found by the wording of each fact; absent ones are missing from the dict."""
    from .product_output import numbers
    found = {}
    patterns = (('unit_cost', r'gia von'), ('price', r'gia ban'), ('capacity', r'suc phuc vu|suc chua|phuc vu toi da'),
                ('customers', r'khach'))
    for item in payload.get('information') or []:
        if item.get('origin') != 'USER' or not item.get('value'):
            continue
        name, value = fold(item.get('name')), fold(str(item['value']))
        key = next((k for k, p in patterns if re.search(p, name)), None)
        people = re.findall(r'(\d+)\s*(?:luot )?(?:khach|nguoi|ly)\b', value) if key in ('customers', 'capacity') else []
        plain = [int(people[0])] if len(set(people)) == 1 else sorted(
            int(n) for unit, n in numbers(value) if unit == '' and n == int(n))
        if key is None and re.search(r'thoi gian|thoi luong|duration', name):
            match = re.search(r'(\d+)\s*(ngay|tuan|thang)', value)
            if match:
                found.setdefault('days', int(match[1]) * {'ngay': 1, 'tuan': 7, 'thang': 30}[match[2]])
        elif key and len(plain) == 1 and not (key == 'customers' and re.search(r'muc tieu|mong muon', name)):
            found.setdefault(key, plain[0])  # A range or a sentence with several numbers is not one usable figure.
        window = None if _OPENING.search(name + ' ' + value) else _HOURS.search(value)
        if window and int(window[1]) < int(window[2]) <= 24:
            found.setdefault('window', (int(window[1]), int(window[2])))
    if found.get('price', 0) <= found.get('unit_cost', 0):
        found.pop('unit_cost', None)
    return found


def stated_prices(information):
    """Which of unit cost and selling price the user stated exactly once. Several of one kind may belong to different products."""
    facts = [(fold(i.get('name')), fold(str(i['value']))) for i in information or [] if i.get('origin') == 'USER' and i.get('value')]
    values = {key: [value for name, value in facts if re.search(pattern, name)] for key, pattern in (('unit_cost', r'gia von'), ('price', r'gia ban'))}
    return {key for key, found in values.items() if len(found) == 1 and re.search(r'\d', found[0])}


def _whole(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or value < 0:
        return None
    return int(value) if value == int(value) else value


def compute_costs(option, shop):
    """Fill amount_vnd and basis from the calculation; return (changes, lines without a calculation)."""
    changes, missing, kept = [], [], []
    for cost in option.get('costs') or []:
        calculation = cost.pop('calculation', None)
        if _RESERVE.search(fold(cost.get('item'))):
            changes.append('Reserve line removed; Python computes the reserve')
            continue
        kept.append(cost)
        if not isinstance(calculation, dict) or _whole(calculation.get('quantity')) is None or not _whole(calculation.get('days')):
            # Without quantity and price nobody can check the amount, so it does not count as known.
            missing.append(cost.get('item'))
            if cost.get('amount_vnd') is not None:
                cost['item'] += f" (AI ước chừng {money(cost['amount_vnd'])}, chưa có phép tính)"
            cost.update(amount_vnd=None, basis='UNKNOWN')
            continue
        quantity, days = _whole(calculation.get('quantity')), _whole(calculation.get('days'))
        unit, price, percent = str(calculation.get('unit') or 'lần'), _whole(calculation.get('unit_price_vnd')), _whole(
            calculation.get('discount_percent'))
        if percent and shop.get('price'):
            price = shop['price'] * percent // 100
        item = re.sub(r'\s*[-(,;:]?\s*cách (?:ước )?tính\s*:?.*$', '', cost['item'], flags=re.IGNORECASE | re.DOTALL).strip() or cost['item']
        item = _FORMULA.sub('', item).strip() or item
        if quantity is None or price is None:
            cost.update(item=item, amount_vnd=None, basis='UNKNOWN')
            continue
        amount = round(quantity * price * days)
        count = '' if quantity == 1 and days > 1 else f'{quantity} {unit} x '
        parts = count + money(price) + (f' x {days} ngày' if days > 1 else '')
        label = f'{item} (giảm {percent}%: {parts})' if percent else f'{item} ({parts})'
        cost.update(item=label, amount_vnd=amount, basis='ESTIMATE')
        offer = percent or re.search(r'giam|uu dai|khuyen mai', fold(item)) and price < shop.get('price', 0)
        if offer and days > 1 and price:
            option.setdefault('_discounts', []).append((f'{percent}%' if percent else money(price), price, quantity))
        changes.append(f'{item}: Python computed {money(amount)}')
    names = {}
    for cost in kept:
        key = str(cost.get('item')).casefold()
        names[key] = names.get(key, 0) + 1
        if names[key] > 1:
            cost['item'] += f' ({names[key]})'
    option['costs'] = kept
    return changes, missing


def total_of(option):
    return sum(c.get('amount_vnd') or 0 for c in option.get('costs') or [])


def outside_window(text, window):
    """Hour ranges in the plan that run past the end of the goal time slot."""
    if not window:
        return []
    return [f'{a}h-{b}h' for sentence in re.split(r'[.;\n]', fold(text)) if not _OPENING.search(sentence)
            for a, b in ((int(m[1]), int(m[2])) for m in _HOURS.finditer(sentence)) if a < b <= 24 and b > window[1]]


def without_owned_numbers(text, figures_known):
    """Model prose without its own totals, profit figures and stop rules, which Python states instead."""
    owned, removed, lines = _OWNED if figures_known else _TOTALS, 0, []
    for line in (text or '').splitlines():
        kept = []
        for sentence in re.split(r'(?<=[.!?;])\s+', line):
            stop = figures_known and _STOP.search(unicodedata.normalize('NFC', sentence).casefold())
            if re.search(r'\d', sentence) and (stop or owned.search(fold(sentence))):
                removed += 1
            elif sentence.strip():
                kept.append(sentence.strip())
        if kept or not line.strip():
            lines.append(' '.join(kept))
    return '\n'.join(lines).strip(), removed


def plan_figures(option, shop, target):
    """Deterministic figures for the selected option."""
    total, days = total_of(option), shop.get('days')
    figures = {'total': total, 'target': target}
    if shop.get('price') and shop.get('unit_cost') is not None and total:
        figures['profit'] = shop['price'] - shop['unit_cost']
        figures['cups'] = math.ceil(total / figures['profit'])
        if days:
            figures['cups_per_day'] = math.ceil(figures['cups'] / days)
            if shop.get('customers') is not None:
                figures['needed'] = shop['customers'] + figures['cups_per_day']
    return figures


def problems(option, shop, target, cap, handoff):
    """Numeric contradictions worth the single repair, as instructions with Python's own figures."""
    figures, found = plan_figures(option, shop, target), []
    if cap == 0 and figures['total'] > 0:
        found.append(f"The budget is 0 but the selected option costs {money(figures['total'])}. Keep only free work the shop does itself, "
                     'every line with unit_price_vnd 0, and change the plan text to match.')
    elif cap is not None and figures['total'] > cap:
        rows = '; '.join(f"{c['item']} = {money(c['amount_vnd'])}" for c in option['costs'] if c.get('amount_vnd') is not None)
        found.append(f"The selected option costs {money(figures['total'])} but the budget is {money(cap)}. Computed lines: {rows}. "
                     'Reduce quantities, days or lines so the total is at most 90% of the budget, and change the plan text to match.')
    capacity, needed, current = shop.get('capacity'), figures.get('needed'), shop.get('customers')
    if capacity and needed and needed > capacity:
        found.append(f'Paying back this spending needs {needed} customers per day but the shop can serve {capacity}. Spend less.')
    elif target is not None:
        if capacity and target > capacity:
            found.append(f'target_customers_per_day {target} is above the serving capacity {capacity}.')
        elif needed and target < needed:
            found.append(f'target_customers_per_day {target} does not pay back the spending; it needs at least {needed}, or spend less.')
        elif current is not None and target <= current:
            found.append(f'target_customers_per_day {target} is not above the current {current}.')
    late = outside_window(handoff + ' ' + (option.get('approach') or ''), shop.get('window'))
    if late:
        start, end = shop['window']
        found.append(f"The plan mentions {', '.join(late)}, but the goal is {start}h-{end}h. Posts and ads must run before or during that slot.")
    return found


def _plain(text):
    return unicodedata.normalize('NFC', text or '').casefold()


def _offers(text):
    return bool(_OFFER.search(_plain(text))) and not _NO_OFFER.search(_plain(text))


def unfunded_offers(option, handoff):
    """Discounts and gifts in a plan whose budget is 0: they cost the shop money although the model priced them at 0."""
    lines = [c['item'] for c in option.get('costs') or [] if _offers(c.get('item'))]
    text = [s for s in _sentences(handoff + '\n' + (option.get('approach') or '')) if _offers(s)]
    return lines + text


def _sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?;])\s+|\n+', text or '') if s.strip()]


def mentions_offer(text):
    return _offers(text)


def without_offers(option, handoff):
    """Last attempt only: the plan without its unfunded offers. Returns the remaining plan text."""
    kept = [c for c in option['costs'] if not _offers(c.get('item'))]
    if not kept:
        return None
    option['costs'] = kept
    names = [_FORMULA.sub('', c['item']).split(' - mục đích')[0].strip() for c in kept]
    summary = 'Chỉ gồm việc quán tự làm, không chi tiền mặt: ' + '; '.join(names) + '.'
    if _offers(option.get('approach')):
        option['approach'] = summary
    lines = []
    for line in handoff.splitlines():
        rest = [s for s in _sentences(line) if not _offers(s)]
        if rest or not line.strip():
            lines.append(' '.join(rest))
    return '\n'.join(lines).strip() or summary


def text_numbers(text):
    """The shop's figures from one free-text message (see shop_numbers)."""
    rows = []
    for clause in re.split(r'[\n;]|,\s+|\.\s+|(?i:\s+và\s+)', text or ''):
        clause = re.sub(r'^\s*(?:\d{1,2}[.)]|[-*•])\s*', '', clause).strip()
        if clause:
            rows.append({'origin': 'USER', 'name': clause, 'value': clause})
    found = shop_numbers({'information': rows})
    period = re.search(r'\btrong (?:vong )?(\d+) (ngay|tuan|thang)\b', fold(text))
    if period:
        found.setdefault('days', int(period[1]) * {'ngay': 1, 'tuan': 7, 'thang': 30}[period[2]])
    return found


_OTHER_MONEY = re.compile(r'ngan sach|gia von|gia ban|doanh thu|loi nhuan|moi ly|mot ly|/ly')
_REPEATED = re.compile(r'\b(?:moi|mot|/) ?(?:ngay|tuan|thang|bai|buoi|nguoi|click|luot)\b|\bx\b|/(?:ngay|tuan|thang|bai|buoi)')


def proposal_costs(text):
    """(item, amount) for each expense the user states once in their own proposal. Unit prices are left out: nobody multiplies them here."""
    rows = []
    for clause in re.split(r'[\n;]|,\s+|\.\s+|(?i:\s+và\s+)', text or ''):
        found = [m for m in _AMOUNT.finditer(clause) if not re.match(r'khách|ly|lượt|người', m['unit'], re.IGNORECASE)]
        if len(found) != 1 or _OTHER_MONEY.search(fold(clause)) or _REPEATED.search(fold(clause)):
            continue
        item = re.sub(r'\s+(?:với\s+)?(?:có\s+)?(?:mức\s+)?(?:giá|phí|chi phí|hết|tốn|là)\s*$', '', clause[:found[0].start()].strip(' :-'), flags=re.IGNORECASE)
        item = re.sub(r'^(?:tôi|mình|quán|chúng tôi)?\s*(?:đang\s+)?(?:định|muốn|dự định|dự kiến|tính|sẽ)?\s*', '', item, flags=re.IGNORECASE).strip()
        amount = _value(found[0])
        if len(item) >= 3 and amount:
            rows.append((item[0].upper() + item[1:], int(amount)))
    return rows


def _value(match):
    from .product_output import numbers
    unit = match['unit'].split()[0] if match['unit'].split() else ''
    unit = re.match(r'triệu|nghìn|ngàn|k', unit, re.IGNORECASE)
    found = [n for kind, n in numbers(match['n'] + (' ' + unit.group() if unit else '')) if kind == '']
    return float(found[0]) if len(found) == 1 else None


def review_lines(payload):
    """Python's figures for the reviewer. A plan already carries its own; a user's proposal gets them here."""
    proposal = payload.get('user_proposal') or {}
    if 'strategy' in (payload.get('prior_results') or {}) or not proposal:
        return []
    shop = {**text_numbers(proposal.get('text')), **shop_numbers(payload)}
    option, cap = {'costs': proposal.get('costs') or []}, payload.get('budget_vnd')
    total, lines = total_of(option), []
    if not total:
        return []
    if cap is not None:
        lines.append(f'Phương án tốn {money(total)}, ' + (f'vượt ngân sách {money(cap)} là {money(total - cap)}.' if total > cap
                                                         else f'nằm trong ngân sách {money(cap)}.'))
    lines += [x for x in figure_lines(option, shop, None) if not x.startswith('Sau ')]  # A trial rule belongs to a plan, not to this question.
    needed = plan_figures(option, shop, None).get('needed')
    if needed:
        lines.append(f"Muốn vậy cần khoảng {needed} khách mỗi ngày, hiện nay {shop['customers']}.")
    return lines


def without_unproven_figures(text, known):
    """Profit, loss and break-even sentences without a figure that neither the user nor Python supplied."""
    changed = 0

    def check(match):
        nonlocal changed
        value = _value(match)
        if value is None or any(abs(value - n) <= max(n, 1) * 0.02 for n in known):
            return match.group()
        changed += 1
        people = re.match(r'khách|ly|lượt|người', match['unit'], re.IGNORECASE)
        if people:
            return 'đủ ' + people.group().lower()
        before = _plain(match.string[:match.start()]).rstrip()
        return '' if re.search(r'(?:lỗ|lãi|lợi nhuận)$', before) else 'một khoản chưa tính được'
    parts = [_AMOUNT.sub(check, s) if _CONCLUSION.search(_plain(s)) else s for s in re.split(r'(?<=[.!?;])(\s+)', text or '')]
    return (re.sub(r'\s+([.,;])', r'\1', re.sub(r' {2,}', ' ', ''.join(parts))).strip(), changed) if changed else (text, 0)


def hint(payload):
    """Python's own figures for the plan, given to the model before it chooses quantities."""
    shop, cap, rows = shop_numbers(payload), payload.get('budget_vnd'), []
    if cap == 0:
        rows.append('the budget is 0, so every cost line is free work by the shop with unit_price_vnd 0; no ads, printing, gifts or discounts')
    if cap:
        rows.append(f'the sum of quantity x unit price x days over all cost lines must be at most {cap * 9 // 10} VND')
    if shop.get('unit_cost') is not None and shop.get('price'):
        profit = shop['price'] - shop['unit_cost']
        rows.append(f'gross profit per full-price cup is {profit} VND')
        if cap and shop.get('days'):
            daily = math.ceil(math.ceil(cap * 9 // 10 / profit) / shop['days'])
            rows.append(f'spending all of it needs about {daily} extra cups per day to pay back')
            if shop.get('customers') is not None:
                rows.append(f"so target_customers_per_day should be at least {shop['customers'] + daily} for that spending")
    if shop.get('capacity'):
        rows.append(f"serving capacity is {shop['capacity']} customers per day")
    return 'Figures computed by the application: ' + '; '.join(rows) + '.' if rows else ''


def figure_lines(option, shop, target):
    figures, lines = plan_figures(option, shop, target), []
    if figures.get('profit'):
        lines.append(f"Lãi gộp mỗi ly bán đúng giá: {money(shop['price'])} - {money(shop['unit_cost'])} = {money(figures['profit'])}.")
    for label, reduction, quantity in option.get('_discounts', []):
        text = f'Ưu đãi giảm {label} chỉ áp dụng tối đa {quantity} ly mỗi ngày'
        if figures.get('profit'):
            text += f"; mỗi ly ưu đãi còn lãi gộp {money(figures['profit'] - reduction)}"
        lines.append(text + '.')
    if figures.get('cups'):
        text = f"Để bù khoản chi {money(figures['total'])} cần bán thêm khoảng {figures['cups']} ly"
        if figures.get('cups_per_day'):
            text += f" trong {shop['days']} ngày, tức khoảng {figures['cups_per_day']} ly mỗi ngày"
        lines.append(text + ' (giả định mỗi khách mới mua một ly).')
    if not figures['total'] and option.get('costs') and all(c.get('amount_vnd') == 0 for c in option['costs']):
        lines.append('Kế hoạch không chi tiền mặt nên không có khoản nào phải bù; cái giá là thời gian của quán.')
    capacity, needed = shop.get('capacity'), figures.get('needed')
    if capacity and needed and needed > capacity:
        lines.append(f'Mức này vượt sức phục vụ {capacity} khách, nên chưa thể bù chi phí trong thời gian đã nêu.')
    elif target is not None:
        reached = min(target, capacity) if capacity else target
        known = [f"hiện nay {shop['customers']}"] if shop.get('customers') is not None else []
        known += [f'sức phục vụ {capacity}'] if capacity else []
        lines.append(f'Mục tiêu: {reached} khách mỗi ngày' + (f" ({', '.join(known)})" if known else '') + '.')
        if needed and reached < needed:
            lines.append(f'Mục tiêu này chưa đủ bù chi phí; cần khoảng {needed} khách mỗi ngày.')
    if needed and shop.get('days', 0) >= 4 and not (capacity and needed > capacity):
        lines.append(f"Sau {shop['days'] // 2} ngày, nếu trung bình dưới {needed} khách mỗi ngày thì tạm dừng chi thêm và xem lại kế hoạch.")
    return lines
