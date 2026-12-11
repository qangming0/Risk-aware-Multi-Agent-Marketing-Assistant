"""Small transparent fixtures. These do not infer intent or measure model intelligence."""
from .models import (ResearchPlan, ResearchInformationNeed, ResearchQuery, ResearchReport,
                     ResearchFinding, ResearchEvidenceAssessment)


def mock_research(payload, schema):
    if schema is ResearchPlan:
        return ResearchPlan(objective='DEMO: kiểm tra luồng nghiên cứu bằng fixture',
                            user_facts=[i['name'] + ': ' + i['value'] for i in payload.get('information', []) if i['origin'] == 'USER'],
                            relevant_context=['Mục tiêu đầu vào: ' + payload['tasks'][0]['objective']],
                            constraints=payload.get('constraints', []), deliverables=['Minh họa handoff có nguồn fixture'],
                            needs=[ResearchInformationNeed(id='N1', description='Ví dụ tổng hợp cho kiểm tra phần mềm',
                                                          priority='HIGH', external_required=False)],
                            search_needed=True, search_reason='Fixture yêu cầu kiểm tra adapter search, không phải quyết định LLM',
                            queries=[ResearchQuery(need_id='N1', query='coffee shop quiet hours public example',
                                                   reason='Truy vấn cố định chỉ để kiểm tra phần mềm')],
                            limitations=['MOCK fixture: không phải nghiên cứu thị trường thật hoặc bằng chứng trí tuệ LLM'])
    if schema is ResearchReport:
        evidence = payload.get('evidence', [])
        return ResearchReport(objective=payload['plan']['objective'],
                              findings=[ResearchFinding(claim='Có thể cân nhắc thử nghiệm nhỏ ở giờ vắng',
                                         kind='HYPOTHESIS', need_ids=['N1'], evidence_refs=[e['id'] for e in evidence],
                                         qualification='Giả thuyết minh họa, không phải kết luận về thị trường')],
                              evidence_assessments=[ResearchEvidenceAssessment(evidence_id=e['id'], relevance='WEAK',
                                  reason='Dữ liệu thử nghiệm không xác minh thị trường thực tế') for e in evidence],
                              completion='COMPLETE' if evidence else 'PARTIAL', confidence='LOW',
                              unknowns=[] if evidence else ['Không có dữ liệu fixture'],
                              constraints=payload.get('constraints', []),
                              limitations=['Chỉ hoàn thành kiểm tra fixture; chưa xác minh thị trường thực tế'],
                              additional_research_justified=False, downstream_may_proceed=bool(evidence),
                              handoff='Strategy/Risk/Creative chỉ dùng như giả thuyết; không tuyên bố dữ liệu thị trường đã được xác minh.')
    raise ValueError('MockProvider supports only research fixture schemas')
