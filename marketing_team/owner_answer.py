"""Plain Vietnamese answer for the shop owner (product rules only).

It selects and rewords nothing that matters: findings, amounts, risks, conditions and gaps come from
the validated results. Notes meant for the team or for developers (English runtime notes, field names,
error types) are translated when they have a meaning for the owner and left out otherwise. The full
technical text stays in state.product['technical_response'] and in the trace.
"""
import re

from .models import AGENTS, Box, Need, Status

BOX_NAMES = {Box.RESEARCH: 'nghiên cứu thị trường', Box.STRATEGY: 'kế hoạch', Box.RISK: 'đánh giá rủi ro và chi phí',
             Box.COST: 'đánh giá rủi ro và chi phí', Box.CONTENT: 'bài viết', Box.IMAGE: 'poster'}
REVIEW_TARGETS = {'strategy_proposal': 'kế hoạch', 'creative_draft': 'bài viết', 'user_proposal': 'phương án của bạn'}
RISK_LEVELS = {'LOW': 'thấp', 'MEDIUM': 'trung bình', 'HIGH': 'cao', 'UNKNOWN': 'chưa xác định'}
VERDICTS = {'ACCEPTABLE': 'chấp nhận được', 'ACCEPTABLE_WITH_CONDITIONS': 'chấp nhận được nếu giữ đúng các điều kiện',
            'REVISION_REQUIRED': 'cần điều chỉnh', 'INSUFFICIENT_INFORMATION': 'chưa đủ thông tin để kết luận',
            'NOT_RECOMMENDED': 'không nên làm'}
BASIS = {'ESTIMATE': 'ước tính', 'USER_STATED': 'bạn cung cấp', 'UNKNOWN': 'chưa rõ căn cứ'}
NO_RESEARCH = 'kế hoạch chưa dựa trên kết quả nghiên cứu thị trường'

# Runtime notes that matter to the owner, in the owner's words.
TRANSLATED = (
    ('Search failed', 'Có lần tìm kiếm trên mạng không thành công.'),
    ('Search tool unavailable', 'Lượt này không tìm kiếm được trên mạng.'),
    ('Research synthesis unavailable', 'AI đã tìm nguồn nhưng chưa tổng hợp được kết quả.'),
    ('Publication date unavailable', 'Một số nguồn không ghi ngày đăng nên có thể đã cũ.'),
)
_VIETNAMESE = re.compile(r'[À-ỹđĐ]')
_INTERNAL = re.compile(r'\b[a-z]+(?:_[a-z0-9]+)+\b|\b(?:[A-Z][a-z]+)+(?:Error|Exceeded|Stopped|Stop)\b'
                       r'|\b[A-Z]+(?:_[A-Z]+)+\b|\b(?:payload|schema|JSON|handoff|snippet|prompt|downstream)\b|\b[Tt]ruy vấn\b')


_REFERENCE = re.compile(r'\s*[(\[](?:(?:nhu cầu|need|mã)\s+)?N\d+(?:\s*[,;]\s*N\d+)*[)\]]|\s+N\d{1,2}\b', re.IGNORECASE)
_DONE = re.compile(r'\b(?:hoàn thành|hoàn thiện|hoàn tất|đã xong|đã viết xong|sẵn sàng)\b', re.IGNORECASE)
_BLANK = re.compile(r'\[[^\]\n]{2,80}\]')
FILL_BLANKS = 'Đây là bản nháp: quán điền các chỗ trong ngoặc vuông trước khi đăng.'


def plain_words(text):
    """Internal names replaced or removed: 'placeholder' and references to research needs such as (N4)."""
    return re.sub(r'\bplaceholders?\b', 'chỗ trống', _REFERENCE.sub('', text or ''), flags=re.IGNORECASE)


def _sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text or '') if s.strip()]


