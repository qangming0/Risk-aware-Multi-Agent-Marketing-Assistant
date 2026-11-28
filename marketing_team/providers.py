import os, json, base64, urllib.request, uuid, time
from pathlib import Path
from pydantic import ValidationError
from .policy import clean, redact

class ProviderError(RuntimeError): pass


class CallBudgetExceeded(ProviderError):
    """A local call limit stopped a request before network execution."""


def strict_schema(schema):
    """Keep the Pydantic contract; require explicit defaults on the API wire."""
    result = schema.model_json_schema()
    def walk(node):
        if isinstance(node, dict):
            node.pop('default', None)
            if node.get('type') == 'object' and 'properties' in node:
                node['additionalProperties'] = False
                node['required'] = list(node['properties'])
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)
    walk(result)
    return result

def post(url, key, payload):
    # Never log payloads, credentials or raw provider error bodies.
    if not key: raise ProviderError('Missing API key')
    req=urllib.request.Request(url, data=json.dumps(clean(payload),ensure_ascii=False).encode(),
        headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST')
    try:
        with urllib.request.urlopen(req, timeout=45) as r: return json.load(r)
    except Exception as e: raise ProviderError(f'External API failed: {type(e).__name__}') from None

class LiveProvider:
    mode='live'
    def __init__(self, max_api_calls=None, max_completion_tokens=None):
        if max_api_calls is not None and (not isinstance(max_api_calls, int) or isinstance(max_api_calls, bool) or max_api_calls < 0):
            raise ValueError('API call limit must be nonnegative')
        if max_completion_tokens is not None and (not isinstance(max_completion_tokens, int) or isinstance(max_completion_tokens, bool) or max_completion_tokens <= 0):
            raise ValueError('Completion token limit must be positive')
        self.key=os.getenv('OPENAI_API_KEY','')
        self.model=os.getenv('OPENAI_MODEL','gpt-4o-mini')
        self.image_model=os.getenv('OPENAI_IMAGE_MODEL','gpt-image-1')
        self.search_key=os.getenv('TAVILY_API_KEY','')
        # Set false for an explicitly selected legacy model without schema support.
        self.schema_enforcement=os.getenv('OPENAI_SCHEMA_ENFORCEMENT','true').lower() != 'false'
        self.max_api_calls = max_api_calls
        self.max_completion_tokens = max_completion_tokens
        self.call_records = []

    def _completion(self, payload, attempt, schema_name):
        if self.max_api_calls is not None and len(self.call_records) >= self.max_api_calls:
            raise CallBudgetExceeded('Configured API call limit reached')
        record = {'attempt':attempt + 1, 'schema':schema_name, 'outcome':'provider_error',
                  'latency_ms':None, 'usage':None}
        self.call_records.append(record)
        start = time.perf_counter()
        try:
            data = post('https://api.openai.com/v1/chat/completions', self.key, payload)
            usage = data.get('usage') if isinstance(data, dict) else None
            if isinstance(usage, dict):
                observed = {name:usage.get(name) for name in ('prompt_tokens','completion_tokens','total_tokens')}
                if all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in observed.values()):
                    record['usage'] = observed
            return data, record
        finally:
            record['latency_ms'] = round((time.perf_counter() - start) * 1000, 3)
    def structured(self, instructions, payload, schema):
        wire_schema = strict_schema(schema)
        response_format = ({'type':'json_schema','json_schema':{'name':schema.__name__,
                            'strict':True,'schema':wire_schema}} if self.schema_enforcement
                           else {'type':'json_object'})
        messages = [{'role':'system','content':instructions +
                     ' Return only a JSON object matching this schema, including all fields: ' +
                     json.dumps(wire_schema,ensure_ascii=False)},
                    {'role':'user','content':json.dumps(clean(payload),ensure_ascii=False)}]
        for attempt in range(2):
            # Transport/auth failures and refusals are not repaired or retried here.
            request = {'model':self.model,'response_format':response_format,'messages':messages}
            if self.max_completion_tokens is not None:
                request['max_completion_tokens'] = self.max_completion_tokens
            data, record = self._completion(request, attempt, schema.__name__)
            try:
                choice = data['choices'][0]
                message = choice['message']
                if not isinstance(message, dict):
                    raise ValueError('Invalid message envelope')
                if message.get('refusal'):
                    record['outcome'] = 'refused'
                    raise ProviderError('Provider refused structured request')
                if choice.get('finish_reason') == 'content_filter':
                    record['outcome'] = 'filtered'
                    raise ProviderError('Provider filtered structured request')
                if choice.get('finish_reason') not in (None, 'stop'):
                    raise ValueError('Incomplete model output')
                content = message.get('content')
                if not isinstance(content, str) or not content.strip():
                    raise ValueError('Missing model content')
                result = schema.model_validate_json(content, context={'llm':True})
                record['outcome'] = 'valid'
                return result
            except (ValidationError, ValueError, KeyError, IndexError, TypeError):
                record['outcome'] = 'invalid_output'
                if attempt:
                    raise ProviderError('Invalid structured output after one repair') from None
                # Do not echo untrusted output, validation values, or provider error bodies.
                messages.append({'role':'user','content':
                    'The previous response failed JSON, schema, or semantic validation. '
                    'Re-evaluate the original request and return a complete valid JSON object. '
                    'Include objectives and reasons for active requirements; obey feedback contracts. '
                    'Do not invent missing information. This is the only repair attempt.'})
    def search(self, query):
        data=post('https://api.tavily.com/search',self.search_key,{'query':redact(query),'max_results':4,'search_depth':'basic'})
        return [{'title':redact(str(x.get('title',''))),'url':str(x.get('url','')),'snippet':redact(str(x.get('content','')))[:1800]} for x in data.get('results',[]) if str(x.get('url','')).startswith(('https://','http://'))]
    def image(self,prompt,folder):
        data=post('https://api.openai.com/v1/images/generations',self.key,{'model':self.image_model,'prompt':redact(prompt),'size':'1024x1024','n':1})
        path=Path(folder)/(uuid.uuid4().hex+'.png'); path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(base64.b64decode(data['data'][0]['b64_json']))
        return str(path)

class MockProvider:
    mode='mock'
    def search(self,query):
        return [{'title':'DEMO fixture – not a real market source','url':'','snippet':'Synthetic example: a coffee shop may test a limited student offer during quiet hours. No current market claim.'}]
    def image(self,prompt,folder):
        from PIL import Image, ImageDraw
        path=Path(folder)/(uuid.uuid4().hex+'.png'); path.parent.mkdir(parents=True,exist_ok=True)
        im=Image.new('RGB',(768,768),'#f4e5cf'); d=ImageDraw.Draw(im)
        d.ellipse((225,170,560,505),fill='#6f4430'); d.ellipse((250,195,535,480),fill='#bd936f'); d.ellipse((285,230,500,445),fill='#4c3027')
        d.text((40,40),'DEMO / MOCK IMAGE',fill='#35231c'); d.text((40,650),'COFFEE CONCEPT - NOT AI GENERATED',fill='#35231c')
        im.save(path); return str(path)
