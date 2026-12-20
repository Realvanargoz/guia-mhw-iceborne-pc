"""ETL tests for bowgun ammo (weapon_ammo) and the Heavy Bowgun guide seed (hbg_* tables).

- weapon_ammo: every light/heavy bowgun in `weapons` has one row; ammo JSON has the documented shape.
- hbg_*: run against the catalog (MHW_TEST_CATALOG or build/catalog.db); skipped while the guide tables are empty.
- Seed loader: a tiny seed written to tmp_path is loaded through load_base + load_research on an in-memory DB
  (no files under research/ or data/reports/ are touched).

Run: python -m pytest tests/test_heavy_bowgun_etl.py -q
"""
import json
import os
import shutil
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "etl"))
CATALOG = Path(os.environ.get("MHW_TEST_CATALOG") or ROOT / "build" / "catalog.db")
CLIP_KEYS = {"clip", "rapid", "recoil", "reload"}


def _open(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


def _has_table(con, name: str) -> bool:
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name = ?", (name,)).fetchone() is not None


@pytest.fixture(scope="module")
def db():
    if not CATALOG.is_file():
        pytest.skip("catalog.db missing")
    con = _open(CATALOG)
    if not _has_table(con, "weapon_ammo"):
        con.close()
        pytest.skip("catalog.db predates weapon_ammo")
    yield con
    con.close()


@pytest.fixture(scope="module")
def ammo(db):
    """weapon_id -> {"weapon_type", "name_en", "ammo": dict} for every bowgun with an ammo row."""
    rows = db.execute("""SELECT w.id, w.weapon_type, w.name_en, a.ammo FROM weapon_ammo a
                         JOIN weapons w ON w.id = a.weapon_id""").fetchall()
    return {wid: {"weapon_type": t, "name_en": n, "ammo": json.loads(a)} for wid, t, n, a in rows}


def test_weapon_ammo_covers_every_bowgun(db, ammo):
    bowguns = db.execute("""SELECT id, name_en, weapon_type FROM weapons
                            WHERE weapon_type IN ('light-bowgun', 'heavy-bowgun')""").fetchall()
    assert bowguns, "no bowguns in weapons"
    missing = [(n, t) for wid, n, t in bowguns if wid not in ammo]
    assert missing == []
    heavy_ids = {wid for wid, _, t in bowguns if t == "heavy-bowgun"}
    assert heavy_ids and heavy_ids <= set(ammo)


def test_weapon_ammo_one_row_per_weapon(db):
    dup = db.execute("SELECT weapon_id, count(*) FROM weapon_ammo GROUP BY weapon_id HAVING count(*) > 1").fetchall()
    assert dup == []
    orphan = db.execute("""SELECT count(*) FROM weapon_ammo a LEFT JOIN weapons w ON w.id = a.weapon_id
                           WHERE w.id IS NULL""").fetchone()[0]
    assert orphan == 0


def test_ammo_json_shape(ammo):
    for wid, row in ammo.items():
        assert row["ammo"], f"{row['name_en']} has no ammo with clip > 0"
        for key, spec in row["ammo"].items():
            assert set(spec) == CLIP_KEYS, (row["name_en"], key)
            assert isinstance(spec["clip"], int) and spec["clip"] > 0, (row["name_en"], key)
            assert isinstance(spec["rapid"], bool), (row["name_en"], key)
            assert spec["recoil"] is None or isinstance(spec["recoil"], int), (row["name_en"], key)
            assert spec["reload"] is None or isinstance(spec["reload"], str), (row["name_en"], key)


def test_safi_snipecannon_has_pierce3(db, ammo):
    row = db.execute("SELECT id FROM weapons WHERE name_en = ? AND weapon_type = 'heavy-bowgun'",
                     ("Safi's Snipecannon",)).fetchone()
    assert row is not None
    spec = ammo[row[0]]["ammo"]["pierce3"]
    assert spec["clip"] > 0


def test_rapid_defaults_false_when_column_missing(ammo):
    # sticky1 has no _rapid column in MHWorldData: the loader must store rapid=false, not crash or drop the key.
    rows = [spec for row in ammo.values() for k, spec in row["ammo"].items() if k.startswith("sticky")]
    assert rows and all(spec["rapid"] is False for spec in rows)


def _hbg_count(db, table: str) -> int:
    if not _has_table(db, table):
        return 0
    return db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


@pytest.fixture(scope="module")
def hbg(db):
    if _hbg_count(db, "hbg_monsters") == 0:
        pytest.skip("hbg_monsters empty (no research/heavy_bowgun/hbg_guide.json in this build)")
    return db


def test_hbg_counts(hbg):
    assert _hbg_count(hbg, "hbg_monsters") == 70
    assert _hbg_count(hbg, "hbg_archetypes") == 5


def test_hbg_archetype_skills_resolved(hbg):
    for aid, skills in hbg.execute("SELECT id, skills FROM hbg_archetypes"):
        for s in json.loads(skills):
            assert s["skill_id"] is not None, (aid, s["name_en"])


def test_hbg_primary_archetypes_exist(hbg):
    arch = {r[0] for r in hbg.execute("SELECT id FROM hbg_archetypes")}
    for mid, primary, secondary in hbg.execute("SELECT monster_id, primary_arch, secondary_arch FROM hbg_monsters"):
        assert primary in arch, mid
        assert secondary is None or secondary in arch, mid


def test_hbg_option_guns_have_their_ammo(hbg, ammo):
    for mid, options in hbg.execute("SELECT monster_id, options FROM hbg_monsters"):
        for opt in json.loads(options):
            for slot in ("gun_pre", "gun_end"):
                gun = opt.get(slot)
                if not gun:
                    continue
                spec = ammo[gun["weapon_id"]]["ammo"].get(opt["ammo"])
                assert spec is not None and spec["clip"] > 0, (mid, gun["name_en"], opt["ammo"])


def test_hbg_unresolved_guns_are_null_not_silent(hbg):
    # Every gun reference either carries a weapon_id or is NULL; nothing is stored with a name but no id.
    for mid, options in hbg.execute("SELECT monster_id, options FROM hbg_monsters"):
        for opt in json.loads(options):
            for slot in ("gun_pre", "gun_end"):
                gun = opt.get(slot)
                assert gun is None or gun.get("weapon_id") is not None, (mid, slot)


# ------------------------------------------------------------------ seed loader on a tmp seed

SEED = {
    "topic": "heavy_bowgun", "retrieved_at": "2026-12-20", "notes": "test",
    "entries": {
        "archetypes": [{
            "id": "hbg_pierce", "letter": "B", "label_es": "Perforante", "style_es": "s",
            "ammo_keys": ["pierce3"],
            "armor_pre": [{"name_en": "Leather", "note_es": "set"}, {"name_en": "No Such Armor", "note_es": "x"}],
            "armor_end": [], "set_bonus_en": "Alatreon Divinity",
            "skills": [{"name_en": "Artillery", "level": 5, "tier": 1, "why_es": "w"},
                       {"name_en": "No Such Skill", "level": 1, "tier": 2, "why_es": "w"}],
            "mods": [{"mod_id": "recoil", "count": 1, "why_es": "w"}],
            "guns": [{"name_en": "Safi's Snipecannon", "tier": "pre", "why_es": "w"},
                     {"name_en": "No Such Gun", "tier": "end", "why_es": "w"}],
            "notes_es": ["n"], "video_ids": ["38QwGFRDS44"], "needs_review": True,
            "sources": [{"title": "t", "url": "https://example.com/x"}]}],
        "monsters": [{
            "name_en": "Rathalos", "sort": 1, "stage": "base", "primary": "hbg_pierce", "secondary": None,
            "options": [{"ammo": "pierce3", "target_es": "Cabeza", "gun_pre_en": "Safi's Snipecannon",
                         "gun_end_en": None}],
            "tempered_es": None, "changes_es": None, "needs_review": False, "sources": []},
            {"name_en": "No Such Monster", "sort": 2, "stage": "iceborne", "primary": "hbg_pierce",
             "secondary": None, "options": [], "tempered_es": None, "changes_es": None,
             "needs_review": True, "sources": []}],
        "mods": [{"id": "recoil", "name_es": "Retroceso", "name_en": "Recoil", "effect_es": "e", "limit_es": "l",
                  "notes_es": "n", "needs_review": False, "sources": []}],
        "sections": [{"id": "controles", "tab": "manejo", "title_es": "Controles", "body_md_es": "# x",
                      "data": None, "video_ids": [], "sort": 1, "needs_review": False, "sources": []}],
        "credits": [{"name": "DaRK FaLGu", "role_es": "Guia", "video_ids": ["F0V5UkF5svQ"]}],
    },
}


@pytest.fixture(scope="module")
def seeded(tmp_path_factory):
    """In-memory catalog built from the real base CSVs plus the tiny seed above. Skips if the CSVs are absent."""
    from mhw_etl import config
    from mhw_etl.load_base import load_base
    from mhw_etl.load_research import load_research
    from mhw_etl.util import norm_lower
    import mhw_etl.__main__ as main_mod

    if not (config.MHWORLDDATA_DIR / "weapons" / "weapon_ammo.csv").is_file():
        pytest.skip("MHWorldData raw CSVs not fetched")
    research = tmp_path_factory.mktemp("research")
    shutil.copytree(config.RESEARCH_DIR / "schemas", research / "schemas")
    (research / "heavy_bowgun").mkdir()
    (research / "heavy_bowgun" / "hbg_guide.json").write_text(json.dumps(SEED), encoding="utf-8")
    # The real corrections file is a notes file with its own topic: it must be skipped, not validated.
    (research / "heavy_bowgun" / "corrections.json").write_text(
        json.dumps({"topic": "heavy_bowgun_corrections", "mods": []}), encoding="utf-8")

    old = config.RESEARCH_DIR
    config.RESEARCH_DIR = research
    try:
        conn = sqlite3.connect(":memory:")
        conn.create_function("norm_lower", 1, norm_lower, deterministic=True)
        pre, _ = main_mod.SCHEMA_SQL.read_text(encoding="utf-8").split(main_mod.POST_LOAD_MARK)
        conn.executescript(pre)
        cur = conn.cursor()
        ctx = load_base(cur)
        loaded = load_research(ctx)
        yield conn, loaded
        conn.close()
    finally:
        config.RESEARCH_DIR = old


def test_seed_loader_resolves_names(seeded):
    conn, loaded = seeded
    arch = conn.execute("SELECT label_es, set_bonus_id, armor_pre, skills, guns, video_ids FROM hbg_archetypes").fetchone()
    assert arch[0] == "Perforante"
    assert arch[1] is not None  # Alatreon Divinity
    pre = json.loads(arch[2])
    assert pre[0]["set_id"] is not None and pre[0]["armor_id"] is None  # "Leather" is an armor set
    assert pre[0]["name_es"] == "Cuero"
    assert pre[1]["armor_id"] is None and pre[1]["set_id"] is None  # reported, not a crash
    skills = json.loads(arch[3])
    assert skills[0]["skill_id"] is not None and skills[0]["name_es"] == "Artillería"
    assert skills[1]["skill_id"] is None
    guns = json.loads(arch[4])
    assert guns[0]["weapon_id"] is not None and guns[0]["rarity"] is not None
    assert guns[1]["weapon_id"] is None

    monsters = conn.execute("SELECT monster_id, options FROM hbg_monsters").fetchall()
    assert len(monsters) == 1  # "No Such Monster" is reported, not inserted
    opt = json.loads(monsters[0][1])[0]
    assert opt["gun_pre"]["weapon_id"] is not None and opt["gun_end"] is None
    unresolved = loaded["heavy_bowgun"]["unresolved"]
    assert "No Such Monster" in unresolved["monster"]
    assert "No Such Gun" in unresolved["weapon"]
    assert "No Such Skill" in unresolved["skill"]


def test_seed_loader_counts_and_corrections_skipped(seeded):
    conn, loaded = seeded
    counts = {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("hbg_archetypes", "hbg_monsters", "hbg_mods", "hbg_sections", "hbg_credits")}
    assert counts == {"hbg_archetypes": 1, "hbg_monsters": 1, "hbg_mods": 1, "hbg_sections": 1, "hbg_credits": 1}
    assert loaded["heavy_bowgun"]["archetypes"] == 1
    assert "heavy_bowgun_corrections" not in json.dumps(loaded)


def test_weapon_ammo_loaded_in_seeded_catalog(seeded):
    conn, _ = seeded
    n = conn.execute("SELECT count(*) FROM weapon_ammo").fetchone()[0]
    assert n == 481  # every light (249) and heavy (232) bowgun in the pinned MHWorldData


def test_hbg_variants_resolve(hbg, ammo):
    """Variantes de endgame (vídeo ZJUWbVLNR9A): ballesta con la munición del arquetipo, bonus de set, habilidades y mods válidos."""
    mod_ids = {r[0] for r in hbg.execute("SELECT id FROM hbg_mods")}
    n = 0
    for aid, keys, variants in hbg.execute("SELECT id, ammo_keys, variants FROM hbg_archetypes"):
        for v in json.loads(variants):
            n += 1
            assert v["author"] == "Chancla de Fresa" and v["video_id"] == "ZJUWbVLNR9A", (aid, v["id"])
            g = v["gun"]
            assert g["weapon_id"] is not None, (aid, v["id"])
            spec = ammo[g["weapon_id"]]["ammo"].get(json.loads(keys)[0])
            assert spec is not None and spec["clip"] > 0, (aid, g["name_en"])
            assert v["set_bonuses"] and all(b["id"] is not None and b["name_es"] for b in v["set_bonuses"]), (aid, v["id"])
            assert v["skills"] and all(s["skill_id"] is not None for s in v["skills"]), (aid, v["id"])
            assert v["mods"] and all(m["mod_id"] in mod_ids for m in v["mods"]), (aid, v["id"])
            assert sum(m["count"] for m in v["mods"]) <= 5, (aid, v["id"])
            assert v["needs_review"] is True and v["sources"]
    assert n == 3
