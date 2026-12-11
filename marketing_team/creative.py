"""Creative handoff checks and conservative screening of known business claims."""
import re
from .models import *
from .review import proposal_identity

_UNVERIFIED_BUSINESS_PATTERNS = (
    ('giờ hoạt động', re.compile(
        r'\b(?:giờ\s+mở\s+cửa|mở\s+cửa)\s*[:：]?\s*\d{1,2}(?::\d{2})?\s*(?:[-–]\s*|đến\s*)\d{1,2}(?::\d{2})?\b',
        re.IGNORECASE)),
    ('thực đơn', re.compile(r'\b(?:thực đơn|menu)\s+(?:đa dạng|phong phú|nhiều lựa chọn)\b', re.IGNORECASE)),
    ('dịch vụ', re.compile(r'\b(?:dịch vụ|phục vụ)\s+(?:nhanh(?: chóng)?|chuyên nghiệp|tận tâm)\b', re.IGNORECASE)),
    ('không gian', re.compile(
        r'\b(?:không gian|nội thất)\s+(?:(?:được\s+)?thiết kế\s+)?(?:mới|hiện đại|ấm cúng|rộng rãi|sang trọng)\b',
        re.IGNORECASE)),
    ('món ăn/đồ uống', re.compile(
        r'\b(?:món ăn|đồ uống|cà phê)\s+(?:ngon(?: miệng)?|hảo hạng|chất lượng cao)\b', re.IGNORECASE)),
    ('giá hoặc ưu đãi', re.compile(
        r'\b(?:giảm|ưu đãi|khuyến mãi|giá)\s*\d[\d.,]*\s*(?:%|đ|₫|vnđ|vnd|k|triệu)\b',
        re.IGNORECASE)),
)


def upstream_ids(state):
    strategy=state.results.get(Box.STRATEGY)
    review=state.results.get(Box.RISK) or state.results.get(Box.COST)
    return (proposal_identity(strategy) if strategy else None,
            proposal_identity(review) if review else None)


def _normalized_text(value):
    return ' '.join(value.casefold().split())


def _placeholder_claim(marker):
    return CreativeClaim(text=marker, kind='PLACEHOLDER',
                         qualification='Thông tin doanh nghiệp chưa được xác minh')


def _apply_unverified_findings(result, report, findings):
    if not findings:
        return
    labels = []
    markers = []
    for category, source_text in findings:
        marker = '[CẦN XÁC MINH: ' + category + ']'
        changed = False
        if source_text in result.text:
            result.text = result.text.replace(source_text, marker)
            changed = True
        if source_text in result.image_prompt:
            result.image_prompt = result.image_prompt.replace(source_text, marker)
            changed = True
        if changed:
            labels.append(category)
            markers.append(marker)
    if not markers:
        return
    report.draft.claims = [claim for claim in report.draft.claims
                           if claim.text in result.text or claim.text in result.image_prompt]
    for marker in dict.fromkeys(markers):
        report.draft.placeholders.append(marker)
        report.draft.claims.append(_placeholder_claim(marker))
    report.draft.placeholders = list(dict.fromkeys(report.draft.placeholders))
    report.draft.text = result.text
    report.draft.image_prompt = result.image_prompt
    report.assessment.unsupported_claims = list(dict.fromkeys(
        [*report.assessment.unsupported_claims,
         *['Thông tin ' + label + ' đã được thay bằng placeholder.' for label in labels]]))
    report.assessment.issues = list(dict.fromkeys(
        [*report.assessment.issues, 'Cần xác minh các thông tin doanh nghiệp được thay bằng placeholder.']))
    report.unknowns = list(dict.fromkeys([*report.unknowns, *labels]))
    report.limitations = list(dict.fromkeys(
        [*report.limitations, 'Bộ lọc chỉ nhận diện một số mẫu thông tin doanh nghiệp đã biết; cần review toàn bộ bản nháp.']))
    if result.status == Feedback.COMPLETED:
        result.status = Feedback.PARTIAL
    if result.assessment == 'ACCEPTABLE':
        result.assessment = 'ACCEPTABLE_WITH_CONDITIONS'
    warning = 'Thông tin doanh nghiệp chưa xác minh đã được thay bằng placeholder; cần bổ sung hoặc kiểm chứng trước khi dùng.'
    result.feedback = (result.feedback + '\n' + warning).strip()


