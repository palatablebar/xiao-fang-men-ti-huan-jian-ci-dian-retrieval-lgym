from copy import deepcopy

from fireleaf.spare_card.service import inspect, materialize, run
from fireleaf.runtime import instant


ROWS = [{'id': 'east-ops', 'region': 'east', 'max_lead': 8, 'instruction': '核测铰链侧净空'},
 {'id': 'west-ops', 'region': 'west', 'max_lead': 12, 'instruction': '核测门框净宽'}]
UPSTREAM = {'frame_certification': {'items': ['dc33-kit'],
                         'reasons': {'zero-stock': 'unavailable_stock'},
                         'certificates': {'dc33-kit': 'EN-DC33-26'},
                         'details': {'dc33-kit': {'holes': 120, 'lead_hours': 4}}}}
QUERY = {'message': 'ＤＣ－３０ 左开 华东',
 'region': 'east',
 'width': 880,
 'fire_rating': 60,
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['dc33-kit'], 'action': 'release_part'}


def test_current_spare_card_decision_matches_reference():
    receipt = inspect(deepcopy(ROWS), QUERY, UPSTREAM, AT)
    assert receipt['evaluated'] == len(ROWS)
    assert receipt['rejected'] == []
    for key, value in EXPECTED.items():
        assert receipt['decision'][key] == value


def test_duplicate_identifiers_leave_previous_revision_intact():
    accepted, rejected = materialize(ROWS, [ROWS[0], dict(ROWS[0], operation='remove')], allow_remove=True)
    assert sorted(row['id'] for row in accepted) == sorted(row['id'] for row in ROWS)
    assert [item['reason'] for item in rejected] == ['ambiguous_identifier', 'ambiguous_identifier']


def test_invalid_supplier_value_is_quarantined_at_its_row():
    accepted, rejected = materialize([], [dict(ROWS[0], region=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('region:')


def test_temporal_window_is_half_open():
    effective, _ = materialize([], [dict(row, ends=QUERY['at']) for row in ROWS], allow_remove=False)
    assert len(effective) == len(ROWS)
    assert run(effective, QUERY, UPSTREAM, AT) == run([], QUERY, UPSTREAM, AT)


def test_delta_withdrawal_removes_only_its_object():
    baseline, _ = materialize([], ROWS, allow_remove=False)
    removed = ROWS[0]['id']
    accepted, rejected = materialize(baseline, [{'id': removed, 'operation': 'remove'}], allow_remove=True)
    assert [row['id'] for row in accepted] == sorted(row['id'] for row in baseline if row['id'] != removed)
    unchanged, duplicate = materialize(accepted, [{'id': removed, 'operation': 'remove'}], allow_remove=True)
    assert rejected == []
    assert duplicate[0]['reason'] == 'unknown_withdrawal'
    assert unchanged == accepted


def test_delivery_sla_moves_qualified_part_to_manual_review():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    rows[0]["max_lead"] = 3
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["action"] == "manual_review"
    assert decision["reasons"]["dc33-kit"] == "lead_time_exceeds_sla"
