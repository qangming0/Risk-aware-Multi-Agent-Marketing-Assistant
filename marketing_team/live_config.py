"""Settings for app Live turns only. The CLI, evaluation and defaults outside the app stay unchanged."""
import json
import math
import os
import re
import time

from .providers import ProviderError, create_provider
from .images import create_image_adapter, resolve_image_provider

# Same schema modes as the "shared-best-effort" preset recorded in evaluation/live/models.py
# for supervisor-v2: Coordinator strict, specialists best-effort. Local validators and the
# single repair are unchanged. ResearchReport differs from that preset, for the app only. Defined here so the app never imports evaluation/.
GROQ_APP_SCHEMA_MODES = {
    'Analysis': 'strict',
    'CoordinatorDecisionV2': 'strict',
    'ResearchPlan': 'best-effort',
    'ResearchReport': 'best-effort',  # Strict mode failed with HTTP 400 in 2 of 4 real app requests.
    'AgentResult': 'best-effort',
    'StrategyDecisionV1': 'best-effort',
    'RiskDecisionV1': 'best-effort',
    'CreativeDecisionV1': 'best-effort',
}

GROQ_DEFAULT_TPM = 8000  # Used only until Groq reports the key's real limit in its response headers.
GROQ_LOW_TPM = 30000  # Below this limit, requests are trimmed to fit; at or above it, nothing is trimmed.
WAIT_MESSAGE = 'Đang chờ hạn mức Groq, còn khoảng {seconds} giây'

APP_LIVE_CONTROLS = {'max_provider_requests': 14, 'max_completion_tokens': 8000}
APP_LIVE_LIMITS = {'image': 1}
# Groq models that need other request settings than the default openai/gpt-oss-120b. Reasoning tokens count as
# output, so the completion cap is higher; with JSON output Groq accepts only a parsed or hidden reasoning format.
GROQ_MODEL_SETTINGS = {'qwen/qwen3.8-27b': {
    'request': {'reasoning_effort': 'medium', 'reasoning_format': 'hidden'}, 'max_completion_tokens': 12000}}
# Groq app turns only. Three sources for each of the three searches when the key's limit allows it; fewer and
# shorter excerpts on a low limit. The shared LIMITS used by the experiment stay unchanged.
GROQ_APP_RESEARCH_LIMITS = {'research_evidence': 9, 'research_evidence_chars': 9000, 'research_excerpt_chars': 1000}
GROQ_LOW_RESEARCH_LIMITS = {'research_evidence': 4, 'research_evidence_chars': 2000, 'research_excerpt_chars': 500}
GROQ_APP_WIRE_EVIDENCE_CHARS = 1600  # All excerpts together in one specialist request.
GROQ_APP_DEADLINE_SECONDS = 600
DEFAULT_SESSION_LIMIT_VND = 50000
# App searches only: prefer Vietnamese pages and leave out sites that mostly hold personal posts or
# re-uploaded student papers, which are weak support for a business plan.
APP_SEARCH_OPTIONS = {'country': 'vietnam', 'exclude_domains': [
    'linkedin.com', 'facebook.com', 'instagram.com', 'tiktok.com', 'threads.net', 'x.com', 'twitter.com',
    'youtube.com', 'pinterest.com', 'quora.com', 'reddit.com',
    'studocu.com', 'studocu.vn', 'scribd.com', 'slideshare.net', 'coursehero.com', 'tailieu.vn', '123docz.net',
    '123doc.net', '123doc.org', 'xemtailieu.net', 'luanvan.net.vn', 'doc.edu.vn', 'timtailieu.vn']}

