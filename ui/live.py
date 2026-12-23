"""Live readiness, per-turn cost plan and session spending limit for the app (no key values)."""
from html import escape

from marketing_team import pricing
from marketing_team.live_config import (APP_LIVE_LIMITS, WAIT_MESSAGE, app_live_controls, app_live_setup,
                                        readiness, session_limit_vnd)
from marketing_team.providers import LiveProvider, MockProvider, create_provider
from marketing_team.policy import LIMITS
from marketing_team.images import create_image_adapter

TEXT_LABELS = {'groq': 'Groq', 'gemini': 'Gemini', 'openai': 'OpenAI'}
IMAGE_LABELS = {'none': 'không dùng', 'gemini': 'Gemini', 'openai': 'OpenAI'}


def _model(name):
    try:
        return LiveProvider(provider=name).model
    except ValueError:
        return None


def live_estimate():
    ready = readiness()
    name = ready['text_provider']
    image = create_image_adapter(ready['image_provider']) if ready['image_ready'] else None
    model = _model(name)
    controls = app_live_controls(name, model)
    return ready, pricing.turn_estimate(
        name, model, max_requests=controls['max_provider_requests'],
        max_output_tokens=controls['max_completion_tokens'], max_searches=LIMITS['search'] if ready['search_ready'] else 0,
        max_images=APP_LIVE_LIMITS['image'] if image else 0,
        image_provider=image.provider if image else None, image_model=image.model if image else None)


def _yes(flag):
    return 'Có key' if flag else 'Chưa có key'


def live_settings_html(spent_vnd):
    try:
        ready, estimate = live_estimate()
        limit = session_limit_vnd()
    except ValueError as exc:
        return '<div class="live-settings"><p>' + escape(str(exc)) + '</p></div>'
    rows = [
        ('Chữ (' + TEXT_LABELS.get(ready['text_provider'], ready['text_provider']) + ')', _yes(ready['text_ready'])),
        ('Mô hình', (_model(ready['text_provider']) or 'chưa rõ').split('/')[-1]),
        ('Tìm kiếm (Tavily)', _yes(ready['search_ready'])),
        ('Ảnh (' + IMAGE_LABELS.get(ready['image_provider'], ready['image_provider']) + ')',
         'Không tạo ảnh' if ready['image_provider'] == 'none' else _yes(ready['image_ready'])),
    ]
    items = ''.join('<li><span>' + escape(a) + '</span><b>' + escape(b) + '</b></li>' for a, b in rows)
    return ('<div class="live-settings"><div class="sidebar-label">AI thật sẵn sàng chưa</div><ul class="live-ready">' + items + '</ul>'
            '<p>Mỗi lượt AI thật: dự kiến ' + escape(pricing.format_vnd(estimate['expected_vnd'])) + ', tối đa '
            + escape(pricing.format_vnd(estimate['maximum_vnd'])) + ' (' + escape(pricing.COST_LABEL) + ').</p>'
            '<p>Đã dùng trong phiên: ' + escape(pricing.format_vnd(spent_vnd)) + ' / giới hạn ' + escape(pricing.format_vnd(limit))
            + '. Chi phí API tách riêng khỏi ngân sách marketing.</p></div>')


def next_turn_html():
    """Expected and maximum API cost of the next Live turn, shown under the composer."""
    try:
        _, estimate = live_estimate()
    except ValueError:
        return ''
    return ('<p class="turn-cost">Lượt AI thật tiếp theo: dự kiến ' + escape(pricing.format_vnd(estimate['expected_vnd']))
            + ', tối đa ' + escape(pricing.format_vnd(estimate['maximum_vnd'])) + ' (' + escape(pricing.COST_LABEL)
            + '). Nếu key Groq có hạn mức thấp, một lượt có thể mất vài phút vì phải chờ.</p>')


def live_turn_plan(live, product_rules, spent_vnd):
    """How to build this turn's provider, or why it must not be sent."""
    if not live:
        return {'setup': lambda on_wait: (MockProvider(), {'product_rules': product_rules}), 'wait_message': WAIT_MESSAGE,
                'maximum_vnd': 0}
    if not product_rules:
        # Historical guided-v2 entry point keeps its original Live behaviour.
        return {'setup': lambda on_wait: (create_provider(), {}), 'wait_message': WAIT_MESSAGE, 'maximum_vnd': None}
    try:
        ready, estimate = live_estimate()
        limit = session_limit_vnd()
    except ValueError as exc:
        return {'blocked': 'Chưa gửi: cấu hình không hợp lệ (' + str(exc) + ').'}
    name = ready['text_provider']
    if not ready['text_ready']:
        return {'blocked': 'Chưa gửi: chưa có key cho ' + TEXT_LABELS.get(name, name) + ' (biến ' + name.upper()
                + '_API_KEY). Thêm vào file .env rồi mở lại bằng scripts/run_live.sh.'}
    maximum = estimate['maximum_vnd']
    if maximum is None:
        return {'blocked': 'Chưa gửi: chưa có bảng giá cho model đang chọn, nên không kiểm được giới hạn chi tiêu của phiên.'}
    if spent_vnd + maximum > limit:
        return {'blocked': 'Chưa gửi: lượt này có thể tốn tối đa ' + pricing.format_vnd(maximum) + '; phiên đã dùng '
                + pricing.format_vnd(spent_vnd) + ', giới hạn ' + pricing.format_vnd(limit)
                + ' (CAFECREW_SESSION_LIMIT_VND).'}

    def setup(on_wait):
        provider, _, kwargs = app_live_setup(on_wait=on_wait)
        return provider, kwargs
    return {'setup': setup, 'wait_message': WAIT_MESSAGE, 'maximum_vnd': maximum,
            'expected_vnd': estimate['expected_vnd']}


def finish_live_turn(state, image_adapter, spent_vnd, plan):
    """Cost of the finished turn and the new session total (undetermined counts as the maximum)."""
    if state.mode == 'mock':
        return {'mock': True}, spent_vnd
    cost = pricing.turn_cost(state.telemetry,
                             image_provider=getattr(image_adapter, 'provider', None),
                             image_model=getattr(image_adapter, 'model', None),
                             image_records=getattr(image_adapter, 'records', []))
    charge = cost['total_vnd'] if cost['total_vnd'] is not None else (plan.get('maximum_vnd') or 0)
    return cost, spent_vnd + charge
