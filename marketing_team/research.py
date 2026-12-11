"""Bounded plan → public search → evidence synthesis. No network code here."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from .models import (AgentResult, Feedback, ResearchEvidence, ResearchPlan, ResearchReport)
from .policy import assess_request, clean, redact
from .providers import CallBudgetExceeded, ProviderError

PROMPTS = Path(__file__).with_name('prompts')


def prompt(name):
    return (PROMPTS / f'research_{name}_v1.txt').read_text(encoding='utf-8')


def publication_date(value):
    # Retain only valid ISO dates/timestamps from source metadata, never infer a date.
    if not isinstance(value, str) or len(value) > 40:
        return None
    try:
        datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    return value


def validate_references(report, plan, evidence):
    """Referential integrity, not a semantic entailment detector."""
    needs = {n.id for n in plan.needs}
    assessments = {a.evidence_id: a for a in report.evidence_assessments}
    if len(assessments) != len(report.evidence_assessments) or set(assessments) != set(evidence):
        raise ValueError('Assess each selected evidence ID exactly once')
    for finding in report.findings:
        if not set(finding.need_ids) <= needs or not set(finding.evidence_refs) <= set(evidence):
            raise ValueError('Research finding references unavailable need/evidence')
        if finding.kind == 'EXTERNAL' and any(assessments[r].relevance == 'IRRELEVANT' for r in finding.evidence_refs):
            raise ValueError('Irrelevant evidence cannot support external claims')
    if any(q.need_id not in needs for q in report.next_queries):
        raise ValueError('Refinement references unavailable information need')
    if report.completion == 'COMPLETE':
        covered = {n for f in report.findings for n in f.need_ids}
        if not needs <= covered:
            raise ValueError('Complete research must cover information needs')
        external = {n.id for n in plan.needs if n.external_required}
        grounded = {n for f in report.findings if f.kind == 'EXTERNAL' for n in f.need_ids}
        if not external <= grounded:
            raise ValueError('External information needs require cited external findings')


def run_research(engine, state, group, feedback):
    limits = {k.removeprefix('research_'): v for k, v in engine.limits.items() if k.startswith('research_')}
    used = {'llm_requests': 0, 'queries': 0, 'iterations': 0}
    if limits['llm_requests'] == 0 or limits['iterations'] == 0:
        report = ResearchReport(objective=state.analysis.goal, completion='PARTIAL', confidence='LOW',
                                limitations=['Research execution budget is zero'], additional_research_justified=False,
                                downstream_may_proceed=False, handoff='Cần nghiên cứu trước khi kết luận.')
        engine.event(state, 'RESEARCH_STOP', 'research', report.limitations[0])
        return AgentResult(status=Feedback.PARTIAL, text=report.handoff, research=report)
    seen_queries, seen_sources = set(), set()
    selected, limitations = {}, []
    by = {r.box: r for r in state.analysis.boxes}
    payload = clean({'goal': state.analysis.goal,
                     'tasks': [by[b].model_dump(mode='json') for b in group],
                     'information': [i.model_dump(mode='json') for i in state.analysis.information if i.importance != 'IRRELEVANT'],
                     'constraints': state.analysis.constraints, 'assumptions': state.analysis.assumptions,
                     'support_context': [c for b in group for c in state.support_context.get(b, [])],
                     'feedback': feedback})

    def event(kind, detail):
        engine.event(state, 'RESEARCH_' + kind, 'research', detail)

    def remaining():
        return {**limits, 'remaining_queries': max(0, limits['queries'] - used['queries']),
                'remaining_llm_requests': max(0, limits['llm_requests'] - used['llm_requests'])}

    def llm(stage, data, schema):
        if used['llm_requests'] >= limits['llm_requests']:
            raise CallBudgetExceeded('Research LLM budget exhausted')
        provider = engine.provider
        records = getattr(provider, 'call_records', None)
        start = len(records) if records is not None else None
        old_cap = getattr(provider, 'max_api_calls', None)
        # The live adapter counts actual HTTP attempts, including its sole repair.
        if start is not None:
            task_cap = start + limits['llm_requests'] - used['llm_requests']
            provider.max_api_calls = min(old_cap, task_cap) if old_cap is not None else task_cap
        try:
            return engine.structured(prompt(stage), {**data, 'research_limits': remaining()}, schema)
        finally:
            if start is not None:
                used['llm_requests'] += len(records) - start
                provider.max_api_calls = old_cap
            else:
                used['llm_requests'] += 1
            event('BUDGET', str(used))

    def add_evidence(record):
        # Enforce both record and total excerpt-character budgets before model exposure.
        room = limits['evidence_chars'] - sum(len(e.excerpt) for e in selected.values())
        source_key = record.url or record.excerpt.casefold()
        if source_key in seen_sources or len(selected) >= limits['evidence'] or room <= 0 or limits['excerpt_chars'] == 0:
            return
        record = record.model_copy(update={'excerpt': record.excerpt[:min(room, limits['excerpt_chars'])]})
        selected[record.id] = record
        seen_sources.add(source_key)

    for ref, row in state.evidence.items():
        try:
            record = state.research_evidence.get(ref) or ResearchEvidence(
                id=ref, title=row.get('title') or 'Untitled source', url=row.get('url') or None,
                excerpt=row.get('snippet') or 'No excerpt available',
                limitations=['Existing evidence; relevance and freshness require reassessment'])
            add_evidence(record)
        except ValueError:
            limitations.append('Existing evidence rejected: invalid metadata')

    plan = llm('plan', {**payload, 'existing_evidence': [e.model_dump() for e in selected.values()]}, ResearchPlan)
    state.research_plans.append(plan)
    event('PLAN', plan.model_dump_json())
    event('SEARCH_DECISION', plan.search_reason)
    queries = plan.queries
    report = None
    search_available = callable(getattr(engine.provider, 'search', None))
    if hasattr(engine.provider, 'search_key') and not engine.provider.search_key.strip():
        search_available = False
    if plan.search_needed and not search_available:
        limitations.append('Search tool unavailable; no provider fallback')

    while used['iterations'] < limits['iterations']:
        before_evidence = set(selected)
        if queries and search_available and limits['results'] > 0:
            for query in queries:
                normalized = ' '.join(redact(query.query).casefold().split())
                if normalized in seen_queries:
                    event('QUERY_SKIPPED', 'Duplicate query')
                    continue
                if used['queries'] >= limits['queries']:
                    limitations.append('Research search budget exhausted')
                    break
                # Redaction is defense in depth; full task context is never sent to search.
                if '[redacted]' in normalized or assess_request(query.query)[1]:
                    limitations.append('Unsafe or sensitive search query blocked')
                    event('QUERY_SKIPPED', 'Sensitive or out-of-scope query')
                    continue
                seen_queries.add(normalized)
                event('QUERY', query.model_dump_json())
                before = state.counters.get('search', 0)
                try:
                    rows = engine.call_tool(state, 'research', 'search', query.query,
                                            max_attempts=min(2, limits['queries'] - used['queries']),
                                            search_results=limits['results'])
                except Exception:
                    limitations.append('Search failed; no source facts inferred')
                    rows = []
                finally:
                    used['queries'] += state.counters.get('search', 0) - before
                event('RESULTS', f'Retrieved {len(rows)}; inspect at most {limits["results"]}')
                for row in rows[:limits['results']]:
                    try:
                        url = row.get('url') or None
                        if url:
                            sanitized_url = redact(url)
                            parsed = urlsplit(sanitized_url)
                            # Preserve genuine source locators, including meaningful query parameters.
                            if sanitized_url != url or parsed.username or parsed.password:
                                raise ValueError('Sensitive source URL')
                            url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, parsed.query, parsed.fragment))
                        record = ResearchEvidence(
                            id=f'E{max([int(r[1:]) for r in state.evidence if r.startswith("E") and r[1:].isdigit()] or [0]) + 1}',
                            title=redact(str(row.get('title') or 'Untitled source'))[:300], url=url,
                            excerpt=redact(str(row.get('snippet') or ''))[:limits['excerpt_chars']],
                            query=redact(query.query), published_at=publication_date(row.get('published_at')),
                            retrieved_at=datetime.now(timezone.utc).isoformat(),
                            limitations=[] if publication_date(row.get('published_at')) else ['Publication date unavailable; freshness unknown'])
                        prior_ids = set(selected)
                        add_evidence(record)
                        if record.id not in prior_ids and record.id in selected:
                            record = selected[record.id]
                            state.research_evidence[record.id] = record
                            state.evidence[record.id] = {'title': record.title, 'url': record.url or '', 'snippet': record.excerpt}
                    except (ValueError, TypeError, AttributeError):
                        limitations.append('Search result rejected: invalid or empty evidence')
        if used['iterations'] and set(selected) == before_evidence:
            limitations.append('Refinement added no new usable evidence; stopped without redundant synthesis')
            break
        used['iterations'] += 1
        event('EVIDENCE', ','.join(selected) or 'No usable evidence')
        try:
            report = llm('synthesis', {**payload, 'plan': plan.model_dump(mode='json'),
                         'evidence': [e.model_dump(mode='json') for e in selected.values()],
                         'execution_limitations': limitations, 'previous_report': report.model_dump() if report else None}, ResearchReport)
            validate_references(report, plan, selected)
        except ProviderError as exc:
            limitations.append('Research synthesis unavailable: ' + type(exc).__name__)
            break
        # Validation errors propagate: no filtering citations or presenting unvalidated claims.
        if report.completion == 'COMPLETE' or not report.next_queries or not report.additional_research_justified:
            break
        if not search_available or used['queries'] >= limits['queries']:
            break
        queries = report.next_queries
        if all(' '.join(redact(q.query).casefold().split()) in seen_queries for q in queries):
            limitations.append('Refinement repeats previous queries; stopped')
            break
        if used['iterations'] < limits['iterations']:
            event('REFINEMENT', 'Executing justified revised queries')

    if report is None:
        report = ResearchReport(objective=plan.objective, completion='PARTIAL', confidence='LOW',
                                unknowns=[n.description for n in plan.needs], limitations=limitations or ['Research iteration budget exhausted'],
                                additional_research_justified=False, downstream_may_proceed=False,
                                handoff='Chưa có tổng hợp hợp lệ; cần nghiên cứu bổ sung.')
    report.constraints = list(dict.fromkeys([*state.analysis.constraints, *plan.constraints, *report.constraints]))
    report.limitations = list(dict.fromkeys([*plan.limitations, *report.limitations, *limitations]))
    if report.next_queries:
        report.limitations.append('Suggested additional queries were not all executed within this task budget')
    report = engine.validated(ResearchReport, report)
    for assessment in report.evidence_assessments:
        record = selected[assessment.evidence_id].model_copy(update={
            'relevance': assessment.relevance,
            'limitations': list(dict.fromkeys([*selected[assessment.evidence_id].limitations, *assessment.limitations]))})
        state.research_evidence[record.id] = record
    event('STOP', f'{report.completion}; {used}')
    event('LIMITATIONS', '; '.join(report.limitations))
    event('HANDOFF', report.handoff)
    refs = list(dict.fromkeys(ref for f in report.findings for ref in f.evidence_refs))
    text = '\n'.join([report.objective, *(f'{f.claim} [{", ".join(f.evidence_refs) or f.kind}]. {f.qualification}' for f in report.findings),
                      report.handoff, *report.limitations, *report.unknowns])
    return AgentResult(status={'COMPLETE': Feedback.COMPLETED, 'PARTIAL': Feedback.PARTIAL, 'BLOCKED': Feedback.BLOCKED}[report.completion],
                       text=text, assumptions=report.assumptions, evidence_refs=refs, research=report)
