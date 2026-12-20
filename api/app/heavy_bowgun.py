"""Heavy bowgun guide (Iceborne): archetypes, monster table, gun ammo and customisation.

Data: research/heavy_bowgun/*.json -> hbg_* tables + weapon_ammo (catalog.db, read-only at runtime), guides.videos of
slug 'ballesta-pesada'. The full payload is cached in-process, keyed on builds' catalogue data_sig (same signature as the planner caches).
"""
from __future__ import annotations

import copy
import re
import threading
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from .db import all_, one

router = APIRouter(prefix="/api/heavy-bowgun")

GUIDE_SLUG = "ballesta-pesada"
# Endgame guns (tier "end"); also splits ammo_rank. Everything else is "pre".
ENDGAME = re.compile(r"Safi|Kjárr|Taroth|Vor |Fatalis|Alatreon|Archdemon|Lightbreak|Albadash|Chaos Wing|Demonlord")
RANK_KEYS = ("sticky3", "pierce3", "spread3", "normal3", "cluster3", "flaming", "water", "thunder", "freeze", "dragon")
RANK_TOP = 6
MIN_RARITY = 10   # master rank guns

_BASE = {"normal": "Normal", "pierce": "Perforante", "spread": "Abanico", "sticky": "Explosivo", "cluster": "Racimo",
         "poison": "Veneno", "paralysis": "Paralizante", "sleep": "Sueño", "exhaust": "Fatiga",
         "recover": "Recuperación"}
_SINGLE = {"flaming": "Fuego", "water": "Agua", "thunder": "Rayo", "freeze": "Hielo", "dragon": "Dragón",
           "slicing": "Cortante", "wyvern": "Wyvern", "demon": "Demonio", "armor": "Armadura",
           "tranq": "Tranquilizante"}
AMMO_KEYS = ([f"{b}{n}" for b, mx in (("normal", 3), ("pierce", 3), ("spread", 3), ("sticky", 3), ("cluster", 3),
                                       ("recover", 2), ("poison", 2), ("paralysis", 2), ("sleep", 2), ("exhaust", 2))
               for n in range(1, mx + 1)] + list(_SINGLE))
AMMO_LABELS = {**{k: f"{_BASE[k[:-1]]} {k[-1]}" for k in AMMO_KEYS if k[:-1] in _BASE}, **_SINGLE}
ELEMS = ("fire", "water", "thunder", "ice", "dragon", "poison", "sleep", "paralysis", "blast", "stun")

_cache: tuple[str, dict] | None = None
_lock = threading.Lock()


def _tier(name_en: str) -> str:
    return "end" if ENDGAME.search(name_en or "") else "pre"


def _cell(c: dict | None) -> dict | None:
    if not c or not c.get("clip"):
        return None
    return {"clip": c["clip"], "rapid": bool(c.get("rapid")), "recoil": c.get("recoil"), "reload": c.get("reload")}


def _cells(ammo: dict | None) -> dict:
    return {k: x for k, v in (ammo or {}).items() if (x := _cell(v))}


def _gun_ref(g: dict | None, tier: str, key: str, ammo_by_gun: dict, wmap: dict) -> dict | None:
    if not g:
        return None
    w = wmap.get(g["weapon_id"], {})
    row = ammo_by_gun.get(g["weapon_id"])
    return {"weapon_id": g["weapon_id"], "name_es": g.get("name_es") or w.get("name_es"),
            "name_en": g.get("name_en") or w.get("name_en"), "rarity": g.get("rarity") or w.get("rarity"),
            "tier": tier, "ammo": _cell(((row or {}).get("ammo") or {}).get(key))}


def _option(o: dict, ammo_by_gun: dict, wmap: dict) -> dict:
    k = o["ammo"]
    return {"ammo": k, "ammo_label_es": AMMO_LABELS.get(k, k), "target_es": o.get("target_es"),
            "gun_pre": _gun_ref(o.get("gun_pre"), "pre", k, ammo_by_gun, wmap),
            "gun_end": _gun_ref(o.get("gun_end"), "end", k, ammo_by_gun, wmap)}


