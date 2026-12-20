"""Tests de la API de ballesta pesada (api/app/heavy_bowgun.py) con TestClient sobre build/catalog.db (solo lectura).

Run: python -m pytest tests/test_heavy_bowgun_api.py -q
"""
import os
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))
CATALOG = Path(os.environ.get("MHW_TEST_CATALOG") or ROOT / "build" / "catalog.db")


def _ready(path: Path) -> bool:
    if not path.is_file():
        return False
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE name = 'hbg_monsters'").fetchone() is not None
    finally:
        con.close()


pytestmark = pytest.mark.skipif(not _ready(CATALOG), reason="catalog.db missing or without hbg_monsters")

from app import db, settings, userdb  # noqa: E402
from app.heavy_bowgun import ENDGAME, RANK_KEYS, _tier  # noqa: E402


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    from starlette.testclient import TestClient
    from app.main import app

    user = tmp_path_factory.mktemp("hbg") / "user.db"
    userdb.migrate(user)
    db.close_pool()
    db.open_pool(user, CATALOG)
    mp = pytest.MonkeyPatch()
    mp.setattr(settings, "SESSION_TOKEN", None)
    try:
        with TestClient(app, base_url="http://127.0.0.1") as c:
            yield c
    finally:
        mp.undo()
        db.close_pool()


@pytest.fixture(scope="module")
def data(client):
    r = client.get("/api/heavy-bowgun")
    assert r.status_code == 200
    return r.json()


def test_shape(data):
    for k in ("archetypes", "monsters", "guns", "ammo_rank", "ammo_labels", "mods", "sections", "credits", "videos"):
        assert data[k], k
    assert data["guide_slug"] == "ballesta-pesada"
    assert set(data["ammo_rank"]) == set(RANK_KEYS)
    assert data["ammo_labels"]["sticky3"] == "Explosivo 3"
    m = data["monsters"][0]
    assert isinstance(m["needs_review"], bool)
    assert set(m["weak"]) == {"fire", "water", "thunder", "ice", "dragon", "poison", "sleep", "paralysis", "blast", "stun"}
    assert all(isinstance(x["needs_review"], bool) for x in data["mods"] + data["sections"] + data["archetypes"])
    assert isinstance(data["videos"][0]["topics"], list)
    assert [m["sort_order"] for m in data["monsters"]] == sorted(m["sort_order"] for m in data["monsters"])


def test_counts(data):
    assert len(data["monsters"]) == 70
    assert [a["letter"] for a in data["archetypes"]] == list("ABCDE")
    ids = {m["monster_id"] for m in data["monsters"]}
    assert sorted(i for a in data["archetypes"] for i in a["monster_ids"]) == sorted(ids)
    assert all(a["skills"] and "max_level" in a["skills"][0] for a in data["archetypes"])


def test_option_guns_have_ammo(data):
    n = 0
    for m in data["monsters"]:
        for o in m["options"]:
            for g in (o["gun_pre"], o["gun_end"]):
                if g:
                    n += 1
                    assert g["ammo"] and g["ammo"]["clip"] > 0, (m["name_en"], o["ammo"], g["name_en"])
    assert n > 0


def test_ammo_rank(data):
    for key, tiers in data["ammo_rank"].items():
        for tier, lst in tiers.items():
            assert len(lst) <= 6
            assert [g["attack"] for g in lst] == sorted((g["attack"] for g in lst), reverse=True)
            for g in lst:
                assert g["ammo"]["clip"] > 0 and g["rarity"] >= 10
                assert g["tier"] == tier == ("end" if ENDGAME.search(g["name_en"]) else "pre")
    assert data["ammo_rank"]["pierce3"]["end"]


def test_monster_endpoint(client, data):
    mid = data["monsters"][0]["monster_id"]
    r = client.get(f"/api/heavy-bowgun/monster/{mid}")
    assert r.status_code == 200
    j = r.json()
    assert j["monster_id"] == mid and j["primary"]["letter"] in "ABCDE" and j["options"]
    listed = {m["monster_id"] for m in data["monsters"]}
    unlisted = next(i for i in range(1, 10_000) if i not in listed)
    r = client.get(f"/api/heavy-bowgun/monster/{unlisted}")
    assert r.status_code == 404 and "ballesta" in r.json()["detail"]
    assert client.get("/api/heavy-bowgun/monster/abc").status_code == 422
    assert client.get("/api/heavy-bowgun/monster/0").status_code == 422


def test_weapon_ammo_block(client):
    w = client.get("/api/weapons/20105").json()
    assert w["name_en"] == "Safi's Snipecannon"
    assert w["ammo"]["ammo"]["pierce3"]["clip"] > 0
    gs = client.get("/api/weapons", params={"weapon_type": "great-sword", "limit": 1}).json()[0]["id"]
    assert client.get(f"/api/weapons/{gs}").json()["ammo"] is None


def _rx(name):
    return "end" if ENDGAME.search(name) else "pre"


def test_tiers_consistent(data):
    assert ENDGAME.search("Demonlord Beastbuster") and not ENDGAME.search("Stygian Zinogre Cannon")
    for m in data["monsters"]:
        for o in m["options"]:
            gp, ge = o["gun_pre"], o["gun_end"]
            if gp:
                assert gp["tier"] == _tier(gp["name_en"]) == "pre", (m["name_en"], o["ammo"], gp["name_en"])
            if ge:
                # the sheet's endgame column only ever holds endgame guns (generator picks from the ENDGAME list)
                assert ge["tier"] == _tier(ge["name_en"]) == "end", (m["name_en"], o["ammo"], ge["name_en"])
    for a in data["archetypes"]:
        for g in a["guns"]:
            assert g["tier"] == _rx(g["name_en"]), (a["id"], g["name_en"])
    for g in data["guns"]:
        assert g["tier"] == _rx(g["name_en"]), g["name_en"]
    for tiers in data["ammo_rank"].values():
        assert not any(ENDGAME.search(g["name_en"]) for g in tiers["pre"])


def test_variants_in_payload(data):
    by = {a["id"]: a for a in data["archetypes"]}
    assert {k for k, a in by.items() if a["variants"]} == {"hbg_sticky", "hbg_pierce", "hbg_spread"}
    assert not by["hbg_elemental"]["variants"] and not by["hbg_normal"]["variants"]
    mods = {m["id"] for m in data["mods"]}
    vids = {v["youtube_id"] for v in data["videos"]}
    for a in by.values():
        for v in a["variants"]:
            g = v["gun"]
            assert g["weapon_id"] and g["name_es"] and g["tier"] == "end", (a["id"], g)
            assert g["ammo"] and g["ammo"]["clip"] > 0, (a["id"], g["name_en"])
            assert v["video_id"] in vids and v["author"] == "Chancla de Fresa"
            assert v["set_bonuses"] and all(b["id"] and b["name_es"] for b in v["set_bonuses"])
            assert all(s["skill_id"] and s["name_es"] for s in v["skills"])
            assert all(m["mod_id"] in mods for m in v["mods"])
    assert by["hbg_pierce"]["variants"][0]["gun"]["name_en"] == "Safi's Snipecannon"
    assert by["hbg_pierce"]["variants"][0]["awakenings_es"]
    assert any(c["name"] == "Chancla de Fresa" for c in data["credits"])
