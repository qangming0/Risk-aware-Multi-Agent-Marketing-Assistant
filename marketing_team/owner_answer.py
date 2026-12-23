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
                       r'|\b[A-Z]+(?:_[A-Z]+)+\b|\b(?:payload|schema|JSON|handoff|snippet|prompt|downstream)\b')


def _sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text or '') if s.strip()]


def owner_notes(items):
    """Short notes for the owner: translated or original Vietnamese sentences, without internal terms."""
    notes = []
    for item in items:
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
    for line in (text or '').splitlines():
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
        lines += ['', 'Lưu ý:', *('- ' + g for g in limits)]
    return '\n'.join(lines)


def owner_view(result):
    """Copy of one agent result whose texts are fit for the owner. Amounts, risks and verdict are untouched."""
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
    return result.model_copy(update={'text': text, 'assumptions': owner_notes(result.assumptions),
                                     'feedback': owner_prose(result.feedback)})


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
    lines += owner_notes(state.conditional_reasons)
    return '\n'.join(lines)


def _money(amount):
    return f'{amount:,}'.replace(',', '.') + ' đ'


def owner_answer(state, direct=''):
    from .product import conditions_text, measure_text, reserve_vnd
    parts = []
    status = owner_status(state)
    if state.outcome == 'PARTIAL':
        parts.append('Kết quả chưa hoàn tất. Không xem phương án này là đã được duyệt.' + ('\n' + status if status else ''))
    if direct:
        parts.append(direct)
    seen = []
    for box, result in state.results.items():
        if any(AGENTS[box] == agent and result == other for agent, other in seen):
            continue
        seen.append((AGENTS[box], result))
        view = owner_view(result)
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
        parts.append('\n'.join(lines))
    if conditions_text(state):
        parts.append(conditions_text(state))
    if measure_text(state):
        parts.append(measure_text(state))
    if state.product.get('unconfirmed'):
        parts.append('Đang dùng giả định; các điểm sau chưa được xác nhận: ' + '; '.join(state.product['unconfirmed']))
    if state.evidence and research_missing(state):
        parts.append(f'AI đã tìm được {len(state.evidence)} nguồn nhưng chưa tổng hợp được, nên kế hoạch không dựa vào các nguồn này.')
    sources = owner_sources(state)
    if sources:
        parts.append('Nguồn:\n' + '\n'.join(f'- [{ref}] {row["title"]}: {row["url"]}' for ref, row in sources.items()))
    return '\n\n'.join(p for p in parts if p) or 'Chưa có kết quả đáng tin cậy.'
