import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Icon } from "../../components/Icon";
import { Parchment } from "../../components/book";
import { ELink, ReviewNote, Sources } from "../../components/ui";
import { VideoList } from "../../components/YouTube";
import { useReducedMotion } from "../canteen/anim";
import { AmmoChip, Emblem, LevelPips } from "./parts";
import type { Archetype, ArmorRef, HbgData, Variant } from "./types";
import { Glyph, ModName, archColor, constructorLink, gunName, modGlyph, videosFor } from "./util";

const TIER = { 1: "Primarias", 2: "Secundarias", 3: "Terciarias" } as const;

function Armor({ list }: { list: ArmorRef[] }) {
  if (!list.length) return <p className="muted small">Sin piezas indicadas.</p>;
  return (
    <ul className="hbg-armor">
      {list.map((a, i) => (
        <li key={i}>
          {a.armor_id != null ? (
            <ELink type="armor" id={a.armor_id} es={a.name_es} en={a.name_en} />
          ) : a.set_id != null ? (
            <ELink type="armor_set" id={a.set_id} es={a.name_es} en={a.name_en} />
          ) : (
            <b>{a.name_es || a.name_en}</b>
          )}
          {a.note_es && <span className="hbg-armor__n">{a.note_es}</span>}
        </li>
      ))}
    </ul>
  );
}

/** «Retroceso ×1 + Escudo ×3» */
function modLine(list: { mod_id: string; count: number }[], mods: Map<string, string>) {
  return list.map((m) => `${(mods.get(m.mod_id) ?? m.mod_id).replace(/\s*\(traducci[oó]n no oficial\)\s*$/i, "")} ×${m.count}`).join(" + ");
}

function VariantPanel({ a, v, data, mods }: { a: Archetype; v: Variant; data: HbgData; mods: Map<string, string> }) {
  const vids = videosFor(data, [v.video_id]);
  const g = v.gun;
  const base = modLine(a.mods, mods);
  const mine = modLine(v.mods, mods);
  const sameMods = base === mine;
  return (
    <section className="hbg-var" aria-labelledby={`hbg-v-${a.id}-${v.id}`}>
      <header className="hbg-var__head">
        <span className="hbg-var__kicker">Variante endgame · {v.author}</span>
        <h3 id={`hbg-v-${a.id}-${v.id}`} className="hbg-var__t">
          {v.label_es}
        </h3>
      </header>
      <ReviewNote show={v.needs_review} />
      {g.weapon_id != null ? (
        <Link className="hbg-gun hbg-var__gun" to={`/armas/${g.weapon_id}`}>
          <Icon kind="equip" type="heavy-bowgun" rarity={g.rarity} size="sm" />
          <span>
            {gunName(g)} <small className="hbg-gun__tag">Endgame</small>
            {"ammo" in g && g.ammo && <small className="hbg-gun__tag">Cargador {g.ammo.clip}</small>}
          </span>
        </Link>
      ) : (
        <p className="hbg-var__gun"><b>{g.name_en}</b></p>
      )}
      {v.target_es && (
        <p className="hbg-det__p">
          <b>Ejemplo de objetivo:</b> {v.target_es}
        </p>
      )}
      {v.awakenings_es.length > 0 && (
        <>
          <h4 className="hbg-h4">Habilidades despertadas</h4>
          <ul className="hbg-notes">
            {v.awakenings_es.map((x, i) => (
              <li key={i}>{x}</li>
            ))}
          </ul>
        </>
      )}
      <h4 className="hbg-h4">Modificaciones</h4>
      <ul className="hbg-modlist">
        {v.mods.map((m) => (
          <li key={m.mod_id}>
            <Glyph name={modGlyph(m.mod_id)} size={22} />
            <span>
              <b>
                <ModName raw={mods.get(m.mod_id) ?? m.mod_id} /> ×{m.count}
              </b>
              {m.why_es && <small>{m.why_es}</small>}
            </span>
          </li>
        ))}
      </ul>
      {!sameMods && (
        <p className="hbg-var__cmp">
          <b>Comparar con la build base.</b> Base: {base} · Variante: {mine}
        </p>
      )}
      {(v.armor_es || v.set_bonuses.length > 0) && (
        <>
          <h4 className="hbg-h4">Armadura</h4>
          {v.armor_es && <p className="hbg-det__p">{v.armor_es}</p>}
          {v.set_bonuses.length > 0 && (
            <p className="hbg-det__p">
              <b>Bonus de set:</b> {v.set_bonuses.map((b) => b.name_es || b.name_en).join(" · ")}
            </p>
          )}
        </>
      )}
      {v.skills.length > 0 && (
        <>
          <h4 className="hbg-h4">Habilidades</h4>
          <ul className="hbg-var__skills">
            {v.skills.map((s) => (
              <li key={s.name_en} className="hbg-chip" title={s.why_es}>
                {s.skill_id != null ? <ELink type="skill" id={s.skill_id} es={s.name_es} en={s.name_en} icon={false} /> : <span>{s.name_es || s.name_en}</span>}
              </li>
            ))}
          </ul>
          <ul className="hbg-notes hbg-var__why">
            {v.skills.filter((s) => s.why_es).map((s) => (
              <li key={s.name_en}>
                <b>{s.name_es || s.name_en}:</b> {s.why_es}
              </li>
            ))}
          </ul>
        </>
      )}
      {v.tips_es.length > 0 && (
        <>
          <h4 className="hbg-h4">Consejos</h4>
          <ul className="hbg-notes">
            {v.tips_es.map((n, i) => (
              <li key={i}>{n}</li>
            ))}
          </ul>
        </>
      )}
      {vids.length > 0 && <VideoList videos={vids} />}
      <Sources sources={v.sources} />
    </section>
  );
}

