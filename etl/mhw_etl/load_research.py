"""Load research seeds (research/<topic>/*.json) produced from Gemini Notebook research.

Each file: {"topic": str, "notebook": str?, "retrieved_at": str?, "entries": [...]}.
Files are validated against research/schemas/<topic>.schema.json before loading.
"""
import jsonschema

from . import config
from .load_base import Ctx
from .util import J, clean, key, norm_lower, read_json

TOPIC_TABLES = {"layered_armor", "achievements", "guides", "habitats", "gathering", "translations",
                "camps", "quest_availability", "festivals", "canteen", "loot", "gathering_rules", "videos",
                "heavy_bowgun"}
# Topics whose `entries` is an object of named lists (not a flat list).
DICT_TOPICS = {"canteen", "loot", "gathering_rules", "heavy_bowgun"}

TRANSLATABLE = {
    "item": ("items", "name_en"), "monster": ("monsters", "name_en"), "location": ("locations", "name_en"),
    "armor": ("armor", "name_en"), "armor_set": ("armor_sets", "name_en"), "weapon": ("weapons", "name_en"),
    "skill": ("skills", "name_en"), "decoration": ("decorations", "name_en"), "charm": ("charms", "name_en"),
    "quest": ("quests", "name_en"), "set_bonus": ("armor_set_bonuses", "name_en"),
}


def _files():
    root = config.RESEARCH_DIR
    if not root.exists():
        return []
    # `schemas` holds the JSON schemas; `builds` (solo-build rules read by the API) and `icons` (icon tables
    # written by mhw_etl.icons) are not seeds, so the loader must not try to validate them.
    skip = {"schemas", "builds", "icons", "save_format", "melder"}
    # Test fixtures that live next to a seed (shared by pytest and tools/canteen-engine-check.mjs).
    # corrections.json (heavy_bowgun) is a research-notes file with its own topic name, not a seed.
    skip_files = {"sim_cases.json", "corrections.json"}
    return sorted(p for p in root.glob("*/*.json") if p.parent.name not in skip and p.name not in skip_files)


def _schemas() -> dict:
    out = {}
    for p in (config.RESEARCH_DIR / "schemas").glob("*.schema.json"):
        out[p.name.removesuffix(".schema.json")] = read_json(p)
    return out


def _resolve(c: Ctx, ref_type: str, name: str | None, context: str):
    lk = {"item": c.items, "monster": c.monsters, "quest": c.quests, "armor": c.armor,
          "armor_set": c.armor_sets, "location": c.locations, "skill": c.skills}.get(ref_type)
    return lk.get(name, context) if lk and name else None


def _related(c: Ctx, related: list, context: str) -> list:
    out = []
    for r in related or []:
        rid = _resolve(c, r.get("type"), r.get("name_en"), context)
        table = TRANSLATABLE.get(r.get("type"), (None,))[0]
        es = _name_es(c.cur, table, rid) if table and rid is not None else None
        out.append({**r, "id": rid, **({"name_es": es} if es and not r.get("name_es") else {})})
    return out


