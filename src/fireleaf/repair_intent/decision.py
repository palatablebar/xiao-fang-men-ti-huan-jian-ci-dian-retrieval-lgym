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
    width = count(request, 'width', lower=300, upper=3000)
    rating = count(request, 'fire_rating', lower=30, upper=240)
    families = set(selection['items'])
    reasons = dict(selection['reasons'])
    profiles = {}
    for profile in rows:
        key = profile['id']
        if profile['family'] not in families:
            continue
        issue = incompatibility(profile, selection['side'], width)
        if issue:
            reasons[key] = issue
            continue
        profiles[key] = profile['model']
    return outcome(profiles, reasons=reasons, rating=rating, models=profiles)