def owner_notes(items):
    """Short notes for the owner: translated or original Vietnamese sentences, without internal terms."""
    notes = []
    for item in items:
        item = plain_words(item)
        translated = next((words for start, words in TRANSLATED if (item or '').startswith(start)), None)
        if translated:
            notes.append(translated)
            continue
        kept = [s for s in _sentences(item) if not _INTERNAL.search(s)
                and (_VIETNAMESE.search(s) or len(re.findall(r'[A-Za-z]+', s)) < 4)]
        if kept:
            notes.append(' '.join(kept))
    return list(dict.fromkeys(notes))


def owner_prose(text):
    """Agent prose without the sentences that name internal fields or errors; line breaks are kept."""
    lines = []
    for line in plain_words(text).splitlines():
        if _INTERNAL.search(line):
            line = ' '.join(s for s in _sentences(line) if not _INTERNAL.search(s))
            if not line:
                continue
        lines.append(line)
    return '\n'.join(lines).strip()


def _research_text(report):
    lines = []
    for finding in report.findings:
        claim = owner_prose(finding.claim)
        if not claim:
            continue
        source = ' [' + ', '.join(finding.evidence_refs) + ']' if finding.evidence_refs else ''
        note = ' '.join(owner_notes([finding.qualification]))
        kind = 'Gợi ý: ' if finding.kind == 'RECOMMENDATION' else 'Giả thuyết: ' if finding.kind == 'HYPOTHESIS' else ''
        lines.append('- ' + kind + claim.rstrip('.') + source + '.' + (' ' + note if note else ''))
    if not lines:
        lines.append('Lượt này chưa có kết quả nghiên cứu dùng được.')
    gaps = owner_notes(report.unknowns)
    if gaps:
        lines += ['', 'Chưa tìm thấy:', *('- ' + g for g in gaps)]
    limits = owner_notes(report.limitations)
    if limits:
        lines += ['', 'Lưu ý:', *('- ' + g for g in limits[:3])]  # The full list stays in the technical panel.
    return '\n'.join(lines)


# The owner reads the plan first; the research behind it comes last, next to its sources.
_ORDER = ('coordinator', 'strategy', 'risk_cost', 'creative', 'research')


def owner_order(groups):
    """(boxes, result) groups in reading order."""
    rank = lambda group: _ORDER.index(AGENTS[group[0][0]]) if AGENTS[group[0][0]] in _ORDER else 0
    return sorted(groups, key=rank)


def _review(state):
    return state.results.get(Box.RISK) or state.results.get(Box.COST)


def owner_headline(state):
    """(title, sentence) for an unfinished answer that has an independent verdict; None when it has none."""
    review, financial = _review(state), state.financial
    if state.outcome != 'PARTIAL' or not review or not review.review or Box.STRATEGY not in state.results or state.unreviewed_targets:
        return None
    if financial and (financial.feasibility == 'OVER_CAP' or financial.unknown_items):
        return None
    if review.assessment in ('ACCEPTABLE', 'ACCEPTABLE_WITH_CONDITIONS'):
        conditions = ' nếu giữ đúng các điều kiện' if review.assessment == 'ACCEPTABLE_WITH_CONDITIONS' else ''
        return ('Kế hoạch chấp nhận được' + conditions,
                'Đây là phương án tư vấn, chủ quán quyết định cuối cùng. Kết quả vẫn ghi là hoàn thành một phần, xem lý do bên dưới.')
    if review.assessment == 'INSUFFICIENT_INFORMATION':
        return ('Bản sơ bộ, chưa đủ thông tin để duyệt kế hoạch', 'Không xem phương án này là đã được duyệt.')
    return None