function Flash({ glyph }: { glyph: string }) {
  const reduced = useReducedMotion();
  const ref = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const v = ref.current;
    if (!v || reduced || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver(
      (es) => {
        if (es.some((e) => e.isIntersecting)) {
          void v.play().catch(() => {});
          io.disconnect();
        }
      },
      { threshold: 0.6 },
    );
    io.observe(v);
    return () => io.disconnect();
  }, [reduced]);
  return (
    <span className="hbg-flash" aria-hidden>
      <Glyph name={glyph} size={44} />
      {!reduced && <video ref={ref} src="/ui/hbg/anim/muzzle-flash.webm" muted playsInline preload="none" />}
    </span>
  );
}

function Sheet({ a, data, mods, focused, nonce }: { a: Archetype; data: HbgData; mods: Map<string, string>; focused: boolean; nonce: number }) {
  const ref = useRef<HTMLElement>(null);
  const reduced = useReducedMotion();
  useEffect(() => {
    if (focused) ref.current?.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
  }, [focused, reduced, nonce]);
  const monsters = useMemo(() => data.monsters.filter((m) => a.monster_ids.includes(m.monster_id)), [data, a]);
  const vids = videosFor(data, a.video_ids);
  const tiers = ([1, 2, 3] as const).map((t) => ({ t, list: a.skills.filter((s) => s.tier === t) })).filter((x) => x.list.length);
  return (
    <Parchment className={focused ? "hbg-sheet hbg-sheet--focus" : "hbg-sheet"}>
      <article ref={ref} id={`hbg-a-${a.id}`} style={archColor(a.id)} className="hbg-sheet__in" aria-labelledby={`hbg-a-${a.id}-t`}>
        <header className="hbg-sheet__head">
          <Emblem arch={a} size={44} />
          <div>
            <h2 id={`hbg-a-${a.id}-t`} className="hbg-sheet__t">
              {a.letter}. {a.label_es}
            </h2>
            <p className="hbg-sheet__style">{a.style_es}</p>
          </div>
          <Flash glyph={`arch-${a.id.replace("hbg_", "")}`} />
        </header>
        <ReviewNote show={a.needs_review} />
        <div className="hbg-chips" aria-label="Munición">
          {a.ammo_keys.map((k) => (
            <AmmoChip key={k} k={k} label={data.ammo_labels[k] ?? k} />
          ))}
        </div>

        <div className="hbg-sheet__cols">
          <section>
            <h3 className="hbg-h3">Armadura antes del endgame</h3>
            <Armor list={a.armor_pre} />
            <h3 className="hbg-h3">Armadura de endgame</h3>
            <Armor list={a.armor_end} />
            {a.set_bonus && (
              <p className="hbg-det__p">
                <b>Bonus de set:</b> {a.set_bonus.name_es || a.set_bonus.name_en}
              </p>
            )}
          </section>
          <section>
            <h3 className="hbg-h3">Habilidades</h3>
            {tiers.map(({ t, list }) => (
              <div key={t} className="hbg-tier">
                <h4 className="hbg-h4">{TIER[t]}</h4>
                <ul className="hbg-skills">
                  {list.map((s) => (
                    <li key={s.skill_id}>
                      <span className="hbg-skills__n">
                        <ELink type="skill" id={s.skill_id} es={s.name_es} en={s.name_en} icon={false} />
                      </span>
                      <LevelPips level={s.level} max={s.max_level} />
                      <span className="hbg-skills__v">
                        {s.level}/{s.max_level}
                      </span>
                      {s.why_es && <span className="hbg-skills__w">{s.why_es}</span>}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </section>
        </div>

        <h3 className="hbg-h3">Modificaciones</h3>
        <ul className="hbg-modlist">
          {a.mods.map((m) => (
            <li key={m.mod_id}>
              <Glyph name={modGlyph(m.mod_id)} size={22} />
              <span>
                <b>
                  <ModName raw={mods.get(m.mod_id) ?? m.mod_id} /> ×{m.count}
                </b>
                {m.why_es && <small>{m.why_es}</small>}
              </span>
            </li>
          ))}
        </ul>

        {a.guns.length > 0 && (
          <>
            <h3 className="hbg-h3">Ballestas</h3>
            <ul className="hbg-armor">
              {a.guns.map((g) => (
                <li key={g.weapon_id}>
                  <Link className="hbg-gun" to={`/armas/${g.weapon_id}`}>
                    <Icon kind="equip" type="heavy-bowgun" rarity={g.rarity} size="sm" />
                    <span>
                      {gunName(g)} <small className="hbg-gun__tag">{g.tier === "end" ? "Endgame" : "Antes del endgame"}</small>
                    </span>
                  </Link>
                  {g.why_es && <span className="hbg-armor__n">{g.why_es}</span>}
                </li>
              ))}
            </ul>
          </>
        )}

        {a.variants.map((v) => (
          <VariantPanel key={v.id} a={a} v={v} data={data} mods={mods} />
        ))}

        {a.notes_es.length > 0 && (
          <>
            <h3 className="hbg-h3">Notas</h3>
            <ul className="hbg-notes">
              {a.notes_es.map((n, i) => (
                <li key={i}>{n}</li>
              ))}
            </ul>
          </>
        )}

        {monsters.length > 0 && (
          <>
            <h3 className="hbg-h3">Monstruos donde se usa ({monsters.length})</h3>
            <ul className="hbg-monrow">
              {monsters.map((m) => (
                <li key={m.monster_id}>
                  <Link to={`/ballesta-pesada?tab=monstruos&m=${m.monster_id}`} title={m.name_es || m.name_en}>
                    <Icon kind="monster" id={m.monster_id} size="md" alt={m.name_es || m.name_en} />
                  </Link>
                </li>
              ))}
            </ul>
          </>
        )}

        {vids.length > 0 && (
          <>
            <h3 className="hbg-h3">Vídeo</h3>
            <VideoList videos={vids} />
          </>
        )}
        <Sources sources={a.sources} />
        <p>
          <Link className="btn" to={constructorLink({ arch: a.id })}>
            Abrir en el Constructor
          </Link>
        </p>
      </article>
    </Parchment>
  );
}

export function ArchetypesTab({ data, focus }: { data: HbgData; focus: string | null }) {
  const mods = useMemo(() => new Map(data.mods.map((m) => [m.id, m.name_es || m.name_en])), [data]);
  const [nonce, setNonce] = useState(0); // volver a desplazar aunque el arquetipo ya esté seleccionado
  return (
    <div className="hbg-sheets">
      <nav className="hbg-jump" aria-label="Ir a un arquetipo">
        {data.archetypes.map((a) => (
          <Link key={a.id} to={`/ballesta-pesada?tab=arquetipos&a=${a.id}`} replace onClick={() => setNonce((n) => n + 1)} style={archColor(a.id)}>
            <Emblem arch={a} size={22} />
            <span>{a.label_es}</span>
          </Link>
        ))}
      </nav>
      {data.archetypes.map((a) => (
        <Sheet key={a.id} a={a} data={data} mods={mods} focused={focus === a.id} nonce={nonce} />
      ))}
    </div>
  );
}
