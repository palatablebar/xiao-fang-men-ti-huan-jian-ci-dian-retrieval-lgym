from copy import deepcopy

from fireleaf.regional_glossary.service import inspect, materialize, run
from fireleaf.runtime import instant


ROWS = [{'id': 'east-30', 'alias': 'dc-30', 'family': 'cl30', 'region': 'east', 'priority': 20},
 {'id': 'all-30', 'alias': 'dc-30', 'family': 'generic30', 'region': '*', 'priority': 99},
 {'id': 'east-40', 'alias': 'dc-40', 'family': 'cl40', 'region': 'east', 'priority': 20}]
UPSTREAM = {'door_plate': {'items': ['dc-30'], 'reasons': {}, 'side': 'left', 'spans': [[0, 5]]}}
QUERY = {'message': 'ＤＣ－３０ 左开 华东',
 'region': 'east',
 'width': 880,
 'fire_rating': 60,
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['cl30'], 'side': 'left'}


def test_current_regional_glossary_decision_matches_reference():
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
    accepted, rejected = materialize([], [dict(ROWS[0], alias=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('alias:')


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


def test_regional_mapping_beats_higher_priority_global_alias():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    request["region"] = "west"
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["items"] == ["generic30"]
    assert decision["evidence"] == {"dc-30": ["all-30"]}
