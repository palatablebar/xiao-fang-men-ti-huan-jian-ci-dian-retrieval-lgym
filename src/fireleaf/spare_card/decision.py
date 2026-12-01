from ..semantics import outcome, text


def choose_policy(rows, region):
    policies = [item for item in rows if item['region'] == region and item['max_lead'] >= 0]
    if not policies:
        return None
    return min(policies, key=lambda item: (item['max_lead'], item['id']))


def evaluate(rows, request, upstream, at):
    evidence = upstream['frame_certification']
    inferred = bool(evidence.get('inferred'))
    policy = choose_policy(rows, text(request, 'region'))
    reasons = dict(evidence['reasons'])
    if policy is None:
        reasons['dispatch'] = 'regional_policy_missing'
        return outcome(evidence['items'], reasons=reasons, action='manual_review',
                       certificates=evidence['certificates'],
                       details={part: evidence['details'][part] for part in evidence['items']},
                       inferred=inferred)
    # 同型号不同孔距已在上游逐条核对；交期达标的候选全部保留，不能只留第一个。
    eligible, certificates, details = [], {}, {}
    for part in evidence['items']:
        part_record = evidence['details'][part]
        if part_record['lead_hours'] > policy['max_lead']:
            reasons[part] = 'lead_time_exceeds_sla'
            continue
        eligible.append(part)
        certificates[part] = evidence['certificates'][part]
        details[part] = part_record
    if inferred:
        # 没有铭牌时，回单只能给出待核候选，推断结果不得写成确定型号。
        reasons['inference'] = 'inferred_without_nameplate'
        return outcome(eligible, reasons=reasons, action='manual_review',
                       certificates=certificates, details=details, inferred=True,
                       installer_check=policy['instruction'])
    if eligible:
        result = outcome(eligible, reasons=reasons, action='release_part',
                         certificates=certificates, details=details, inferred=False,
                         installer_check=policy['instruction'])
        # 首个候选沿用主签发字段，历史回执仍可直接读取主备件与认证号。
        primary = eligible[0]
        result['part'] = primary
        result['certificate'] = certificates[primary]
        return result
    return outcome(reasons=reasons, action='manual_review', inferred=False,
                   installer_check=policy['instruction'])
