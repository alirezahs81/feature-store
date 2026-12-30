from feature_store.online.store import InMemoryOnlineStore


def test_online_put_get_delete():
    store = InMemoryOnlineStore()
    store.put("v", {"user_id": 1}, {"a": 1})
    assert store.get("v", {"user_id": 1}) == {"a": 1}
    assert store.delete("v", {"user_id": 1}) is True
    assert store.get("v", {"user_id": 1}) is None
