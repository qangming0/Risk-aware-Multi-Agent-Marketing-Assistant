"""Image adapters for app Live turns, independent of the text provider.

Like TavilySearch: one request per call, no retry, no fallback and no Mock substitute.
Keys travel only in an unredirected header, never in a URL, log, error or trace.
"""
import base64
import json
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from .policy import redact
from .providers import ProviderError, _NoSearchRedirect, retry_after_seconds

GEMINI_IMAGE_URL = 'https://generativelanguage.googleapis.com/v1beta/interactions'
GEMINI_API_REVISION = '2026-05-20'
DEFAULT_GEMINI_IMAGE_MODEL = 'gemini-3.1-flash-lite-image'
OPENAI_IMAGE_URL = 'https://api.openai.com/v1/images/generations'
# gpt-image-1 was shut down on 2026-10-23 (OpenAI deprecations page, checked 2026-12-23).
DEFAULT_OPENAI_IMAGE_MODEL = 'gpt-image-2.6-flare'
NO_IMAGE_KEY_MESSAGE = 'Chưa tạo được poster vì chưa có key tạo ảnh'


class ImageUnavailable(ProviderError):
    """No image provider or key is configured; no request was made."""
    def __init__(self):
        super().__init__(NO_IMAGE_KEY_MESSAGE, category='unsupported_capability')


def post_json(url, secret_headers, payload, *, opener=None, timeout=60):
    """POST JSON once. Credentials go in unredirected headers; redirects are refused."""
    if not all(str(v).strip() for v in secret_headers.values()):
        raise ProviderError('Missing API key', category='authentication')
    request = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode(),
                                     headers={'Content-Type': 'application/json', 'Accept': 'application/json',
                                              'User-Agent': 'CS311-Marketing-Assistant/0.4.1'}, method='POST')
    for name, value in secret_headers.items():
        request.add_unredirected_header(name, value)
    open_request = opener or urllib.request.build_opener(_NoSearchRedirect()).open
    try:
        with open_request(request, timeout=timeout) as response:
            data = json.load(response)
        if not isinstance(data, dict):
            raise ValueError('Image response is not an object')
        return data
    except urllib.error.HTTPError as exc:
        status = exc.code
        category = ('authentication' if status in (401, 403) else 'quota' if status == 402 else
                    'rate_limit' if status == 429 else 'unsupported_model' if status == 404 else
                    'server' if status >= 500 else 'request')
        retry_after = retry_after_seconds(exc.headers.get('Retry-After')) if exc.headers else None
        # The body is never read into the error: it can echo the prompt.
        raise ProviderError('External API failed: ' + category, category=category, status=status,
                            retry_after=retry_after) from None
    except ProviderError:
        raise
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderError('External API failed: network', category='network') from None
    except Exception:
        raise ProviderError('External API failed: response', category='response') from None


def _save_png(data, folder):
    path = Path(folder) / (uuid.uuid4().hex + '.png')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(base64.b64decode(data, validate=True))
    return str(path)


class _ImageAdapter:
    provider = ''

    def __init__(self, key, model, *, opener=None):
        self.key = key or ''
        self.model = model
        self.opener = opener
        self.records = []

    @property
    def ready(self):
        return bool(self.key.strip())

    def image(self, prompt, folder):
        if not self.ready:
            raise ImageUnavailable()
        record = {'provider': self.provider, 'model': self.model, 'status': 'failed', 'may_be_billed': False}
        self.records.append(record)
        try:
            data = self._request(redact(prompt))
        except ProviderError as exc:
            record['category'] = exc.category
            # A timeout or broken response after sending may still be billed.
            record['may_be_billed'] = exc.category in ('network', 'response')
            raise
        try:
            path = _save_png(self._extract(data), folder)
        except Exception:
            record['category'] = 'response'
            record['may_be_billed'] = True
            raise ProviderError('External API failed: response', category='response') from None
        record['status'] = 'ok'
        return path


class GeminiImage(_ImageAdapter):
    """Native Gemini Interactions API, as documented on aistudio.google.com/docs/image-generation."""
    provider = 'gemini'

    def __init__(self, key, model=None, *, opener=None, aspect_ratio='3:4', image_size='1K'):
        super().__init__(key, model or DEFAULT_GEMINI_IMAGE_MODEL, opener=opener)
        self.aspect_ratio = aspect_ratio
        self.image_size = image_size

    def _request(self, prompt):
        payload = {'model': self.model, 'input': [{'type': 'text', 'text': prompt}],
                   'response_format': {'type': 'image', 'mime_type': 'image/png',
                                       'aspect_ratio': self.aspect_ratio, 'image_size': self.image_size}}
        return post_json(GEMINI_IMAGE_URL, {'x-goog-api-key': self.key, 'Api-Revision': GEMINI_API_REVISION},
                         payload, opener=self.opener)

    @staticmethod
    def _extract(data):
        output = data.get('output_image')
        if isinstance(output, dict) and output.get('data'):
            return output['data']
        for step in data.get('steps') or []:
            if isinstance(step, dict) and step.get('type') == 'model_output':
                for block in step.get('content') or []:
                    if isinstance(block, dict) and block.get('type') == 'image' and block.get('data'):
                        return block['data']
        raise ValueError('No image in Gemini response')


class OpenAIImage(_ImageAdapter):
    provider = 'openai'

    def __init__(self, key, model=None, *, opener=None, size='1024x1536', quality='medium'):
        super().__init__(key, model or DEFAULT_OPENAI_IMAGE_MODEL, opener=opener)
        self.size = size
        self.quality = quality

    def _request(self, prompt):
        payload = {'model': self.model, 'prompt': prompt, 'size': self.size, 'quality': self.quality, 'n': 1}
        return post_json(OPENAI_IMAGE_URL, {'Authorization': 'Bearer ' + self.key}, payload, opener=self.opener)

    @staticmethod
    def _extract(data):
        return data['data'][0]['b64_json']


def resolve_image_provider(text_provider, env=None):
    env = os.environ if env is None else env
    chosen = (env.get('IMAGE_PROVIDER') or '').strip().lower()
    if not chosen:
        return 'openai' if text_provider == 'openai' else 'none'
    if chosen not in ('none', 'gemini', 'openai'):
        raise ValueError('IMAGE_PROVIDER must be none, gemini or openai')
    return chosen


def create_image_adapter(name, env=None, *, opener=None):
    env = os.environ if env is None else env
    if name == 'gemini':
        return GeminiImage(env.get('GEMINI_API_KEY', ''), env.get('GEMINI_IMAGE_MODEL') or None, opener=opener)
    if name == 'openai':
        return OpenAIImage(env.get('OPENAI_API_KEY', ''), env.get('OPENAI_IMAGE_MODEL') or None, opener=opener)
    return None
