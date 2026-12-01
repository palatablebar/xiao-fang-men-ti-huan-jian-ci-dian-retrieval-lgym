"""无铭牌推断路径：候选只作待核结论，回单不得把推断写成确定型号。"""
from copy import deepcopy

from fireleaf.runtime import instant

AT = instant('2026-12-01T08:00:00Z')
REGION = 'east'

# 两个系列都覆盖门宽 880，且均支持左右开；无铭牌时都应进入推断候选。
INTENT_ROWS = [
    {'id': 'p-30', 'family': 'cl30', 'model': 'overhead', 'left_ok': True, 'right_ok': True,
     'min_width': 700, 'max_width': 1000},
    {'id': 'p-31', 'family': 'cl31', 'model': 'concealed', 'left_ok': True, 'right_ok': True,
     'min_width': 800, 'max_width': 940},
    {'id': 'p-narrow', 'family': 'cl99', 'model': 'overhead', 'left_ok': True, 'right_ok': True,
     'min_width': 400, 'max_width': 600},
]
FITTING_ROWS = [
    {'id': 'dc33-kit', 'profile': 'p-30', 'model': 'overhead', 'holes': 120,
     'lead_hours': 4, 'quantity': 7},
    {'id': 'dc33-wide', 'profile': 'p-30', 'model': 'overhead', 'holes': 180,
     'lead_hours': 3, 'quantity': 5},
    {'id': 'cl31-kit', 'profile': 'p-31', 'model': 'concealed', 'holes': 121,
     'lead_hours': 2, 'quantity': 3},
    {'id': 'cl31-off', 'profile': 'p-31', 'model': 'concealed', 'holes': 130,
     'lead_hours': 2, 'quantity': 3},
    {'id': 'zero-stock', 'profile': 'p-30', 'model': 'overhead', 'holes': 120,
     'lead_hours': 0, 'quantity': 0},
]
CERT_ROWS = [
    {'id': 'cert-a', 'part': 'dc33-kit', 'rating': 60, 'certificate': 'EN-DC33-26', 'status': 'active'},
    {'id': 'cert-b', 'part': 'dc33-wide', 'rating': 60, 'certificate': 'EN-DC33W-26', 'status': 'active'},
    {'id': 'cert-c', 'part': 'cl31-kit', 'rating': 90, 'certificate': 'EN-CL31-26', 'status': 'active'},
    {'id': 'cert-d', 'part': 'cl31-off', 'rating': 90, 'certificate': 'EN-CL31X-26', 'status': 'active'},
]
CARD_ROWS = [
    {'id': 'east-ops', 'region': 'east', 'max_lead': 8, 'instruction': '核测铰链侧净空'},
]

NO_PLATE_MESSAGE = '铭牌被油漆盖住，现场量得门宽和孔距'


def request_with(holes):
    return {'message': NO_PLATE_MESSAGE, 'region': REGION, 'width': 880,
            'fire_rating': 60, 'holes': holes, 'at': '2026-12-01T08:00:00Z'}


def run_pipeline(holes):
    from fireleaf.door_plate.service import run as run_plate
    from fireleaf.regional_glossary.service import run as run_glossary
    from fireleaf.repair_intent.service import run as run_intent
    from fireleaf.fitting_catalog.service import run as run_catalog
    from fireleaf.frame_certification.service import run as run_cert
    from fireleaf.spare_card.service import run as run_card

    request = request_with(holes)
    context = {}
    context['door_plate'] = run_plate([], request, context, AT)
    context['regional_glossary'] = run_glossary([], request, context, AT)
    context['repair_intent'] = run_intent(deepcopy(INTENT_ROWS), request, context, AT)
    context['fitting_catalog'] = run_catalog(deepcopy(FITTING_ROWS), request, context, AT)
    context['frame_certification'] = run_cert(deepcopy(CERT_ROWS), request, context, AT)
    context['spare_card'] = run_card(deepcopy(CARD_ROWS), request, context, AT)
    return request, context


def test_every_stage_flags_inference_and_never_reports_a_confirmed_model():
    _, context = run_pipeline(holes=120)
    assert context['door_plate']['items'] == []
    assert context['door_plate']['inferred'] is True
    assert context['regional_glossary']['inferred'] is True
    assert context['repair_intent']['inferred'] is True
    assert context['fitting_catalog']['inferred'] is True
    assert context['frame_certification']['inferred'] is True
    ticket = context['spare_card']
    assert ticket['inferred'] is True
    assert ticket['action'] == 'manual_review'
    assert 'part' not in ticket and 'certificate' not in ticket
    assert ticket['reasons']['inference'] == 'inferred_without_nameplate'


def test_inferred_pipeline_keeps_every_qualified_model_instead_of_first_only():
    _, context = run_pipeline(holes=120)
    # dc33-kit 与 cl31-kit 孔距都在容差内且认证、库存、交期达标，必须同时保留。
    assert context['frame_certification']['items'] == ['dc33-kit', 'cl31-kit']
    ticket = context['spare_card']
    assert ticket['items'] == ['dc33-kit', 'cl31-kit']
    assert set(ticket['certificates']) == {'cl31-kit', 'dc33-kit'}


def test_same_model_with_different_hole_spacing_is_checked_row_by_row():
    _, context = run_pipeline(holes=120)
    catalog = context['fitting_catalog']
    # 同型号 overhead 的 dc33-wide(180) 孔距对不上，不得进候选；dc33-kit(120) 可以。
    assert 'dc33-wide' in catalog['reasons']
    assert catalog['reasons']['dc33-wide'] == 'hole_spacing_mismatch'
    assert 'dc33-kit' in catalog['items']
    # cl31-off(130) 与目标 120 相差 10，同样逐行排除。
    assert catalog['reasons']['cl31-off'] == 'hole_spacing_mismatch'


def test_late_hole_spacing_record_rejudges_the_original_order():
    first_request, first = run_pipeline(holes=120)
    # 孔距记录晚到，从 120 改为 180：cl31 系全部失配，只剩 dc33-wide。
    revised_request, revised = run_pipeline(holes=180)
    assert revised_request != first_request
    assert revised['fitting_catalog']['items'] == ['dc33-wide']
    assert revised['frame_certification']['items'] == ['dc33-wide']
    assert revised['spare_card']['items'] == ['dc33-wide']
    assert revised['spare_card']['action'] == 'manual_review'
    # 第一次结论未被覆盖，仍可作为待核依据复现。
    assert first['spare_card']['items'] == ['dc33-kit', 'cl31-kit']