STOP_MESSAGES = {
    'provider_request_budget': f'Đã dùng hết {APP_LIVE_CONTROLS["max_provider_requests"]} lượt gọi AI cho lượt này nên dừng lại; kết quả còn dang dở.',
    'deadline': 'Hết thời gian cho phép của lượt này nên dừng lại; kết quả còn dang dở.',
    'image_budget': 'Đã dùng hết số ảnh cho phép trong lượt này.',
    'search_budget': 'Đã dùng hết số lần tìm kiếm cho phép trong lượt này.',
    'pacing_limit': 'Một yêu cầu vượt hạn mức token mỗi phút của Groq nên không được gửi.',
    'rate_limit': 'Groq báo vượt hạn mức (429). Hệ thống không tự thử lại; hãy đợi khoảng một phút rồi gửi lại.',
    'quota': 'Đã hết hạn mức trong ngày của nhà cung cấp AI. Hãy thử lại sau.',
    'unsupported_model': 'Key này chưa được dùng mô hình đang chọn. Hãy bật mô hình đó trong Groq (Settings, Project, Limits, Allowed Models) hoặc chọn mô hình khác.',
    'authentication': 'Key không hợp lệ hoặc chưa được nhận. Hãy kiểm tra file .env.',
}


def _duration_seconds(value):
    """Parse Groq reset values such as '7.66s', '2m59.56s', '120ms' or '3'."""
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str):
        return None
    value = value.strip()
    if re.fullmatch(r'\d+(?:\.\d+)?', value):
        return float(value)
    total = 0.0
    parts = re.findall(r'(\d+(?:\.\d+)?)(ms|s|m|h|d)', value)
    if not parts or ''.join(a + b for a, b in parts) != value:
        return None
    for number, unit in parts:
        total += float(number) * {'ms': 0.001, 's': 1, 'm': 60, 'h': 3600, 'd': 86400}[unit]
    return total


_RECENT_REQUESTS = []  # (start time, tokens) of this process's app requests on the real clock.
_KNOWN_LIMIT = {}  # Last token limit Groq reported to this process, so the next turn starts with it.


class PacingStop(ProviderError):
    """A request was not sent because it cannot fit the token limit or the turn deadline."""