def owner_view(result, state=None):
    """Copy of one agent result whose texts are fit for the owner. Amounts and verdict are untouched.

    With `state`, what another section already says is not repeated: the plan's own risks when an independent
    review lists risks, and the plan's assumptions under the caption.
    """
    if result.research:
        text = _research_text(result.research)
    elif result.creative:
        text = result.text  # A caption is the deliverable itself; never edited here.
    else:
        text = owner_prose(result.text)
        option = next((o for o in result.strategy.plan.options if o.id == result.strategy.decision.selected_option_id),
                      None) if result.strategy else None
        approach = owner_prose(option.approach) if option else ''
        if approach and approach not in text:
            text = approach + ('\n\n' + text if text else '')
    feedback = owner_prose(result.feedback)
    if result.creative and result.text and (result.creative.draft.placeholders or _BLANK.search(result.text)):
        # "Caption hoàn thành" beside blanks the shop must still fill would mislead the owner.
        feedback = '\n'.join([FILL_BLANKS, *(s for s in _sentences(feedback) if not _DONE.search(s))])
    risks = [r.model_copy(update={'issue': plain_words(r.issue), 'mitigation': plain_words(r.mitigation)}) for r in result.risks]
    if result.review and result.assessment == 'ACCEPTABLE_WITH_CONDITIONS':
        # Advice that is printed as a condition is not printed a second time under the risk.
        from .product import _same_advice, shown_conditions
        conditions = shown_conditions(None, result)
        risks = [r.model_copy(update={'mitigation': ''}) if any(_same_advice(r.mitigation, c, part=True) for c in conditions) else r for r in risks]
    assumptions = owner_notes(result.assumptions)
    if state is not None:
        review, strategy = _review(state), state.results.get(Box.STRATEGY)
        if result.strategy and review and review.risks:
            risks = []
        if result.creative and strategy:
            assumptions = [a for a in assumptions if a not in owner_notes(strategy.assumptions)]
    return result.model_copy(update={'text': text, 'assumptions': assumptions, 'feedback': feedback, 'risks': risks,
                                     'costs': [c.model_copy(update={'item': plain_words(c.item)}) for c in result.costs]})


def research_missing(state):
    """Research was requested but gave no finding the plan can use."""
    if not state.analysis or not any(r.box == Box.RESEARCH and r.necessity == Need.REQUIRED for r in state.analysis.boxes):
        return False
    result = state.results.get(Box.RESEARCH)
    return not (result and result.research and result.research.findings and result.research.completion != 'BLOCKED')


def owner_sources(state):
    """Only the sources that a finding, plan, review or draft actually cites."""
    if research_missing(state):
        return {}  # Raw search results that nobody assessed do not support the plan.
    used = {ref for result in state.results.values() for ref in result.evidence_refs}
    return {ref: row for ref, row in state.evidence.items() if ref in used}


def owner_status(state):
    """What is missing in an unfinished answer, and what the owner can do."""
    if state.outcome != 'PARTIAL' or not state.analysis:
        return ''
    required = [r.box for r in state.analysis.boxes if r.necessity == Need.REQUIRED and r.box in BOX_NAMES]
    failed = [b for b in required if state.statuses.get(b) in (Status.FAILED, Status.BLOCKED)
              or b == Box.RESEARCH and research_missing(state)]
    partial = [b for b in required if b not in failed and state.statuses.get(b) != Status.COMPLETED]
    names = lambda boxes: ', '.join(dict.fromkeys(BOX_NAMES[b] for b in boxes))
    lines = []
    if failed:
        lines.append('Chưa làm được: ' + names(failed) + '. Bạn có thể gửi lại yêu cầu để đội ngũ thử lại.')
    if partial:
        lines.append('Mới xong một phần: ' + names(partial) + '.')
    if state.unreviewed_targets:
        lines.append('Chưa được đánh giá độc lập: '
                     + ', '.join(dict.fromkeys(REVIEW_TARGETS.get(t, 'bản nháp') for t in state.unreviewed_targets)) + '.')
    if state.financial and state.financial.feasibility == 'OVER_CAP':
        lines.append('Tổng chi đang vượt ngân sách.')
    if state.financial and state.financial.unknown_items:
        lines.append('Còn khoản chi chưa rõ số tiền: ' + '; '.join(state.financial.unknown_items) + '.')
    from .product import measure_items
    listed = {*measure_items(state), *(plain_words(u) for u in state.product.get('unconfirmed') or [])}
    lines += [n for n in owner_notes(state.conditional_reasons) if n.removeprefix('Chưa xác minh ') not in listed and n not in listed]
    return '\n'.join(lines)


