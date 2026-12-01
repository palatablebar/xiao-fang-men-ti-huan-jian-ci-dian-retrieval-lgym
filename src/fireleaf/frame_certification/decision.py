from collections import defaultdict

from ..semantics import outcome


def current_certificates(rows, minimum):
    matching = defaultdict(list)
    withdrawn = {row['certificate'] for row in rows if row['status'] == 'revoked'}
    for row in rows:
        if row['status'] != 'active' or row['certificate'] in withdrawn:
            continue
        if row['rating'] < minimum:
            continue
        matching[row['part']].append(row)
    return {part: min(eligible, key=lambda line: (line['rating'], line['certificate']))['certificate']
            for part, eligible in matching.items()}


def evaluate(rows, request, upstream, at):
    candidates = upstream['fitting_catalog']
    inferred = bool(candidates.get('inferred'))
    certificates = current_certificates(rows, candidates['rating'])
    reasons = dict(candidates['reasons'])
    approved = []
    evidence = {}
    for part in candidates['items']:
        if part not in certificates:
            reasons[part] = 'certificate_missing'
            continue
        approved.append(part)
        evidence[part] = certificates[part]
    return outcome(approved, reasons=reasons, certificates=evidence,
                   details={part: candidates['details'][part] for part in approved},
                   inferred=inferred)
