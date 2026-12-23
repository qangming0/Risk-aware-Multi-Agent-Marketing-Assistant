"""Bounded public-search adapter. Retrieved text is untrusted data, never instructions."""
from datetime import datetime, timezone
import ipaddress
import os
import re
from urllib.parse import urlsplit

from .policy import redact
from .providers import ProviderError


def public_query(query):
    if not isinstance(query, str) or not query.strip() or len(query) > 1000:
        raise ValueError('Search requires a bounded nonempty public query')
    secrets = [os.getenv(k, '') for k in ('TAVILY_API_KEY', 'GROQ_API_KEY')]
    if (redact(query) != query or '[REDACTED]' in query or
            re.search(r'(?i)(?:api[_ -]?key|password|token)\s*[:=]', query) or
            any(len(value) >= 8 and value in query for value in secrets)):
        raise ProviderError('Sensitive search query rejected', category='privacy')
    return query.strip()


def public_locator(url, search_key=''):
    secrets = [search_key, os.getenv('TAVILY_API_KEY',''), os.getenv('GROQ_API_KEY','')]
    if isinstance(url, str) and any(len(key)>=8 and key in url for key in secrets):
        return False
    if not isinstance(url, str) or not url or len(url) > 4000 or redact(url) != url:
        return False
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        if parsed.scheme not in ('http', 'https') or not host or parsed.username or parsed.password:
            return False
        if host.casefold() == 'localhost' or host.casefold().endswith(('.localhost', '.local')):
            return False
        try:
            if not ipaddress.ip_address(host).is_global:
                return False
        except ValueError:
            pass  # No DNS lookup: a hostname is not proof of public resolution/truth.
        return not any(ord(c) < 33 for c in url)
    except ValueError:
        return False


def on_domain(url, domains):
    host = (urlsplit(url).hostname or '').casefold()
    return any(host == domain or host.endswith('.' + domain) for domain in domains)


def source_date(value):
    if not isinstance(value, str) or len(value) > 40:
        return None
    try:
        datetime.fromisoformat(value.replace('Z', '+00:00'))
        return value
    except ValueError:
        return None


class TavilySearch:
    """No LLM/image methods or retries. Caller owns authorization and reservation."""
    def __init__(self, key, options=None):
        self.key = key
        self.options = dict(options or {})  # App turns only: 'country' and 'exclude_domains'.
        self.last_response_received = False
        self.metadata = {}

    def search_limited(self, query, max_results=4):
        from .providers import post
        query = public_query(query)
        if type(max_results) is not int or not 1 <= max_results <= 4:
            raise ValueError('Search result limit must be an integer from one to four')
        self.last_response_received = False
        self.metadata = {}
        data = post('https://api.tavily.com/search', self.key,
                    {'query': query, 'max_results': max_results, 'search_depth': 'basic', **self.options})
        self.last_response_received = True
        retrieved = datetime.now(timezone.utc).isoformat()
        self.metadata = {'retrieved_at': retrieved, 'http_status': getattr(data, 'http_status', None)}
        if not isinstance(data, dict) or not isinstance(data.get('results'), list):
            raise ProviderError('Invalid search response envelope', category='response')
        rows = []
        # Inspect only the requested prefix; do not replace invalid ranked rows by
        # consuming arbitrarily many extra results returned by a faulty upstream.
        for item in data['results'][:max_results]:
            if not isinstance(item, dict) or not public_locator(item.get('url'), self.key):
                continue
            if on_domain(item['url'], self.options.get('exclude_domains', ())):
                continue
            if not all(isinstance(item.get(k), str) and item[k].strip() for k in ('title', 'content')):
                continue
            def source_text(value):
                value = redact(value)
                for key in (self.key, os.getenv('GROQ_API_KEY','')):
                    if len(key)>=8:value=value.replace(key, '[REDACTED]')
                return value
            rows.append({'title': source_text(item['title'])[:300], 'url': item['url'],
                         'snippet': source_text(item['content'])[:1800],
                         'published_at': source_date(item.get('published_date')),
                         'updated_at': source_date(item.get('updated_date')),
                         'retrieved_at': retrieved})
        self.metadata.update(received_results=len(data['results']), inspected_results=min(len(data['results']), max_results),
                             accepted_results=len(rows), rejected_results=min(len(data['results']), max_results)-len(rows),
                             extra_results_not_inspected=max(0, len(data['results'])-max_results))
        return rows
