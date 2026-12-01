from copy import deepcopy

from fireleaf.frame_certification.service import inspect, materialize, run
from fireleaf.runtime import instant


ROWS = [{'id': 'cert-a', 'part': 'dc33-kit', 'rating': 60, 'certificate': 'EN-DC33-26', 'status': 'active'},
 {'id': 'cert-b', 'part': 'cl31-kit', 'rating': 90, 'certificate': 'EN-CL31-26', 'status': 'active'}]
UPSTREAM = {'fitting_catalog': {'items': ['dc33-kit'],
                     'reasons': {'zero-stock': 'unavailable_stock'},
                     'details': {'dc33-kit': {'holes': 120, 'lead_hours': 4}},
                     'rating': 60}}
QUERY = {'message': 'ＤＣ－３０ 左开 华东',
 'region': 'east',
 'width': 880,
 'fire_rating': 60,
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['dc33-kit'], 'certificates': {'dc33-kit': 'EN-DC33-26'}}


def test_current_frame_certification_decision_matches_reference():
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
    accepted, rejected = materialize([], [dict(ROWS[0], part=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('part:')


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


def test_revoked_certificate_cannot_be_used_for_replacement():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    rows[0]["status"] = "revoked"
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["items"] == []
    assert decision["reasons"]["dc33-kit"] == "certificate_missing"
