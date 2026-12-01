from copy import deepcopy

from fireleaf.repair_intent.service import inspect, materialize, run
from fireleaf.runtime import instant


ROWS = [{'id': 'p-30',
  'family': 'cl30',
  'model': 'overhead',
  'left_ok': True,
  'right_ok': False,
  'min_width': 700,
  'max_width': 1000},
 {'id': 'p-31',
  'family': 'cl31',
  'model': 'concealed',
  'left_ok': True,
  'right_ok': True,
  'min_width': 800,
  'max_width': 940}]
UPSTREAM = {'regional_glossary': {'items': ['cl30'],
                       'reasons': {},
                       'side': 'left',
                       'evidence': {'dc-30': ['east-30']}}}
QUERY = {'message': 'ＤＣ－３０ 左开 华东',
 'region': 'east',
 'width': 880,
 'fire_rating': 60,
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['p-30'], 'rating': 60}


def test_current_repair_intent_decision_matches_reference():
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
    accepted, rejected = materialize([], [dict(ROWS[0], family=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('family:')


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


def test_width_boundary_requires_matching_handedness():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    request.update(width=1000)
    upstream["regional_glossary"]["side"] = "right"
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["items"] == []
    assert decision["reasons"]["p-30"] == "hand_incompatible"
