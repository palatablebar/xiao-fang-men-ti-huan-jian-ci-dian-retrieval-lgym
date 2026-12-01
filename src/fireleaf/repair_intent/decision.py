from ..semantics import count, outcome


def incompatibility(profile, hand, width):
    if profile['min_width'] > profile['max_width']:
        return 'invalid_width_range'
    if not profile['min_width'] <= width <= profile['max_width']:
        return 'outside_frame_width'
    if hand is None and not (profile['left_ok'] and profile['right_ok']):
        return 'hand_verification_required'
    if hand == 'left' and not profile['left_ok']:
        return 'hand_incompatible'
    if hand == 'right' and not profile['right_ok']:
        return 'hand_incompatible'
    return None


def evaluate(rows, request, upstream, at):
    selection = upstream['regional_glossary']
    inferred = bool(selection.get('inferred'))
    width = count(request, 'width', lower=300, upper=3000)
    rating = count(request, 'fire_rating', lower=30, upper=240)
    families = set(selection['items'])
    reasons = dict(selection['reasons'])
    profiles = {}
    for profile in rows:
        key = profile['id']
        # 无铭牌时没有可信系列，按门宽、门向和耐火等级在全系列内推断候选，
        # 结论沿链路标记为 inferred，不能当作确定型号写入回单。
        if not inferred and profile['family'] not in families:
            continue
        issue = incompatibility(profile, selection['side'], width)
        if issue:
            reasons[key] = issue
            continue
        profiles[key] = profile['model']
    if inferred:
        reasons['inference'] = 'inferred_without_nameplate'
    return outcome(profiles, reasons=reasons, rating=rating, models=profiles, inferred=inferred)
