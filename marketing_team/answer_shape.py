"""Undo packaging mistakes in a model's JSON answer (app turns only, before any content rule).

The guide is the same JSON schema that was sent with the request. This step may unwrap, convert or
fill a field that has a neutral value. It never invents a verdict, a severity, an amount, a flag or
a finding: those stay missing, and the validators and the single repair handle them as before.
Every change is recorded next to the model's original answer.
"""
import json
import re

# A required sentence about the answer itself, never about the shop, the plan or its risks.
NOTES = {'termination_reason': 'AI không nêu lý do dừng', 'search_reason': 'AI không nêu lý do tìm kiếm',
         'qualification': 'AI không nêu độ tin cậy; cần kiểm tra lại'}
# Fields of the stored cost line that product_output still reads or explains when the model sends them.
KEPT = frozenset({'amount_vnd', 'basis'})
_WRAPPERS = ('items', 'list', 'values', 'value', 'data', 'result', 'output', 'response', 'properties', 'object')


def parse(content):
    """JSON of an answer; a surrounding code fence is ignored. Raises ValueError like json.loads."""
    try:
        return json.loads(content)
    except ValueError:
        match = re.fullmatch(r'\s*```(?:json)?\s*\n(.*?)\n?\s*```\s*', content, re.DOTALL)
        if not match:
            raise
        return json.loads(match[1])


def _decoded(value, kind):
    """A nested value that the model sent as a JSON string."""
    if isinstance(value, str) and value.strip()[:1] in '[{' and value.strip():
        try:
            inner = json.loads(value)
        except ValueError:
            return value
        return inner if isinstance(inner, kind) else value
    return value


