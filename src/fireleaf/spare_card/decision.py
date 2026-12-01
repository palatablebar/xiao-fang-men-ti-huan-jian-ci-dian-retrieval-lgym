from ..semantics import outcome, text


def choose_policy(rows, region):
    policies = [item for item in rows if item['region'] == region and item['max_lead'] >= 0]
    if not policies:
        return None
    return min(policies, key=lambda item: (item['max_lead'], item['id']))


def evaluate(rows, request, upstream, at):
    evidence = upstream['frame_certification']
    policy = choose_policy(rows, text(request, 'region'))
    reasons = dict(evidence['reasons'])
    if policy is None:
        reasons['dispatch'] = 'regional_policy_missing'
        return outcome(reasons=reasons, action='manual_review')
    for part in evidence['items']:
        part_record = evidence['details'][part]
        if part_record['lead_hours'] > policy['max_lead']:
            reasons[part] = 'lead_time_exceeds_sla'
            continue
        return outcome([part], reasons=reasons, action='release_part',
                       certificate=evidence['certificates'][part], installer_check=policy['instruction'])
    return outcome(reasons=reasons, action='manual_review')