def load_research(c: Ctx) -> dict:
    schemas = _schemas()
    loaded: dict[str, int] = {}
    errors: list[str] = []
    entries_by_topic: dict = {}
    videos_retrieved = None

    for path in _files():
        doc = read_json(path)
        topic = doc.get("topic")
        if topic not in TOPIC_TABLES:
            errors.append(f"{path.name}: unknown topic {topic!r}")
            continue
        schema = schemas.get(topic)
        if schema is None:
            errors.append(f"{path.name}: no schema for topic {topic}")
            continue
        try:
            jsonschema.validate(doc, schema)
        except jsonschema.ValidationError as e:
            errors.append(f"{path.relative_to(config.RESEARCH_DIR)}: {e.message} at {list(e.absolute_path)}")
            continue
        if topic in DICT_TOPICS:
            merged = entries_by_topic.setdefault(topic, {})
            for sec, rows in doc["entries"].items():
                merged.setdefault(sec, []).extend(rows)
        else:
            entries_by_topic.setdefault(topic, []).extend(doc["entries"])
        if topic == "videos":
            videos_retrieved = doc.get("retrieved_at")

    if errors:
        raise SystemExit("Research seed validation failed:\n  " + "\n  ".join(errors))

    cur = c.cur
    # Translations first, so later topics and the search index see Spanish names.
    for e in entries_by_topic.get("translations", []):
        table, col = TRANSLATABLE[e["type"]]
        cur.execute(f"UPDATE {table} SET name_es = ? WHERE norm_lower({col}) = ? AND (name_es IS NULL OR ?)",
                    (e["name_es"], norm_lower(clean(e["name_en"])), bool(e.get("override"))))
        if cur.rowcount == 0:
            c.misses.add(e["type"], e["name_en"], "translation seed (no row or already translated)")
    loaded["translations"] = len(entries_by_topic.get("translations", []))

    for e in entries_by_topic.get("layered_armor", []):
        mats = [{**m, "item_id": _resolve(c, "item", m.get("item_en"), f"layered {e['slug']}")}
                for m in e.get("materials", [])]
        quests = [{**q, "quest_id": c.quests.map.get(key(q.get("name_en")))} for q in e.get("quests", [])]
        c.insert("layered_armor",
                 ["slug", "name_en", "name_es", "category", "owner", "pieces", "unlock_es", "unlock_en", "steps_es",
                  "materials", "quests", "pc_available", "pc_notes_es", "sources", "needs_review"],
                 [(e["slug"], e["name_en"], e.get("name_es"), e["category"], e.get("owner", "hunter"),
                   J(e.get("pieces", [])), e.get("unlock_es"), e.get("unlock_en"), J(e.get("steps_es", [])),
                   J(mats), J(quests), e.get("pc_available"), e.get("pc_notes_es"), J(e["sources"]),
                   bool(e.get("needs_review")))])
    loaded["layered_armor"] = len(entries_by_topic.get("layered_armor", []))

    for i, e in enumerate(entries_by_topic.get("achievements", [])):
        c.insert("achievements",
                 ["slug", "name_en", "name_es", "description_en", "description_es", "category", "hidden", "guide_es",
                  "steps_es", "related", "sort_order", "sources", "needs_review"],
                 [(e["slug"], e["name_en"], e.get("name_es"), e.get("description_en"), e.get("description_es"),
                   e.get("category"), bool(e.get("hidden")), e.get("guide_es"), J(e.get("steps_es", [])),
                   J(_related(c, e.get("related"), f"achievement {e['slug']}")), e.get("sort_order", i + 1),
                   J(e["sources"]), bool(e.get("needs_review")))])
    loaded["achievements"] = len(entries_by_topic.get("achievements", []))

    for e in entries_by_topic.get("festivals", []):
        tickets = [{**t, "item_id": _resolve(c, "item", t["item_en"], f"festival {e['slug']}")}
                   for t in e.get("tickets", [])]
        c.insert("festivals",
                 ["slug", "season", "name_es", "astera_en", "seliana_en", "theme", "sort_order", "summary_es",
                  "tickets", "layered", "known_periods", "sources", "needs_review"],
                 [(e["slug"], e["season"], e["name_es"], e["astera_en"], e["seliana_en"], e["theme"],
                   e.get("sort_order", 0), e.get("summary_es"), J(tickets), J(e.get("layered", [])),
                   J(e.get("known_periods", [])), J(e["sources"]), bool(e.get("needs_review")))])
    loaded["festivals"] = len(entries_by_topic.get("festivals", []))

    # Videos are a topic of their own but belong to guides: group by guide_slug, best-rated first.
    vids: dict[str, list] = {}
    for v in entries_by_topic.get("videos", []):
        vids.setdefault(v["guide_slug"], []).append(
            {**{k: v.get(k) for k in ("youtube_id", "title", "channel", "lang", "views", "likes", "published",
                                      "duration_s", "url")},
             "topics": v.get("topics") or [],
             "low_confidence": bool(v.get("low_confidence")), "retrieved_at": videos_retrieved})
    for lst in vids.values():
        lst.sort(key=lambda x: (x["low_confidence"], -(x["views"] or 0)))
    guide_slugs = {e["slug"] for e in entries_by_topic.get("guides", [])}
    orphan_videos = sum(len(v) for k, v in vids.items() if k not in guide_slugs)

    for e in entries_by_topic.get("guides", []):
        seen = set()
        videos = []
        for v in list(e.get("videos", [])) + vids.get(e["slug"], []):
            if v["youtube_id"] not in seen:
                seen.add(v["youtube_id"])
                videos.append(v)
        c.insert("guides",
                 ["slug", "kind", "title_es", "title_en", "summary_es", "body_md_es", "steps_es", "related", "videos",
                  "sources", "needs_review"],
                 [(e["slug"], e["kind"], e["title_es"], e.get("title_en"), e.get("summary_es"), e.get("body_md_es"),
                   J(e.get("steps_es", [])), J(_related(c, e.get("related"), f"guide {e['slug']}")),
                   J(videos), J(e["sources"]), bool(e.get("needs_review")))])
    loaded["guides"] = len(entries_by_topic.get("guides", []))
    loaded["videos"] = len(entries_by_topic.get("videos", [])) - orphan_videos
    if orphan_videos:
        loaded["videos_without_guide"] = orphan_videos

    # Canteen: ingredients cross-referenced with items by name_en when they exist (silently NULL otherwise).
    can = entries_by_topic.get("canteen", {})
    rows = []
    for i, e in enumerate(can.get("ingredients", [])):
        u = e.get("unlock") or {}
        rows.append((e["id"], e["name_en"], e.get("name_es"), e["category"], e.get("category_es"), e["skill_type"],
                     e.get("skill_type_es"), e.get("description_en"), e.get("description_es"), u.get("type"), J(u),
                     e.get("can_be_fresh"), J(e.get("aliases", [])), c.items.map.get(key(e["name_en"])), i + 1,
                     J(e["sources"]), bool(e.get("needs_review")), J(e.get("review_notes", [])),
                     e.get("unlock_es"), e.get("doc_id")))
    c.insert("canteen_ingredients",
             ["id", "name_en", "name_es", "category", "category_es", "skill_type", "skill_type_es", "description_en",
              "description_es", "unlock_type", "unlock", "can_be_fresh", "aliases", "item_id", "sort_order", "sources",
              "needs_review", "review_notes", "unlock_es", "doc_id"], rows)
    rows = []
    for i, e in enumerate(can.get("skills", [])):
        nd = e.get("numeric_details")
        rows.append((e["id"], e["name_en"], e.get("name_es"), e.get("effect_en"), e.get("effect_es"), e["kind"],
                     e.get("skill_type"), e.get("skill_type_es"), e.get("tier"), e.get("ingredients_required"),
                     e.get("hunter_effect"), e.get("palico_effect"), e.get("duration"), e.get("pool_note"),
                     e.get("note_es"), J(nd) if nd is not None else None, i + 1, J(e["sources"]),
                     bool(e.get("needs_review")), J(e.get("review_notes", [])), e.get("synergy_es")))
    c.insert("canteen_skills",
             ["id", "name_en", "name_es", "effect_en", "effect_es", "kind", "skill_type", "skill_type_es", "tier",
              "ingredients_required", "hunter_effect", "palico_effect", "duration", "pool_note", "note_es",
              "numeric_details", "sort_order", "sources", "needs_review", "review_notes", "synergy_es"], rows)
    rows = [(e["id"], e["topic"], e["title_es"], e["text_es"], i + 1, J(e["sources"]),
             bool(e.get("needs_review")), J(e.get("review_notes", [])))
            for i, e in enumerate(can.get("rules", []))]
    c.insert("canteen_rules", ["id", "topic", "title_es", "text_es", "sort_order", "sources", "needs_review",
                               "review_notes"], rows)
    # Optional in older seeds: a seed without branches or recipes still loads.
    rows = [(b["id"], b.get("name_es"), b["name_en"], b.get("color_name_es"), b.get("color_hex"), b.get("glyph"),
             b["group"], J(b.get("categories", [])), J(b.get("skill_ids", [])), b.get("sort_order", i + 1),
             J(b.get("sources", [])), bool(b.get("needs_review")), J(b.get("review_notes", [])))
            for i, b in enumerate(can.get("branches", []))]
    c.insert("canteen_branches", ["id", "name_es", "name_en", "color_name_es", "color_hex", "glyph", "branch_group",
                                  "categories", "skill_ids", "sort_order", "sources", "needs_review", "review_notes"],
             rows)
    rows = [(r["id"], r["name_es"], r.get("plate_type_es"), J(r.get("composition", [])), r.get("variants_es"),
             J(r.get("target_skill_ids", [])), r.get("needs_daily"), r.get("voucher_es"), r.get("use_es"),
             r.get("sort_order", i + 1), J(r.get("sources", [])), bool(r.get("needs_review")),
             J(r.get("review_notes", [])))
            for i, r in enumerate(can.get("recipes", []))]
    c.insert("canteen_recipes", ["id", "name_es", "plate_type_es", "composition", "variants_es", "target_skill_ids",
                                 "needs_daily", "voucher_es", "use_es", "sort_order", "sources", "needs_review",
                                 "review_notes"], rows)
    loaded["canteen"] = {k: len(v) for k, v in can.items()}

    loaded["heavy_bowgun"] = _load_heavy_bowgun(c, entries_by_topic.get("heavy_bowgun", {}))

    for topic, table in (("loot", "loot_rules"), ("gathering_rules", "gathering_rules")):
        rows = []
        for sec, lst in entries_by_topic.get(topic, {}).items():
            for i, e in enumerate(lst):
                rid = e.get("id") or f"{sec}_{i + 1}"
                rows.append((rid, sec, e.get("name_en"), e.get("name_es"), i + 1, J(e),
                             J(e.get("sources", [])), bool(e.get("needs_review"))))
        c.insert(table, ["id", "section", "name_en", "name_es", "sort_order", "data", "sources", "needs_review"], rows)
        loaded[topic] = len(rows)

    rows = []
    for e in entries_by_topic.get("habitats", []):
        mid = c.monsters.get(e["monster_en"], "habitat seed")
        lid = c.locations.get(e["location_en"], "habitat seed")
        if mid and lid:
            rows.append((mid, lid, e.get("start_area"), e.get("move_area"), e.get("rest_area"), e.get("rank"),
                         e.get("notes_es"), _src(e)))
    c.insert("monster_habitats", ["monster_id", "location_id", "start_area", "move_area", "rest_area", "rank",
                                  "notes_es", "source"], rows)
    loaded["habitats"] = len(rows)

    rows = []
    for e in entries_by_topic.get("gathering", []):
        lid = c.locations.get(e["location_en"], "gathering seed")
        iid = c.items.get(e["item_en"], f"gathering seed {e['location_en']}")
        if lid and iid:
            rows.append((lid, e.get("area"), e.get("rank"), iid, e.get("stack"), e.get("percentage"), e.get("nodes"),
                         e.get("notes_es"), _src(e)))
    c.insert("location_items", ["location_id", "area", "rank", "item_id", "stack", "percentage", "nodes", "notes_es",
                                "source"], rows)
    loaded["gathering"] = len(rows)

    rows = []
    for e in entries_by_topic.get("camps", []):
        lid = c.locations.get(e["location_en"], "camp seed")
        if lid:
            cur.execute("DELETE FROM location_camps WHERE location_id = ? AND area IS ?",
                        (lid, e.get("area")))
            rows.append((lid, e["name_en"], e.get("name_es"), e.get("area"), e.get("unlock_es"), _src(e)))
    c.insert("location_camps", ["location_id", "name_en", "name_es", "area", "unlock_es", "source"], rows)
    loaded["camps"] = len(rows)

    n = 0
    for e in entries_by_topic.get("quest_availability", []):
        cur.execute("UPDATE quests SET pc_available = ?, pc_notes_es = ? WHERE norm_lower(name_en) = ?",
                    (e["pc_available"], e.get("pc_notes_es"), norm_lower(clean(e["quest_en"]))))
        if cur.rowcount == 0:
            c.misses.add("quest", e["quest_en"], "quest_availability seed")
        n += cur.rowcount
    loaded["quest_availability"] = n
    return loaded