class _Fitter:
    def __init__(self, schema):
        self.defs, self.changes = schema.get('$defs', {}), []

    def note(self, path, text):
        self.changes.append('JSON shape: ' + ('.'.join(map(str, path)) or 'answer') + ' ' + text)

    def resolve(self, node):
        """(schema without $ref, whether null is allowed)."""
        nullable = False
        while True:
            if '$ref' in node:
                node = self.defs[node['$ref'].split('/')[-1]]
            elif 'anyOf' in node:
                branches = [b for b in node['anyOf'] if b.get('type') != 'null']
                nullable = nullable or len(branches) < len(node['anyOf'])
                if len(branches) != 1:
                    return {}, nullable
                node = branches[0]
            elif len(node.get('allOf', [])) == 1:
                node = node['allOf'][0]
            else:
                return node, nullable

    def fit(self, value, node, path):
        node, nullable = self.resolve(node)
        if nullable and (value is None or value == {} or isinstance(value, str) and value.strip().casefold() in ('', 'null', 'none')):
            if value is not None:
                self.note(path, 'empty value set to null')
            return None
        kind = node.get('type')
        if kind == 'object' and 'properties' in node:
            return self.object(value, node, path)
        if kind == 'array':
            return self.array(value, node, path)
        if kind == 'string':
            return self.string(value, node, path)
        if kind == 'integer':
            return self.integer(value, path)
        if kind == 'boolean' and isinstance(value, str) and value.strip().casefold() in ('true', 'false'):
            self.note(path, 'text converted to true/false')
            return value.strip().casefold() == 'true'
        return value

    def object(self, value, node, path):
        fields = node['properties']
        found = _decoded(value, (dict, list))
        while True:
            if isinstance(found, list) and len(found) == 1 and isinstance(found[0], dict):
                found = found[0]
            elif isinstance(found, dict) and len(found) == 1 and not set(found) & set(fields):
                key, inner = next(iter(found.items()))
                if not (isinstance(inner, dict) and set(inner) & set(fields)
                        or isinstance(inner, list) and len(inner) == 1 and isinstance(inner[0], dict)):
                    break
                found = inner
            else:
                break
        if found is not value:
            self.note(path, 'unwrapped to one object')
        if not isinstance(found, dict):
            return found
        extra = {k: v for k, v in found.items() if k not in fields}
        result = {}
        for name, child in fields.items():
            if name in found:
                result[name] = self.fit(found[name], child, path + [name])
                continue
            missing, neutral = self.absent(name, child, extra, path)
            if not missing:
                result[name] = neutral
        kept = {k: v for k, v in extra.items() if k in KEPT}
        dropped = sorted(str(k)[:40] for k in extra if k not in KEPT)
        if dropped:
            self.note(path, 'unknown field dropped: ' + ', '.join(dropped))
        return {**result, **kept}

    def absent(self, name, child, extra, path):
        """(still missing, value) for a field the model left out."""
        node, nullable = self.resolve(child)
        if node.get('type') == 'object' and set(node.get('required', [])) <= set(extra) and node.get('required'):
            # The nested object's own fields were written one level too high.
            self.note(path + [name], 'nested again from fields one level up')
            return False, self.fit({k: extra.pop(k) for k in node['required']}, node, path + [name])
        if nullable:
            neutral = None
        elif node.get('type') == 'array' and not node.get('minItems'):
            neutral = []
        elif node.get('type') == 'string' and 'enum' not in node and not node.get('minLength'):
            neutral = ''
        elif name in NOTES:
            neutral = NOTES[name]
        else:
            return True, None
        self.note(path + [name], 'missing field set to ' + json.dumps(neutral, ensure_ascii=False))
        return False, neutral

    def array(self, value, node, path):
        item, _ = self.resolve(node.get('items', {}))
        fields = set(item.get('properties', {}))
        found = _decoded(value, (dict, list))
        if isinstance(found, dict):
            lists = [k for k, v in found.items() if isinstance(v, list)]
            name = str(path[-1]) if path else ''
            wrapper = next((k for k in lists if k in (*_WRAPPERS, name)), None)
            others = set(found) - {wrapper, 'type'}
            if wrapper and not others and not (fields and wrapper in fields):
                found = found[wrapper]
            elif fields and set(found) & fields:
                found = [found]
            elif not found:
                found = []
            elif fields and all(isinstance(v, dict) and set(v) & fields for v in found.values()):
                found = list(found.values())
        elif found is None and not node.get('minItems'):
            found = []
        elif isinstance(found, str) and item.get('type') == 'string' and 'enum' not in item:
            found = [found] if found.strip() else []
        elif isinstance(found, list) and len(found) == 1 and isinstance(found[0], list):
            found = found[0]
        if found is not value:
            self.note(path, 'unwrapped to a list')
        if not isinstance(found, list):
            return found
        return [self.fit(v, node.get('items', {}), path + [i]) for i, v in enumerate(found)]

    def string(self, value, node, path):
        choices = node.get('enum')
        if choices:
            key = re.sub(r'[\s-]+', '_', value.strip()).casefold() if isinstance(value, str) else None
            match = next((c for c in choices if isinstance(c, str) and c.casefold() == key), None)
            if match and match != value:
                self.note(path, 'spelling matched to ' + match)
            return match or value
        found = value
        if value is None and not node.get('minLength'):
            found = ''
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            found = str(value)
        elif isinstance(value, list) and value and all(isinstance(v, str) for v in value):
            found = '\n'.join(value)
        if path and path[-1] in NOTES and (found is None or isinstance(found, str) and len(found.strip()) < node.get('minLength', 0)):
            found = NOTES[path[-1]]
        if found is not value:
            self.note(path, 'converted to text' if value else 'empty text set to ' + json.dumps(found, ensure_ascii=False))
        return found

    def integer(self, value, path):
        found = value
        if isinstance(value, float) and value == int(value):
            found = int(value)
        elif isinstance(value, str) and re.fullmatch(r'\d+|\d{1,3}(?:[.,]\d{3})+', value.strip()):
            found = int(re.sub(r'[.,]', '', value))
        if found is not value:
            self.note(path, 'converted to a whole number')
        return found


def fit_shape(value, schema):
    """(answer in the shape of the schema as far as packaging allows, list of changes)."""
    fitter = _Fitter(schema)
    return fitter.fit(value, {k: v for k, v in schema.items() if k != '$defs'}, []), fitter.changes
