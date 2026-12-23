"""Mock mode (product rules only): real arithmetic on the user's figures around fixed sample sentences.

Nothing here writes marketing ideas or imitates an AI answer. The reviewer's figures are computed from what the
user typed, so the numbers follow the request; every sentence that is a fixed sample says so.
"""
import math
import re

from .models import Box, Cost, Risk
from .plan_numbers import money, shop_numbers

SAMPLE = '[Mock] Các con số dưới đây được tính từ số liệu bạn đưa; lời nhận xét là câu mẫu, không phải AI phân tích.'
FREE_LINES = (('Đăng bài trên trang sẵn có của quán', 'nhắc khách quanh quán'),
              ('Bảng viết tay tại quầy', 'giới thiệu món cho khách đang ngồi'),
              ('Nhờ khách quen giới thiệu bạn bè', 'kéo khách mới'))


def zero_budget_lines():
    """A plan without money has only work the shop can do itself, not paid items at 0 đ."""
    return [Cost(item=f'[Mock] {item} - mục đích: {why} - không tốn tiền mặt, chỉ tốn công', amount_vnd=0, basis='ESTIMATE',
                 necessity='RECOMMENDED') for item, why in FREE_LINES]


def typed_numbers(state, effective_query):
    """The shop's figures from this request and, for a follow-up, from earlier messages. Newest wins."""
    found = {}
    for text in [effective_query, *(turn.get('query', '') for turn in reversed(state.history))]:
        rows = []
        for clause in re.split(r'[\n;]|,\s+|\.\s+|(?i:\s+và\s+)', text or ''):
            clause = re.sub(r'^\s*(?:\d{1,2}[.)]|[-*•])\s*', '', clause).strip()
            if clause:
                rows.append({'origin': 'USER', 'name': clause, 'value': clause})
        for key, value in shop_numbers({'information': rows}).items():
            found.setdefault(key, value)
    return found


def review_plan(state, effective_query):
    """(text, risks) for the reviewer, or None when price, unit cost or customers are not known."""
    shop, strategy, cap = typed_numbers(state, effective_query), state.results.get(Box.STRATEGY), state.analysis.budget_vnd
    if strategy is None or not {'price', 'unit_cost', 'customers'} <= set(shop):
        return None
    profit = shop['price'] - shop['unit_cost']
    total = sum(c.amount_vnd or 0 for c in strategy.costs)
    if profit <= 0:
        return None
    lines = [SAMPLE, f"- Lãi gộp mỗi ly: {money(shop['price'])} - {money(shop['unit_cost'])} = {money(profit)}, bằng {round(profit * 100 / shop['price'])}% giá bán."]
    if not total:
        lines.append('- Kế hoạch không chi tiền mặt nên không có khoản nào phải bù; cái giá là thời gian của nhân viên.')
        return '\n'.join(lines), [Risk(level='LOW', issue='Không tốn tiền nhưng tốn công, và khách có thể tăng rất ít',
                                       mitigation=f"Ghi số khách mỗi ngày trong 2 tuần và so với {shop['customers']} khách hiện nay")]
    days = shop.get('days', 14)
    period = f'{days} ngày' if 'days' in shop else f'{days} ngày (giả định, bạn chưa nêu thời gian)'
    cups = math.ceil(total / profit)
    daily = math.ceil(cups / days)
    needed, growth = shop['customers'] + daily, round(daily * 100 / shop['customers']) if shop['customers'] else None
    half = daily // 2 * days * profit
    lines += [f'- Tổng chi: {money(total)}' + (f', bằng {round(total * 100 / cap)}% ngân sách {money(cap)}.' if cap else '.'),
              f'- Hòa vốn: cần bán thêm {cups} ly trong {period}, tức khoảng {daily} ly mỗi ngày.',
              f"- So với hiện nay: cần khoảng {needed} khách mỗi ngày thay vì {shop['customers']}"
              + (f', tăng {growth}%.' if growth is not None else '.') + ' Tính theo mỗi khách mới mua một ly.',
              f'- Nếu chỉ đạt một nửa ({daily // 2} ly thêm mỗi ngày): lãi gộp thêm {money(half)}, còn thiếu {money(max(0, total - half))}.']
    risks = []
    capacity = shop.get('capacity')
    if capacity and needed > capacity:
        risks.append(Risk(level='HIGH', issue=f'Muốn hòa vốn cần {needed} khách mỗi ngày, vượt sức phục vụ {capacity}',
                          mitigation='Giảm tổng chi hoặc kéo dài thời gian trước khi chạy'))
    else:
        risks.append(Risk(level='HIGH' if growth is None or growth > 30 else 'MEDIUM',
                          issue=f'Không đủ {daily} ly bán thêm mỗi ngày thì kế hoạch lỗ',
                          mitigation=f'Sau {max(1, days // 2)} ngày, nếu trung bình dưới {needed} khách mỗi ngày thì dừng chi thêm và xem lại'))
    if profit * 100 < shop['price'] * 40:
        risks.append(Risk(level='MEDIUM', issue=f'Lãi gộp mỗi ly chỉ {money(profit)}, giảm giá 20% sẽ mất {money(shop["price"] // 5)} mỗi ly',
                          mitigation='Giới hạn số ly ưu đãi mỗi ngày, không giảm giá cho mọi khách'))
    return '\n'.join(lines), risks