def _weak(mid: int) -> dict | None:
    w = one("SELECT * FROM monster_weaknesses WHERE monster_id = ? ORDER BY (form = 'normal') DESC NULLS FIRST, id",
            (mid,))
    return {k: w[k] or 0 for k in ELEMS} if w else None


def _shot_part(mid: int) -> dict | None:
    h = one("""SELECT hitzone_es, hitzone_en, shot FROM monster_hitzones WHERE monster_id = ? AND shot IS NOT NULL
               ORDER BY shot DESC, id LIMIT 1""", (mid,))
    return {"hitzone_es": h["hitzone_es"], "hitzone_en": h["hitzone_en"], "shot": h["shot"]} if h else None


def _build() -> dict:
    wrows = all_("""SELECT id, name_es, name_en, rarity, attack, affinity, slot_1, slot_2, slot_3 FROM weapons
                    WHERE weapon_type = 'heavy-bowgun'""")
    wmap = {w["id"]: w for w in wrows}
    ammo_all = {r["weapon_id"]: r for r in all_("SELECT weapon_id, deviation, special, ammo FROM weapon_ammo")
                if r["weapon_id"] in wmap}

    mons_raw = all_("""SELECT hm.*, m.name_es, m.name_en FROM hbg_monsters hm JOIN monsters m ON m.id = hm.monster_id
                       ORDER BY hm.sort_order, hm.monster_id""")
    arch_raw = all_("SELECT * FROM hbg_archetypes ORDER BY letter, sort_order")

    monsters = []
    for m in mons_raw:
        monsters.append({
            "monster_id": m["monster_id"], "name_es": m["name_es"], "name_en": m["name_en"],
            "sort_order": m["sort_order"], "stage": m["stage"], "primary_arch": m["primary_arch"],
            "secondary_arch": m["secondary_arch"], "options": [_option(o, ammo_all, wmap) for o in m["options"]],
            "tempered_es": m["tempered_es"], "changes_es": m["changes_es"], "needs_review": bool(m["needs_review"]),
            "weak": _weak(m["monster_id"]), "shot_part": _shot_part(m["monster_id"])})

    skill_max = {r["id"]: r["max_level"] for r in all_("SELECT id, max_level FROM skills")}
    used: set[int] = set()
    archetypes = []
    for a in arch_raw:
        bonus = one("SELECT id, name_es, name_en FROM armor_set_bonuses WHERE id = ?", (a["set_bonus_id"],)) \
            if a["set_bonus_id"] else None
        guns = [{**g, "tier": _tier(g["name_en"])} for g in a["guns"]]
        used.update(g["weapon_id"] for g in guns)
        variants = []
        for v in a.get("variants") or []:
            vg = v.get("gun") or {}
            if vg.get("weapon_id") is not None:
                used.add(vg["weapon_id"])
                vg = _gun_ref(vg, _tier(vg["name_en"]), a["ammo_keys"][0], ammo_all, wmap)
            variants.append({**v, "gun": vg})
        archetypes.append({
            "id": a["id"], "letter": a["letter"], "label_es": a["label_es"], "style_es": a["style_es"],
            "ammo_keys": a["ammo_keys"], "armor_pre": a["armor_pre"], "armor_end": a["armor_end"], "set_bonus": bonus,
            "skills": [{**s, "max_level": skill_max.get(s["skill_id"])} for s in a["skills"]],
            "mods": a["mods"], "guns": guns, "notes_es": a["notes_es"], "video_ids": a["video_ids"],
            "variants": variants, "needs_review": bool(a["needs_review"]), "sources": a["sources"],
            "monster_ids": [m["monster_id"] for m in monsters if m["primary_arch"] == a["id"]]})
    for m in mons_raw:
        for o in m["options"]:
            used.update(g["weapon_id"] for g in (o.get("gun_pre"), o.get("gun_end")) if g)

    guns = []
    for wid in used & wmap.keys():
        w = wmap[wid]
        row = ammo_all.get(wid) or {}
        guns.append({"weapon_id": wid, "name_es": w["name_es"], "name_en": w["name_en"], "rarity": w["rarity"],
                     "attack": w["attack"], "affinity": w["affinity"],
                     "slots": [s for s in (w["slot_1"], w["slot_2"], w["slot_3"]) if s],
                     "tier": _tier(w["name_en"]), "deviation": row.get("deviation"), "special": row.get("special"),
                     "ammo": _cells(row.get("ammo"))})
    guns.sort(key=lambda g: (g["tier"] != "pre", -(g["attack"] or 0), g["weapon_id"]))

    rank: dict[str, dict] = {k: {"pre": [], "end": []} for k in RANK_KEYS}
    for w in sorted(wrows, key=lambda w: (-(w["attack"] or 0), w["id"])):
        if (w["rarity"] or 0) < MIN_RARITY or w["id"] not in ammo_all:
            continue
        cells = _cells(ammo_all[w["id"]].get("ammo"))
        t = _tier(w["name_en"])
        for k in RANK_KEYS:
            if k in cells:
                rank[k][t].append({"weapon_id": w["id"], "name_es": w["name_es"], "name_en": w["name_en"],
                                   "rarity": w["rarity"], "tier": t, "ammo": cells[k], "attack": w["attack"]})
    for k in RANK_KEYS:
        for t in ("pre", "end"):
            rank[k][t].sort(key=lambda g: (-(g["attack"] or 0), -g["ammo"]["clip"], g["weapon_id"]))
            rank[k][t] = rank[k][t][:RANK_TOP]

    mods = all_("""SELECT id, name_es, name_en, effect_es, limit_es, notes_es, needs_review, sources FROM hbg_mods
                   ORDER BY sort_order, id""")
    for m in mods:
        m["needs_review"] = bool(m["needs_review"])
    sections = all_("""SELECT id, tab, title_es, body_md_es, data, video_ids, needs_review, sources FROM hbg_sections
                       ORDER BY sort_order, id""")
    for s in sections:
        s["needs_review"] = bool(s["needs_review"])
    credits = all_("SELECT name, role_es, video_ids FROM hbg_credits ORDER BY sort_order, name")
    g = one("SELECT videos FROM guides WHERE slug = ?", (GUIDE_SLUG,))
    videos = [{k: v.get(k) for k in ("youtube_id", "title", "channel", "lang", "views", "likes", "published",
                                      "duration_s", "url", "topics", "low_confidence")}
              for v in (g["videos"] if g else [])]
    return {"archetypes": archetypes, "monsters": monsters, "guns": guns, "ammo_rank": rank,
            "ammo_labels": dict(AMMO_LABELS), "mods": mods, "sections": sections, "credits": credits,
            "videos": videos, "guide_slug": GUIDE_SLUG}


