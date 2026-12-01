from collections import defaultdict

from ..semantics import outcome, text


def collect_dictionary(rows, region):
    mappings = defaultdict(list)
    for rule in rows:
        if rule['region'] in (region, '*'):
            mappings[rule['alias'].casefold()].append(rule)
    return mappings


def resolve_alias(rules, region):
    if not rules:
        return [], []
    strength = lambda line: (line['region'] == region, line['priority'])
    best = max(map(strength, rules))
    hits = [rule for rule in rules if strength(rule) == best]
    return sorted({rule['family'] for rule in hits}), sorted(rule['id'] for rule in hits)


def evaluate(rows, request, upstream, at):
    marked = upstream['door_plate']
    inferred = bool(marked.get('inferred'))
    region = text(request, 'region')
    dictionary = collect_dictionary(rows, region)
    families, evidence = [], {}
    reasons = dict(marked['reasons'])
    for plate in marked['items']:
        choices, matched_rules = resolve_alias(dictionary[plate], region)
        evidence[plate] = matched_rules
        if len(choices) == 1:
            families.extend(choices)
        elif not choices:
            reasons[plate] = 'alias_unknown'
        else:
            reasons[plate] = 'alias_ambiguous'
    return outcome(dict.fromkeys(families), reasons=reasons, side=marked['side'],
                   evidence=evidence, inferred=inferred)
