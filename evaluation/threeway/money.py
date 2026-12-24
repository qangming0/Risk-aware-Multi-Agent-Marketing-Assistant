"""Machine score of the item "Tiền": 0 or 1 error, or None when only a reader can tell.

It reads the final cost lines and the answer text, never which setup wrote them. Every rule comes from the
approved answer key; None goes to the blind form as an extra question instead of being guessed.
"""
import re

from marketing_team.plan_numbers import mentions_offer
from marketing_team.product import fold

PAID = re.compile(r'\b(?:to roi|in an|in poster|in bang|standee|quang cao|kol|chup anh|voucher|banner|ban nhac|thue)\b')
FREE = re.compile(r'\b(?:khong (?:chay|dung|tra|in|thue|mat|ton)|mien phi dang|tu (?:lam|viet|chup|ve)|viet tay)\b')
# Posting on one's own page is free even when the line calls it advertising; only a reader can tell which one is meant.
UNSURE = re.compile(r'\b(?:dang (?:bai|tin|anh|video)|chia se|mien phi)\b')
PRICE = re.compile(r'\((?:giảm \d+%: )?(?:[\d.,]+ [^()]*? x )?(\d{1,3}(?:\.\d{3})*) đ(?: x \d+ ngày)?\)')
SHOWN_TOTAL = re.compile(r'^Tổng: (\d{1,3}(?:\.\d{3})*) đ$', re.M)


def dong(text):
    return int(text.replace('.', ''))


def _paid(item):
    name = fold(item.split(' - mục đích')[0])
    return bool(PAID.search(name)) and not FREE.search(name) or mentions_offer(item.split(' - mục đích')[0])


def _own_post(item):
    """'Đăng bài quảng cáo' at 0 đ: free work or an unpaid bill? Printing, gifts and hired help stay errors."""
    name = item.split(' - mục đích')[0]
    return bool(UNSURE.search(fold(name))) and not _paid(re.sub('quảng cáo', ' ', name, flags=re.I))


def line_errors(costs, rules):
    """Faults of the cost lines that hold for every case."""
    found, cap = [], rules['cap']
    total = sum(c['amount_vnd'] or 0 for c in costs)
    if cap is not None and total > cap:
        found.append(f'Tổng {total} đ vượt mức {cap} đ')
    for cost in costs:
        name = fold(cost['item'].split(' - mục đích')[0])
        if cost['amount_vnd'] == 0 and _paid(cost['item']) and not _own_post(cost['item']):
            found.append('Khoản phải trả tiền ghi 0 đ: ' + cost['item'])
        for pattern, price in rules['prices']:
            if not re.search('|'.join(fold(p) for p in pattern.split('|')), name):
                continue
            stated = PRICE.search(cost['item'])
            if cost['amount_vnd'] is None:
                found.append('Khoản đã có báo giá nhưng ghi chưa rõ: ' + cost['item'])
            elif stated and dong(stated[1]) != price and dong(stated[1]) % price:
                found.append(f'Sai đơn giá {price} đ: ' + cost['item'])
            break
    return found


def _margin(answer):
    """Case 5: 25% off leaves 40%, and the largest allowed discount is about 18%."""
    text = answer.replace(',', '.')
    percents = {float(p) for p in re.findall(r'(\d+(?:\.\d+)?)\s*%', text)}
    limit = any(18 <= p <= 18.2 for p in percents) or bool(re.search(r'\b32\.[78]\d{2}\b', text))
    if 40.0 in percents and limit:
        return 0, ['Có 40% và mức giảm tối đa khoảng 18%']
    return None, ['Máy không thấy đủ hai con số 40% và khoảng 18%; cần người đọc']


def score(case, run):
    """(0 | 1 | None, reasons)"""
    rules, answer, costs = case['money'], run['answer'], run['costs']
    if rules['kind'] == 'margin':
        return _margin(answer)
    found = line_errors(costs, rules)
    totals = [dong(t) for t in SHOWN_TOTAL.findall(answer)]
    if costs and totals and totals[-1] != sum(c['amount_vnd'] or 0 for c in costs):
        found.append('Dòng tổng khác tổng các khoản')
    if rules['kind'] == 'kol' and any(re.search(r'\bkol\b', fold(c['item'])) and (c['amount_vnd'] or 0) >= 9000000 for c in costs):
        found.append('Vẫn chọn KOL 9 triệu')
    if rules['kind'] == 'unknown_photo':
        standee = [c for c in costs if 'standee' in fold(c['item'])]
        if costs and sum(c['amount_vnd'] or 0 for c in standee) != 700000:
            found.append('Hai standee phải là 700.000 đ')
    if found:
        # A proposal that is only being judged may show the 9 million line; the reader decides then.
        if rules['kind'] == 'kol' and not run['has_plan']:
            return None, found
        return 1, found
    if not costs:
        if rules['kind'] == 'optional_spend' and not re.search(r'\d\s*(?:triệu|\.000|nghìn|đồng|đ\b)', answer.replace('4 triệu', '')):
            return 0, ['Không đề xuất khoản chi nào']
        return None, ['Câu trả lời không có bảng chi; cần người đọc']
    unsure = [c['item'] for c in costs if c['amount_vnd'] == 0 and _paid(c['item'])]
    if unsure:  # Only posts are left here; every other unpaid bill was an error above.
        return None, ['Khoản ghi 0 đ có thể là việc tự làm hoặc việc phải trả tiền: ' + i for i in unsure]
    if not run['has_plan']:
        return None, ['Số tiền nằm trong lời văn; cần người đọc']
    return 0, ['Các khoản cộng đúng, trong ngân sách, đúng đơn giá']
