"""孔距晚到重查、重启复现与回执确定性。"""
from fireleaf.workflow import fixture, open_store


def test_late_hole_spacing_rejudges_order_and_prior_receipt_stays_reproducible(tmp_path):
    store = open_store(tmp_path / 'service.sqlite')
    data = fixture()
    request = dict(data['degraded'], holes=120)

    first = store.decide(request)
    assert first['certainty'] == 'inferred'
    ticket = first['result']
    assert ticket['action'] == 'manual_review'
    assert ticket['items'] == ['cl31-kit']
    assert 'part' not in ticket and 'certificate' not in ticket
    assert ticket['reasons']['inference'] == 'inferred_without_nameplate'

    # 孔距记录晚到：按新记录对原单重判，旧结论不被覆盖。
    restarted = open_store(tmp_path / 'service.sqlite')
    revised = restarted.recheck(dict(request, holes=125))
    assert revised['certainty'] == 'inferred'
    assert revised['result']['items'] == []
    assert revised['result']['reasons']['cl31-kit'] == 'hole_spacing_mismatch'

    # 重启后待核结论与依据仍可按回执完整复现。
    assert open_store(tmp_path / 'service.sqlite').receipt(first['receipt']) == first


def test_nameplate_request_is_confirmed_and_carries_primary_part(tmp_path):
    store = open_store(tmp_path / 'service.sqlite')
    served = store.decide(fixture()['request'])
    assert served['certainty'] == 'confirmed'
    result = served['result']
    assert result['action'] == 'release_part'
    assert result['inferred'] is False
    assert result['part'] == 'dc33-kit'
    assert result['certificate'] == 'EN-DC33-26'
    assert result['items'] == ['dc33-kit']
