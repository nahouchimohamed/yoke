"""Store and recovery tests."""
from yoke.store.base import MemoryStore, SqliteStore, recover_leases


def test_memory_and_sqlite(tmp_path):
    for store in (MemoryStore(), SqliteStore(str(tmp_path / "t.db"))):
        store.put_lease("r1", {"session_id": "s1", "operator": "a"})
        store.put_assist("a1", {"robot_id": "r1"})
        store.put_operator("a", {"site": "site-a"})
        store.put_revoked("jti-1")
        assert "r1" in store.get_leases()
        assert store.list_assists()
        assert store.list_operators()
        assert "jti-1" in store.list_revoked()
        store.delete_lease("r1")
        assert recover_leases(store, None) == []
