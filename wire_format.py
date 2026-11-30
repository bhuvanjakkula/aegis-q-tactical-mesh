"""Strict bounded JSON intake for untrusted exchange files."""
import json


def loads(raw):
    if len(raw) > 250000:
        raise ValueError('Exchange JSON exceeds 250 KB limit.')

    def object_pairs(pairs):
        value = {}
        for key,item in pairs:
            if key in value:
                raise ValueError('Duplicate JSON field rejected.')
            value[key] = item
        return value

    def constant(value):
        raise ValueError('Non-finite JSON number rejected.')

    try:
        value = json.loads(raw,object_pairs_hook=object_pairs,parse_constant=constant)
    except (RecursionError,UnicodeDecodeError) as exc:
        raise ValueError('Malformed or excessively nested JSON.') from exc
    if not isinstance(value,dict):
        raise ValueError('JSON root must be an object.')
    pending = [(value,0)]
    count = 0
    while pending:
        item,depth = pending.pop()
        count += 1
        if depth > 32 or count > 10000:
            raise ValueError('JSON structure exceeds intake limits.')
        if isinstance(item,dict):
            pending.extend((v,depth+1) for v in item.values())
        elif isinstance(item,list):
            pending.extend((v,depth+1) for v in item)
    return value