def _money(amount):
    return f'{amount:,}'.replace(',', '.') + ' đ'


def owner_answer(state, direct=''):
    from .product import conditions_text, measure_text, reserve_vnd
    parts = []
    status = owner_status(state)
    if state.outcome == 'PARTIAL':
        headline = owner_headline(state)
        parts.append(('. '.join(headline) if headline else 'Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.')
                     + ('\n' + status if status else ''))
    if direct:
        parts.append(direct)
    seen = []
    for box, result in state.results.items():
        if not any(AGENTS[box] == AGENTS[boxes[0]] and result == other for boxes, other in seen):
            seen.append(([box], result))
    research = []
    for (box, *_), result in owner_order(seen):
        view = owner_view(result, state)
        title = {'research': 'Nghiên cứu thị trường', 'strategy': 'Kế hoạch đề xuất', 'risk_cost': 'Đánh giá rủi ro và chi phí',
                 'creative': 'Bài viết đề xuất'}.get(AGENTS[box], 'Trả lời')
        lines = [title + ':', view.text] if view.text else [title + ':']
        if view.costs:
            lines.append('Các khoản chi:')
            lines += ['- ' + c.item + ': ' + (_money(c.amount_vnd) if c.amount_vnd is not None else 'chưa rõ')
                      + ' (' + BASIS[c.basis] + ')' for c in view.costs]
            if box == Box.STRATEGY and all(c.amount_vnd is not None for c in view.costs):
                lines.append('Tổng: ' + _money(sum(c.amount_vnd for c in view.costs)))
        if box == Box.STRATEGY and reserve_vnd(state):
            lines.append('Dự phòng chưa phân bổ: ' + _money(reserve_vnd(state)))
        if view.risks:
            lines.append('Rủi ro:')
            lines += ['- Mức ' + RISK_LEVELS.get(r.level, r.level) + ': ' + r.issue.rstrip('. ') + '.'
                      + (' Cách giảm: ' + r.mitigation if r.mitigation else '') for r in view.risks]
        if view.assessment:
            lines.append('Kết luận: ' + VERDICTS.get(view.assessment, 'chưa có kết luận') + '.')
        if view.creative and owner_notes(view.creative.unknowns):
            lines.append('Cần bổ sung trước khi đăng: ' + '; '.join(owner_notes(view.creative.unknowns)))
        if view.assumptions:
            lines.append('Giả định: ' + '; '.join(view.assumptions))
        if view.feedback and view.feedback not in view.text:
            lines.append(view.feedback)
        (research if AGENTS[box] == 'research' else parts).append('\n'.join(lines))
        if AGENTS[box] == 'risk_cost' and conditions_text(state):
            parts.append(conditions_text(state))
    if measure_text(state):
        parts.append(measure_text(state))
    if state.product.get('unconfirmed'):
        parts.append('Đang dùng giả định; các điểm sau chưa được xác nhận: ' + '; '.join(state.product['unconfirmed']))
    parts += research
    if state.evidence and research_missing(state):
        parts.append(f'AI đã tìm được {len(state.evidence)} nguồn nhưng chưa tổng hợp được, nên kế hoạch không dựa vào các nguồn này.')
    sources = owner_sources(state)
    if sources:
        parts.append('Nguồn:\n' + '\n'.join(f'- [{ref}] {row["title"]}: {row["url"]}' for ref, row in sources.items()))
    return '\n\n'.join(p for p in parts if p) or 'Chưa có kết quả đáng tin cậy.'
