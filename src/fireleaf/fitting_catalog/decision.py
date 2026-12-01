from ..semantics import count, outcome


def candidate_quality(entry, model, hole_spacing):
    if entry['model'] != model:
        return None, 'mount_type_mismatch'
    if entry['quantity'] <= 0:
        return None, 'unavailable_stock'
    if entry['holes'] <= 0 or entry['lead_hours'] < 0:
        return None, 'supplier_value_invalid'
    distance = abs(entry['holes'] - hole_spacing)
    if distance > 2:
        return None, 'hole_spacing_mismatch'
    return (distance, entry['lead_hours'], -entry['quantity'], entry['id']), None


def evaluate(rows, request, upstream, at):
    source = upstream['repair_intent']
    inferred = bool(source.get('inferred'))
    desired = count(request, 'holes', 120, lower=20, upper=500)
    ranked, details = [], {}
    reasons = dict(source['reasons'])
    for entry in rows:
        model = source['models'].get(entry['profile'])
        if model is None:
            continue
        order, issue = candidate_quality(entry, model, desired)
        if issue:
            reasons[entry['id']] = issue
        else:
            ranked.append(order)
            details[entry['id']] = {'holes': entry['holes'], 'lead_hours': entry['lead_hours']}
    return outcome([entry[-1] for entry in sorted(ranked)], reasons=reasons, details=details,
                   rating=source['rating'], inferred=inferred)
