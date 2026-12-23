"""Listed API prices and per-turn cost estimates for app Live turns.

Estimates use list prices only. Text requests are charged at these prices on a paid key;
only Tavily searches can be free, within its monthly credits. An
unknown model or missing usage is reported as undetermined, never as zero.
API cost is separate from the user's marketing budget.
"""
from decimal import Decimal, ROUND_HALF_UP

CHECKED = '2026-12-23'
VND_PER_USD = 26000  # Approximate exchange rate for display only.
COST_LABEL = 'ước tính theo giá niêm yết; tìm kiếm Tavily miễn phí trong hạn mức tháng'
UNKNOWN = 'chưa xác định'

# USD per 1M tokens.
TEXT_PRICES = {
    ('groq', 'openai/gpt-oss-120b'): {
        'input': Decimal('0.33'), 'output': Decimal('0.71'),
        'source': 'https://console.groq.com/docs/model/openai/gpt-oss-120b', 'checked': CHECKED},
    # Preview model on Groq; reasoning tokens are part of the output.
    ('groq', 'qwen/qwen3.8-27b'): {
        'input': Decimal('0.80'), 'output': Decimal('4.00'), 'typical_output_tokens': 4000,
        'source': 'https://console.groq.com/docs/model/qwen/qwen3.8-27b', 'checked': CHECKED},
    ('gemini', 'gemini-3.1-flash-lite'): {
        'input': Decimal('0.25'), 'output': Decimal('1.50'),
        'source': 'https://aistudio.google.com/docs/pricing', 'checked': CHECKED},
}

# USD per generated image at the size the adapter requests.
IMAGE_PRICES = {
    ('gemini', 'gemini-3.1-flash-lite-image'): {
        'image': Decimal('0.0336'), 'note': '1K image',
        'source': 'https://aistudio.google.com/docs/pricing', 'checked': CHECKED},
    ('openai', 'gpt-image-2.6-flare'): {
        'image': Decimal('0.034'), 'note': '1024x1536, medium quality (about 1,132 output tokens at 30 USD/1M)',
        'source': 'https://developers.openai.com/api/docs/guides/image-generation', 'checked': CHECKED},
}

SEARCH_PRICES = {
    'tavily': {'credits_per_basic_search': 1, 'free_credits_per_month': 1000, 'usd_per_credit': Decimal('0.008'),
               'source': 'https://docs.tavily.com/documentation/api-credits', 'checked': CHECKED},
}

# Rough planning figures for one five-agent Live turn with untrimmed requests: six agent requests plus one
# repair. Not yet measured on a complete Live turn.
TYPICAL_REQUESTS = 7
TYPICAL_INPUT_TOKENS = 5500
TYPICAL_OUTPUT_TOKENS = 2300
TYPICAL_SEARCHES = 3
# Upper bound of input tokens one request may carry: max_context_chars / 3 plus prompts.
MAX_INPUT_TOKENS_PER_REQUEST = 18000


def usd_to_vnd(usd):
    return int((Decimal(usd) * VND_PER_USD).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def text_cost_usd(provider, model, input_tokens, output_tokens):
    price = TEXT_PRICES.get((provider, model))
    if price is None or input_tokens is None or output_tokens is None:
        return None
    return (Decimal(input_tokens) * price['input'] + Decimal(output_tokens) * price['output']) / Decimal(1000000)


def image_cost_usd(provider, model, count):
    if not count:
        return Decimal(0)
    price = IMAGE_PRICES.get((provider, model))
    return None if price is None else price['image'] * count


def search_cost_usd(searches, provider='tavily'):
    price = SEARCH_PRICES[provider]
    return Decimal(searches * price['credits_per_basic_search']) * price['usd_per_credit']


def turn_cost(telemetry, *, image_provider=None, image_model=None, image_records=(), search_provider='tavily'):
    """Cost of one finished turn from recorded telemetry.

    Returns a dict with integers in VND or None for parts that are undetermined.
    Mock turns record no provider usage and are reported by the caller as 0 đ.
    """
    records = list((telemetry or {}).get('provider_records') or [])
    # HTTP errors (429, 400, 401) return no completion; only answered requests are charged.
    sent = [r for r in records if r.get('response_received')]
    input_tokens = output_tokens = 0
    text_usd = Decimal(0)
    text_known = True
    for record in sent:
        usage = record.get('usage')
        if not usage:
            # A request that reached the provider without reported usage may still be billed.
            text_known = False
            continue
        input_tokens += usage['prompt_tokens']
        output_tokens += usage['completion_tokens']
        part = text_cost_usd(record.get('provider'), record.get('model'), usage['prompt_tokens'], usage['completion_tokens'])
        if part is None:
            text_known = False
        else:
            text_usd += part
    searches = int((telemetry or {}).get('search_attempts') or 0)
    search_usd = search_cost_usd(searches, search_provider)
    images_ok = sum(1 for r in image_records if r.get('status') == 'ok')
    images_billable_failed = sum(1 for r in image_records if r.get('status') != 'ok' and r.get('may_be_billed'))
    image_usd = image_cost_usd(image_provider, image_model, images_ok + images_billable_failed)
    parts = {
        'requests': len(records),
        'input_tokens': input_tokens,
        'output_tokens': output_tokens,
        'searches': searches,
        'images': images_ok,
        'images_failed_may_be_billed': images_billable_failed,
        'text_vnd': usd_to_vnd(text_usd) if text_known else None,
        'search_vnd': usd_to_vnd(search_usd),
        'image_vnd': usd_to_vnd(image_usd) if image_usd is not None else None,
    }
    known = [parts['text_vnd'], parts['search_vnd'], parts['image_vnd']]
    parts['total_vnd'] = sum(known) if all(v is not None for v in known) else None
    parts['label'] = COST_LABEL
    return parts


def turn_estimate(provider, model, *, max_requests, max_output_tokens, max_searches, max_images,
                  image_provider=None, image_model=None):
    """Expected and maximum cost of one Live turn under the configured caps (VND or None)."""
    typical = text_cost_usd(provider, model, TYPICAL_REQUESTS * TYPICAL_INPUT_TOKENS,
                            TYPICAL_REQUESTS * TEXT_PRICES.get((provider, model), {}).get('typical_output_tokens', TYPICAL_OUTPUT_TOKENS))
    worst = text_cost_usd(provider, model, max_requests * MAX_INPUT_TOKENS_PER_REQUEST,
                          max_requests * max_output_tokens)
    image_unit = image_cost_usd(image_provider, image_model, 1) if image_provider and max_images else Decimal(0)
    expected_search = search_cost_usd(min(TYPICAL_SEARCHES, max_searches))
    worst_search = search_cost_usd(max_searches)
    expected = None if typical is None else usd_to_vnd(typical + expected_search)
    maximum = (None if worst is None or image_unit is None else
               usd_to_vnd(worst + worst_search + image_unit * max_images))
    return {'expected_vnd': expected, 'maximum_vnd': maximum, 'label': COST_LABEL}


def format_vnd(amount):
    if amount is None:
        return UNKNOWN
    return f'{amount:,}'.replace(',', '.') + ' đ'
