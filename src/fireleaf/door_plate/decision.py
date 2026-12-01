import re
from unicodedata import normalize

from ..semantics import outcome, text

PATTERN = re.compile(r'[A-Za-zＡ-Ｚａ-ｚ]{1,8}[\-－‐–][0-9０-９]{1,9}(?:[A-Za-zＡ-Ｚａ-ｚ])?')


def parse_plate(message):
    codes, spans = [], []
    for match in PATTERN.finditer(message):
        original = match.group()
        code = normalize('NFKC', original).casefold().replace('‐', '-').replace('–', '-')
        if code in codes:
            continue
        codes.append(code)
        spans.append(list(match.span()))
    return codes, spans


def door_hand(message, spellings):
    candidates = {}
    for entry in spellings:
        if entry['spelling'] in message:
            side = entry['side']
            candidates[side] = max(candidates.get(side, -1), entry['precedence'])
    if not candidates:
        return None, 'hand_unstated'
    best = max(candidates.values())
    matching = [direction for direction, priority in candidates.items() if priority == best]
    if len(matching) != 1:
        return None, 'conflicting_hands'
    return matching[0], None


def evaluate(rows, request, upstream, at):
    message = text(request, 'message')
    plates, spans = parse_plate(message)
    side, issue = door_hand(message, rows)
    reasons = {'hand': issue} if issue else {}
    inferred = not plates
    if inferred:
        # 铭牌被油漆覆盖或缺失：只能凭门宽/耐火等级/孔距推断，不能当作确定型号。
        reasons['plate'] = 'no_model_number'
    return outcome(plates, reasons=reasons, side=side, spans=spans, inferred=inferred)