def _name_es(cur, table: str, id_) -> str | None:
    if id_ is None:
        return None
    row = cur.execute(f"SELECT name_es FROM {table} WHERE id = ?", (id_,)).fetchone()
    return row[0] if row else None


def _hbg_armor(c: Ctx, pieces: list, ctx: str, unresolved: dict) -> list:
    """armor_pre / armor_end entries: an armor piece by name_en, else an armor set (set_id)."""
    out = []
    cur = c.cur
    for p in pieces or []:
        name = p["name_en"]
        aid = c.armor.map.get(key(name))
        sid = c.armor_sets.map.get(key(name)) if aid is None else None
        if aid is None and sid is None:
            c.misses.add("armor", name, ctx)
            unresolved["armor"].append(name)
        name_es = _name_es(cur, "armor", aid) if aid is not None else _name_es(cur, "armor_sets", sid)
        out.append({"armor_id": aid, "set_id": sid, "name_en": name, "name_es": name_es, "note_es": p.get("note_es")})
    return out


def _load_heavy_bowgun(c: Ctx, seed: dict) -> dict:
    """Heavy Bowgun guide (research/heavy_bowgun/hbg_guide.json). An absent seed loads 0 rows.

    Names that do not resolve are kept as NULL ids and listed in the returned `unresolved` report (monsters and
    guns are the ones the guide cannot work without, so they are called out explicitly).
    """
    cur = c.cur
    unresolved: dict[str, list] = {"armor": [], "skill": [], "weapon": [], "monster": [], "set_bonus": []}
    guns = {key(r[1]): r for r in cur.execute(
        "SELECT id, name_en, name_es, rarity FROM weapons WHERE weapon_type = 'heavy-bowgun'").fetchall()}

    def gun(name: str | None, ctx: str) -> dict | None:
        if not name:
            return None
        row = guns.get(key(name))
        if row is None:
            c.misses.add("weapon", name, ctx)
            unresolved["weapon"].append(name)
            return None
        return {"weapon_id": row[0], "name_en": row[1], "name_es": row[2], "rarity": row[3]}

    def skill(name: str, ctx: str):
        sid = _resolve(c, "skill", name, ctx)
        if sid is None:
            unresolved["skill"].append(name)
        return sid

    mods = seed.get("mods", [])
    mod_ids = {m["id"] for m in mods}

    arch_rows = []
    for i, e in enumerate(seed.get("archetypes", [])):
        ctx = f"hbg archetype {e['id']}"
        sb_name = e.get("set_bonus_en")
        sb_id = c.bonuses.get(sb_name, ctx) if sb_name else None
        if sb_name and sb_id is None:
            unresolved["set_bonus"].append(sb_name)
        skills = []
        for s in e.get("skills", []):
            sid = skill(s["name_en"], ctx)
            skills.append({"skill_id": sid, "name_en": s["name_en"], "name_es": _name_es(cur, "skills", sid),
                           "level": s.get("level"), "tier": s.get("tier"), "why_es": s.get("why_es")})
        for m in e.get("mods", []):
            if m["mod_id"] not in mod_ids:
                c.misses.add("hbg_mod", m["mod_id"], ctx)
        guns_out = []
        for g in e.get("guns", []):
            resolved = gun(g["name_en"], ctx)
            guns_out.append({**(resolved or {"weapon_id": None, "name_en": g["name_en"], "name_es": None}),
                             "tier": g.get("tier"), "why_es": g.get("why_es")})
        notes = e.get("notes_es") or []
        variants = []
        for v in e.get("variants", []):
            vctx = f"{ctx} variant {v['id']}"
            vg = gun(v["gun_en"], vctx)
            vskills = []
            for s in v.get("skills", []):
                sid = skill(s["name_en"], vctx)
                vskills.append({"skill_id": sid, "name_en": s["name_en"], "name_es": _name_es(cur, "skills", sid),
                                "level": s.get("level"), "why_es": s.get("why_es")})
            vbonuses = []
            for bn in v.get("set_bonuses_en", []):
                bid = c.bonuses.get(bn, vctx)
                if bid is None:
                    unresolved["set_bonus"].append(bn)
                vbonuses.append({"id": bid, "name_en": bn, "name_es": _name_es(cur, "armor_set_bonuses", bid)})
            for m in v.get("mods", []):
                if m["mod_id"] not in mod_ids:
                    c.misses.add("hbg_mod", m["mod_id"], vctx)
            variants.append({
                "id": v["id"], "label_es": v["label_es"], "author": v["author"], "video_id": v["video_id"],
                "gun": vg or {"weapon_id": None, "name_en": v["gun_en"], "name_es": None, "rarity": None},
                "awakenings_es": v.get("awakenings_es", []), "mods": v.get("mods", []), "armor_es": v.get("armor_es"),
                "set_bonuses": vbonuses, "skills": vskills, "tips_es": v.get("tips_es", []),
                "target_es": v.get("target_es"), "needs_review": bool(v.get("needs_review")),
                "sources": v.get("sources", [])})
        arch_rows.append((
            e["id"], e["letter"], e["label_es"], e.get("style_es"), J(e.get("ammo_keys", [])),
            J(_hbg_armor(c, e.get("armor_pre"), f"{ctx} armor_pre", unresolved)),
            J(_hbg_armor(c, e.get("armor_end"), f"{ctx} armor_end", unresolved)),
            sb_id, J(skills), J(e.get("mods", [])), J(guns_out), J([notes] if isinstance(notes, str) else notes),
            J(e.get("video_ids", [])), J(variants), bool(e.get("needs_review")), J(e.get("sources", [])), i + 1))
    c.insert("hbg_archetypes", ["id", "letter", "label_es", "style_es", "ammo_keys", "armor_pre", "armor_end",
                                "set_bonus_id", "skills", "mods", "guns", "notes_es", "video_ids", "variants",
                                "needs_review", "sources", "sort_order"], arch_rows)

    mon_rows = []
    for i, e in enumerate(seed.get("monsters", [])):
        ctx = f"hbg monster {e['name_en']}"
        mid = c.monsters.get(e["name_en"], ctx)
        if mid is None:
            unresolved["monster"].append(e["name_en"])
            continue
        options = [{"ammo": o["ammo"], "target_es": o.get("target_es"),
                    "gun_pre": gun(o.get("gun_pre_en"), f"{ctx} gun_pre"),
                    "gun_end": gun(o.get("gun_end_en"), f"{ctx} gun_end")}
                   for o in e.get("options", [])]
        mon_rows.append((mid, e.get("sort", i + 1), e["stage"], e["primary"], e.get("secondary"), J(options),
                         e.get("tempered_es"), e.get("changes_es"), bool(e.get("needs_review")),
                         J(e.get("sources", []))))
    c.insert("hbg_monsters", ["monster_id", "sort_order", "stage", "primary_arch", "secondary_arch", "options",
                              "tempered_es", "changes_es", "needs_review", "sources"], mon_rows)

    c.insert("hbg_mods", ["id", "name_es", "name_en", "effect_es", "limit_es", "notes_es", "needs_review", "sources",
                          "sort_order"],
             [(m["id"], m["name_es"], m.get("name_en"), m.get("effect_es"), m.get("limit_es"), m.get("notes_es"),
               bool(m.get("needs_review")), J(m.get("sources", [])), i + 1) for i, m in enumerate(mods)])

    c.insert("hbg_sections", ["id", "tab", "title_es", "body_md_es", "data", "video_ids", "needs_review", "sources",
                              "sort_order"],
             [(s["id"], s["tab"], s["title_es"], s.get("body_md_es"),
               J(s["data"]) if s.get("data") is not None else None, J(s.get("video_ids", [])),
               bool(s.get("needs_review")), J(s.get("sources", [])), s.get("sort", i + 1))
              for i, s in enumerate(seed.get("sections", []))])

    c.insert("hbg_credits", ["name", "role_es", "video_ids", "sort_order"],
             [(k["name"], k.get("role_es"), J(k.get("video_ids", [])), i + 1)
              for i, k in enumerate(seed.get("credits", []))])

    counts = {"archetypes": len(arch_rows), "monsters": len(mon_rows), "mods": len(mods),
              "sections": len(seed.get("sections", [])), "credits": len(seed.get("credits", []))}
    unres = {k: sorted(set(v)) for k, v in unresolved.items() if v}
    if unres:
        counts["unresolved"] = unres
    return counts


def _src(e: dict) -> str:
    urls = [s.get("url") for s in e.get("sources", []) if s.get("url")]
    return "research: " + (", ".join(urls[:3]) if urls else "gemini-notebook")