def mock_creative(result,state,feedback):
    strategy_id,review_id=upstream_ids(state)
    result.creative=CreativeReport(plan=CreativePlan(objective=state.analysis.goal,audience='Chưa cung cấp đối tượng cụ thể',
         communication_objective='Tạo bản nháp theo yêu cầu',tone='Thân thiện, không cam kết hiệu quả',format='Caption hoặc concept theo task',
         constraints=state.analysis.constraints,strategy_id=strategy_id,review_id=review_id,
         prohibited_claims=['Không bịa giá, ưu đãi, địa chỉ, giờ mở cửa, đánh giá khách hàng hoặc tăng trưởng']),
         draft=CreativeDraft(text=result.text,image_prompt=result.image_prompt),
         assessment=CreativeAssessment(aligned=True,refinement_justified=False,termination_reason='Draft fixture returned'),
         unknowns=['Thông tin kinh doanh chưa cung cấp'],limitations=['MOCK: không đo chất lượng sáng tạo'],revision_reason=feedback)
    return result


def enforce_creative(result,state,group):
    report=result.creative
    if report is None:return result
    if (report.plan.strategy_id,report.plan.review_id)!=upstream_ids(state):
        raise ValueError('Creative uses stale/missing upstream decision')
    if report.draft.text!=result.text or report.draft.image_prompt!=result.image_prompt:
        raise ValueError('Creative draft and handoff disagree')
    if report.draft.image_prompt and Box.IMAGE not in group:
        raise ValueError('Creative image prompt without active image task')
    facts={i.name:i for i in state.analysis.information if i.origin=='USER' and i.verification=='USER_STATED'}
    unverified=[]
    for claim in report.draft.claims:
        if not set(claim.evidence_refs)<=set(state.evidence):raise ValueError('Creative reference unavailable')
        if claim.kind=='USER_FACT':
            fact=facts.get(claim.fact_name)
            if fact is None or not fact.value or fact.value not in claim.text:
                raise ValueError('Creative user fact lacks supplied provenance')
        if claim.kind=='EXTERNAL':
            evidence_text = [_normalized_text(str(state.evidence[ref].get('snippet', '')))
                             for ref in claim.evidence_refs]
            if not any(_normalized_text(claim.text) in snippet for snippet in evidence_text):
                unverified.append(('nguồn bên ngoài', claim.text))
        if claim.text not in result.text and claim.text not in result.image_prompt:
            raise ValueError('Declared creative claim not present in draft')
    declared={ref for c in report.draft.claims for ref in c.evidence_refs}
    if not declared<=set(result.evidence_refs):raise ValueError('Creative handoff drops claim references')
    for line in result.text.splitlines():
        for category, pattern in _UNVERIFIED_BUSINESS_PATTERNS:
            for match in pattern.finditer(line):
                covered = any(match.group(0).casefold() in claim.text.casefold() and
                              claim.kind in ('USER_FACT', 'EXTERNAL') and
                              (claim.kind != 'EXTERNAL' or any(
                                  _normalized_text(match.group(0)) in
                                  _normalized_text(str(state.evidence[ref].get('snippet', '')))
                                  for ref in claim.evidence_refs))
                              for claim in report.draft.claims)
                if not covered:
                    unverified.append((category, match.group(0)))
    _apply_unverified_findings(result, report, unverified)
    if not report.assessment.aligned or report.assessment.unsupported_claims or report.assessment.issues:
        if result.status==Feedback.COMPLETED:result.status=Feedback.PARTIAL
    report.plan.constraints=list(dict.fromkeys([*state.analysis.constraints,*report.plan.constraints]))
    result.assumptions=list(dict.fromkeys([*result.assumptions,*report.assumptions]))
    return result
