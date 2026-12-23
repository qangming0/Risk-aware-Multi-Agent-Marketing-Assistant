"""Recorded real (Live) turns shown again without any API call. Always labelled as recordings."""
from html import escape
from pathlib import Path

from marketing_team.models import State

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ('docs/final-integration/evidence-final/live-cafecrew-20261223', 'docs/final-integration/evidence-final/live-queries')


def list_recordings():
    """(button title, path) for every readable trace; a damaged file is left out."""
    rows = []
    for path in (p for folder in FOLDERS for p in sorted((ROOT / folder).glob('*trace*.json'))):
        state = load_recording(path)
        if state:
            words = ' '.join(state.query.split())
            rows.append((words[:70] + ('…' if len(words) > 70 else '') + ' · ' + recorded_model(state), path))
    return rows


def recorded_model(state):
    names = [r.get('model') for r in (state.telemetry or {}).get('provider_records', []) if r.get('model')]
    return names[0].split('/')[-1] if names else 'không rõ mô hình'


def load_recording(path):
    try:
        state = State.model_validate_json(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return state if state.mode == 'live' and state.results else None


def recording_banner(path):
    return ('<section class="product-conditions" role="note"><h4>Bản ghi một lượt chạy AI thật</h4><p>Đây là câu trả lời đã lưu của một lần chạy trước, '
            'không phải đang chạy trực tiếp và không gọi API lúc này. Nhãn chế độ ở đầu trang nói về lượt bạn sắp gửi, không phải bản ghi này. Tệp: ' + escape(Path(path).name) + '</p></section>')