class GroqPacer:
    """Rolling 60-second token window for app Live turns on Groq.

    Groq's docs do not say whether max_completion_tokens is reserved against tokens per
    minute, so the next request counts its prompt estimate plus the full completion cap.
    Never retries; a 429 still stops the provider.
    """
    window = 60.0

    def __init__(self, tpm=GROQ_DEFAULT_TPM, *, clock=time.monotonic, sleep=time.sleep, on_wait=None):
        if isinstance(tpm, bool) or not isinstance(tpm, int) or tpm <= 0:
            raise ValueError('Tokens per minute must be a positive integer')
        self.tpm = tpm
        self.clock = clock
        self.sleep = sleep
        self.on_wait = on_wait
        self.deadline = None
        self.history = []  # (monotonic start time, tokens counted)
        self.waits = []
        self.known = {}  # {'tokens': limit reported by Groq}
        self.assumed = False  # True when tpm is only this file's fallback, not a limit someone stated.

    @staticmethod
    def estimate(request, max_completion_tokens):
        body = {k: v for k, v in request.items() if k not in ('max_completion_tokens', 'max_tokens')}
        text = json.dumps(body, ensure_ascii=False, default=str)
        return math.ceil(len(text) / 3.5) + 100 + int(max_completion_tokens or 0)

    def limit(self, headers=None):
        """Tokens per minute: what Groq last reported for this key, else the configured fallback."""
        reported = (headers or {}).get('x-ratelimit-limit-tokens')
        if isinstance(reported, int) and not isinstance(reported, bool) and reported > 0:
            self.known['tokens'] = reported
        return self.known.get('tokens', self.tpm)

    def _unproven(self):
        """No limit was reported or configured, so the fallback may space requests but not refuse one."""
        return self.assumed and 'tokens' not in self.known

    def wait_needed(self, need, now, headers=None, received_at=None):
        headers = headers or {}
        limit = self.limit(headers)
        if need > limit and self._unproven():
            need = limit  # Waits for a clear window, then sends; a real 429 still stops the provider.
        if need > limit:
            raise PacingStop('Một yêu cầu ước tính ' + str(need) + ' token, vượt hạn mức ' + str(limit)
                             + ' token mỗi phút của Groq; không gửi.', category='pacing_limit')
        wait = 0.0
        recent = sorted((s, t) for s, t in self.history if s > now - self.window)
        used = sum(t for _, t in recent)
        while recent and used + need > limit:
            start, tokens = recent.pop(0)
            used -= tokens
            wait = max(wait, start + self.window - now)
        remaining = headers.get('x-ratelimit-remaining-tokens')
        reset = _duration_seconds(headers.get('x-ratelimit-reset-tokens'))
        if isinstance(remaining, int) and remaining < need and reset is not None and received_at is not None:
            wait = max(wait, received_at + reset - now)
        return max(0.0, wait)

    MIN_COMPLETION_TOKENS = 2000

    def fit_completion(self, request, cap, headers=None):
        """Largest completion cap (at most `cap`) that lets this one request fit the limit."""
        limit = self.limit(headers)
        body = request
        room = limit - self.estimate(body, 0)
        if cap is None or room >= cap:
            return cap
        if room >= self.MIN_COMPLETION_TOKENS:
            return room
        if self._unproven():
            return cap
        raise PacingStop('Một yêu cầu ước tính ' + str(self.estimate(body, 0)) + ' token đầu vào, không còn đủ chỗ cho câu trả lời '
                         'trong hạn mức ' + str(limit) + ' token mỗi phút của Groq; không gửi.', category='pacing_limit')

    def before(self, request, max_completion_tokens, headers=None, received_at=None):
        """Block until the next request fits; return (tokens counted, seconds waited)."""
        need = self.estimate(request, max_completion_tokens)
        start = self.clock()
        wait = self.wait_needed(need, start, headers, received_at)
        if wait > 0 and self.deadline is not None and start + wait >= self.deadline:
            raise PacingStop('Không đủ thời gian chờ hạn mức Groq trong giới hạn của lượt này.', category='deadline')
        while wait > 0:
            if self.on_wait:
                self.on_wait(math.ceil(wait))
            self.sleep(min(1.0, wait))
            now = self.clock()
            wait = self.wait_needed(need, now, headers, received_at)
        waited = self.clock() - start
        if waited:
            self.waits.append(round(waited, 3))
        self.history[:] = [row for row in self.history if row[0] > self.clock() - self.window]
        self.history.append((self.clock(), need))
        return need, waited

    def after(self, usage):
        """Replace the last reservation with the reported total when it is larger (conservative)."""
        if not self.history:
            return
        start, counted = self.history[-1]
        total = usage.get('total_tokens') if isinstance(usage, dict) else None
        if isinstance(total, int) and total > counted:
            self.history[-1] = (start, total)


def _without_empty(value):
    if isinstance(value, dict):
        cleaned = {k: _without_empty(v) for k, v in value.items()}
        return {k: v for k, v in cleaned.items() if v is not None and v != '' and v != [] and v != {}}
    if isinstance(value, list):
        return [_without_empty(v) for v in value]
    return value


def _compact_result(result):
    """One prior agent result without empty fields or text it already states elsewhere."""
    result = dict(result)
    if result.get('research'):
        # The prose repeats the findings and the handoff.
        result.pop('text', None)
        result['research'] = {k: v for k, v in result['research'].items()
                              if k not in ('evidence_assessments', 'objective', 'next_queries')}
    if result.get('strategy'):
        strategy = dict(result['strategy'])
        plan = dict(strategy.get('plan') or {})
        chosen = (strategy.get('decision') or {}).get('selected_option_id')
        plan['options'] = [{k: v for k, v in option.items() if k != 'costs' or v != result.get('costs')}
                           if chosen in (None, option.get('id')) else {k: option.get(k) for k in ('id', 'approach')}
                           for option in plan.get('options') or []]
        strategy['plan'] = plan
        result['strategy'] = strategy
    return _without_empty(result)


