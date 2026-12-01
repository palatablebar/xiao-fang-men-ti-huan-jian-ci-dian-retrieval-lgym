from copy import deepcopy

from fireleaf.door_plate.service import inspect, materialize, run
from fireleaf.runtime import instant


ROWS = [{'id': 'left', 'spelling': '左开', 'side': 'left', 'precedence': 10},
 {'id': 'right', 'spelling': '右开', 'side': 'right', 'precedence': 10}]
UPSTREAM = {}
QUERY = {'message': 'ＤＣ－３０ 左开 华东',
 'region': 'east',
 'width': 880,
 'fire_rating': 60,
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['dc-30'], 'side': 'left', 'spans': [[0, 5]]}


def test_current_door_plate_decision_matches_reference():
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
    accepted, rejected = materialize([], [dict(ROWS[0], spelling=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('spelling:')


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


def test_fullwidth_plate_keeps_original_slice():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    request["message"] = "门扇 ＤＣ－３０ 右开"
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["spans"] == [[3,8]]
    assert decision["side"] == "right"