def payload() -> dict:
    global _cache
    from . import builds  # local import: builds pulls the whole planner stack
    sig = builds._load()["data_sig"]
    c = _cache
    if c is None or c[0] != sig:
        with _lock:
            c = _cache
            if c is None or c[0] != sig:
                c = _cache = (sig, _build())
    return c[1]


def weapon_ammo(weapon_id: int) -> dict | None:
    """Ammo block for GET /api/weapons/{id}: null for anything that is not a bowgun."""
    r = one("SELECT deviation, special, ammo FROM weapon_ammo WHERE weapon_id = ?", (weapon_id,))
    return {"deviation": r["deviation"], "special": r["special"], "ammo": _cells(r["ammo"])} if r else None


@router.get("")
def heavy_bowgun():
    """Guía de ballesta pesada: arquetipos, monstruos, ballestas, munición, mods y secciones."""
    return payload()


@router.get("/monster/{monster_id}")
def heavy_bowgun_monster(monster_id: Annotated[int, Path(ge=1, le=1_000_000)]):
    data = payload()
    m = next((x for x in data["monsters"] if x["monster_id"] == monster_id), None)
    if m is None:
        raise HTTPException(404, "Ese monstruo no está en la guía de ballesta pesada")
    arch = {a["id"]: {"id": a["id"], "letter": a["letter"], "label_es": a["label_es"]} for a in data["archetypes"]}
    return copy.deepcopy({
        "monster_id": monster_id, "primary": arch.get(m["primary_arch"]),
        "secondary": arch.get(m["secondary_arch"]) if m["secondary_arch"] else None, "options": m["options"],
        "tempered_es": m["tempered_es"], "changes_es": m["changes_es"], "needs_review": m["needs_review"]})