def _for_drafting(result):
    """What Creative needs from the plan and its review: decision, costs, risks, conditions and gaps."""
    result = dict(result)
    if result.get('strategy'):
        report = result['strategy']
        chosen = (report.get('decision') or {}).get('selected_option_id')
        result['strategy'] = {
            'chosen': [{k: o[k] for k in ('approach', 'limitations') if k in o}
                       for o in (report.get('plan') or {}).get('options', []) if o.get('id') == chosen],
            'unknowns': (report.get('plan') or {}).get('unknowns'), 'limitations': report.get('limitations')}
    if result.get('review'):
        report = result['review']
        result['review'] = {**{k: report.get(k) for k in ('verdict', 'missing_information', 'unsupported_claims')},
                            'issues': [{k: i[k] for k in ('severity', 'impact', 'correction') if k in i}
                                       for i in report.get('issues', [])]}
        # Same amounts as the plan's cost lines.
        result.pop('costs', None)
    return _without_empty(result)


def compact_specialist_payload(payload, evidence_chars=GROQ_APP_WIRE_EVIDENCE_CHARS):
    """Smaller wire copy of a Strategy, Risk & Cost or Creative payload for Groq app turns.

    Removes empty fields, repeated text and long excerpts. Findings, amounts, conditions, revision
    feedback and every evidence ID stay. The Engine state, the trace and all local validators keep
    using the full payload.
    """
    compact = dict(payload)
    prior = {box: _compact_result(result) for box, result in (payload.get('prior_results') or {}).items()}
    if 'risk' in prior and prior.get('cost') == prior['risk']:
        # One Risk & Cost call fills both boxes with the same review.
        prior['cost'] = 'Same review as risk'
    drafting = bool({task.get('box') for task in payload.get('tasks') or []} & {'content', 'image'})
    if drafting and 'strategy' in prior:
        # Creative writes from the reviewed plan, which already uses the findings; sources stay in evidence.
        prior.pop('research', None)
        prior = {box: _for_drafting(result) if isinstance(result, dict) else result for box, result in prior.items()}
        evidence_chars //= 2
    if 'prior_results' in payload:
        compact['prior_results'] = prior
    revisions = []
    for record in payload.get('revision_context') or []:
        record = dict(record)
        if payload.get('proposal_id'):
            # The reviewer judges the current proposal in prior_results, not the replaced one.
            record.pop('previous_result', None)
        elif record.get('previous_result'):
            record['previous_result'] = _compact_result(record['previous_result'])
        revisions.append(_without_empty(record))
    if 'revision_context' in payload:
        compact['revision_context'] = revisions
    if payload.get('previous_result'):
        compact['previous_result'] = _compact_result(payload['previous_result'])
    evidence = payload.get('evidence')
    if evidence:
        room = max(120, evidence_chars // len(evidence))
        compact['evidence'] = {ref: {**row, 'snippet': (row.get('snippet') or '')[:room]}
                               for ref, row in evidence.items()}
    return compact


def text_provider_name(env=None):
    env = os.environ if env is None else env
    return (env.get('LLM_PROVIDER') or 'openai').strip().lower()


def readiness(env=None):
    """Which Live parts have a key. Never returns key values."""
    env = os.environ if env is None else env
    name = text_provider_name(env)
    image = resolve_image_provider(name, env)
    def has(variable):
        return bool((env.get(variable) or '').strip())
    return {
        'text_provider': name,
        'text_ready': name in ('openai', 'groq', 'gemini') and has(name.upper() + '_API_KEY'),
        'search_ready': has('TAVILY_API_KEY'),
        'image_provider': image,
        'image_ready': image != 'none' and has({'gemini': 'GEMINI_API_KEY', 'openai': 'OPENAI_API_KEY'}[image]),
    }


def session_limit_vnd(env=None):
    env = os.environ if env is None else env
    raw = (env.get('CAFECREW_SESSION_LIMIT_VND') or '').strip()
    if not raw:
        return DEFAULT_SESSION_LIMIT_VND
    if not re.fullmatch(r'\d+', raw):
        raise ValueError('CAFECREW_SESSION_LIMIT_VND must be a whole number of VND')
    return int(raw)


def groq_tpm(env=None):
    env = os.environ if env is None else env
    raw = (env.get('GROQ_TPM') or '').strip()
    return int(raw) if re.fullmatch(r'[1-9]\d*', raw) else GROQ_DEFAULT_TPM


def app_live_controls(provider, model):
    """Per-turn caps for this model; also used for the maximum cost shown before a turn."""
    controls = dict(APP_LIVE_CONTROLS)
    if provider == 'groq' and model in GROQ_MODEL_SETTINGS:
        controls['max_completion_tokens'] = GROQ_MODEL_SETTINGS[model]['max_completion_tokens']
    return controls


def app_live_setup(env=None, *, on_wait=None, clock=time.monotonic, sleep=time.sleep):
    """Provider, image adapter and Engine kwargs for one app Live turn."""
    env = os.environ if env is None else env
    provider = create_provider()
    controls = app_live_controls(provider.name, provider.model)
    limits = dict(APP_LIVE_LIMITS)
    if provider.name == 'groq':
        provider.schema_modes = dict(GROQ_APP_SCHEMA_MODES)
        provider.request_options = dict(GROQ_MODEL_SETTINGS.get(provider.model, {}).get('request', {}))
        pacer = provider.pacer = GroqPacer(groq_tpm(env), clock=clock, sleep=sleep, on_wait=on_wait)
        pacer.assumed = not (env.get('GROQ_TPM') or '').strip()
        if clock is time.monotonic:
            # The limit belongs to the key, so a quick second turn must see the previous turn's tokens.
            pacer.history, pacer.known = _RECENT_REQUESTS, _KNOWN_LIMIT

        def low():
            return pacer.limit(provider.call_records[-1].get('rate_limit_headers') if provider.call_records else None) < GROQ_LOW_TPM
        provider.compact_payload = lambda payload: compact_specialist_payload(payload) if low() else payload
        # Read by the Engine when research starts, after the Coordinator's response has shown the real limit.
        provider.research_limits = lambda: dict(GROQ_LOW_RESEARCH_LIMITS if low() else GROQ_APP_RESEARCH_LIMITS)
        controls['deadline_seconds'] = GROQ_APP_DEADLINE_SECONDS
        limits.update(GROQ_APP_RESEARCH_LIMITS)
    provider.search_options = dict(APP_SEARCH_OPTIONS)
    image_name = resolve_image_provider(provider.name, env)
    image = create_image_adapter(image_name, env)
    return provider, image, {'controls': controls, 'limits': limits,
                             'product_rules': True, 'image_provider': image}


def stop_message(state):
    """Readable Vietnamese reason when a cap or provider failure stopped the turn."""
    reason = (state.termination_reason or '') if state else ''
    for key, text in STOP_MESSAGES.items():
        if key in reason:
            return text
    for record in (state.telemetry or {}).get('provider_records', []) if state else []:
        category = (record.get('diagnostic') or {}).get('category')
        if category in STOP_MESSAGES:
            return STOP_MESSAGES[category]
    for event in state.events if state else []:
        if event.detail.startswith('PacingStop'):
            # Raised before sending, so no provider record exists for it.
            return ('Dừng vì không đủ hạn mức token mỗi phút của Groq hoặc hết thời gian của lượt; '
                    'yêu cầu tiếp theo chưa được gửi. Hãy đợi khoảng một phút rồi gửi lại.')
    return ''
