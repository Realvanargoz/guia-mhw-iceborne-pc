import { useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import Dialog from "../../components/Dialog";
import { Gem, Stars } from "../../components/book";
import { Icon } from "../../components/Icon";
import { Empty, ReviewNote } from "../../components/ui";
import { ELEMENTS, STATUSES } from "../../labels";
import { useReducedMotion } from "../canteen/anim";
import { AmmoChip, CellBadges, Emblem, GunLink } from "./parts";
import type { Gun, HbgData, HbgMonster } from "./types";
import { archColor, constructorLink, gunName, norm, slotsFor } from "./util";

type Stage = "all" | "base" | "iceborne";

export function MonstersTab({ data, selected, onSelect }: { data: HbgData; selected: number | null; onSelect: (id: number | null) => void }) {
  const [q, setQ] = useState("");
  const [arch, setArch] = useState<Set<string>>(new Set());
  const [stage, setStage] = useState<Stage>("all");
  const [pre, setPre] = useState(false);
  const gridRef = useRef<HTMLUListElement>(null);
  /* al cerrar, si el foco quedó en <body> (diálogo abierto por ?m=), llevarlo a la tarjeta o a la lista */
  const closeSel = () => {
    const id = selected;
    onSelect(null);
    window.setTimeout(() => {
      const ae = document.activeElement;
      if (ae && ae !== document.body) return;
      const card = id != null ? gridRef.current?.querySelector<HTMLElement>(`[data-mid="${id}"]`) : null;
      (card ?? gridRef.current)?.focus();
    }, 50);
  };
  const archById = useMemo(() => new Map(data.archetypes.map((a) => [a.id, a])), [data]);
  const gunById = useMemo(() => new Map(data.guns.map((g) => [g.weapon_id, g])), [data]);
  const counts = useMemo(() => {
    const c = new Map<string, number>();
    for (const m of data.monsters) c.set(m.primary_arch, (c.get(m.primary_arch) ?? 0) + 1);
    return c;
  }, [data]);
  const list = useMemo(() => {
    const nq = norm(q.trim());
    return data.monsters.filter(
      (m) =>
        (!nq || norm(m.name_es).includes(nq) || norm(m.name_en).includes(nq)) &&
        (arch.size === 0 || arch.has(m.primary_arch)) &&
        (stage === "all" || m.stage === stage),
    );
  }, [data, q, arch, stage]);
  const sel = selected != null ? data.monsters.find((m) => m.monster_id === selected) ?? null : null;
  const total = data.monsters.length || 1;
  const toggle = (id: string) =>
    setArch((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });

  return (
    <div className="hbg-mon">
      <div className="hbg-filters" role="search">
        <label className="hbg-search">
          <span className="sr-only">Buscar monstruo</span>
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Buscar monstruo (español o inglés)…" />
        </label>
        <div className="hbg-gems" role="group" aria-label="Filtrar por arquetipo">
          {data.archetypes.map((a) => {
            const on = arch.has(a.id);
            return (
              <button key={a.id} type="button" className={on ? "hbg-gembtn hbg-gembtn--on" : "hbg-gembtn"} aria-pressed={on} onClick={() => toggle(a.id)} style={archColor(a.id)}>
                <Gem active={on} size={18} />
                <Emblem arch={a} size={22} />
                <span className="hbg-gembtn__t">{a.label_es}</span>
                <span className="hbg-gembtn__n">{counts.get(a.id) ?? 0}</span>
              </button>
            );
          })}
        </div>
        <div className="hbg-row">
          <div className="hbg-seg" role="group" aria-label="Etapa">
            {(
              [
                ["all", "Todos"],
                ["base", "Base"],
                ["iceborne", "Iceborne"],
              ] as [Stage, string][]
            ).map(([v, l]) => (
              <button key={v} type="button" aria-pressed={stage === v} className={stage === v ? "hbg-seg__b hbg-seg__b--on" : "hbg-seg__b"} onClick={() => setStage(v)}>
                {l}
              </button>
            ))}
          </div>
          <label className="hbg-toggle">
            <input type="checkbox" checked={pre} onChange={(e) => setPre(e.target.checked)} />
            <span>Solo antes del endgame</span>
          </label>
          <span className="hbg-count" role="status">
            {list.length} de {data.monsters.length} monstruos
          </span>
        </div>
      </div>

      <div className="hbg-dist" role="group" aria-label="Reparto de monstruos por arquetipo (principal)">
        <div className="hbg-dist__bar">
          {data.archetypes.map((a) => {
            const n = counts.get(a.id) ?? 0;
            if (!n) return null;
            return (
              <span key={a.id} className="hbg-dist__seg" style={{ ...archColor(a.id), flexGrow: n }} title={`${a.letter}: ${a.label_es}, ${n} monstruos`} aria-hidden>
                {a.letter} · {n}
              </span>
            );
          })}
        </div>
        <ul className="sr-only">
          {data.archetypes.map((a) => (
            <li key={a.id}>
              {a.letter}, {a.label_es}: {counts.get(a.id) ?? 0} de {total} monstruos
            </li>
          ))}
        </ul>
      </div>

      {list.length === 0 ? (
        <Empty>Ningún monstruo coincide con los filtros.</Empty>
      ) : (
        <ul className="hbg-grid" ref={gridRef} tabIndex={-1}>
          {list.map((m) => (
            <li key={m.monster_id}>
              <MonsterCard m={m} pre={pre} archById={archById} onOpen={() => onSelect(m.monster_id)} />
            </li>
          ))}
        </ul>
      )}

      <Dialog open={!!sel} onClose={closeSel} title={sel ? sel.name_es || sel.name_en : "Monstruo"} className="hbg-dlg">
        {sel && <MonsterDetail m={sel} archById={archById} gunById={gunById} />}
      </Dialog>
    </div>
  );
}

function MonsterCard({ m, pre, archById, onOpen }: { m: HbgMonster; pre: boolean; archById: Map<string, import("./types").Archetype>; onOpen: () => void }) {
  const a = archById.get(m.primary_arch);
  const o = m.options[0];
  return (
    <button type="button" data-mid={m.monster_id} className="hbg-card parchment" style={archColor(m.primary_arch)} onClick={onOpen} aria-haspopup="dialog">
      <span className="hbg-card__head">
        <Icon kind="monster" id={m.monster_id} size="lg" />
        <span className="hbg-card__name">
          <b>{m.name_es || m.name_en}</b>
          {m.name_es && m.name_es !== m.name_en && <small>{m.name_en}</small>}
        </span>
        <Emblem arch={a} size={30} />
      </span>
      {o && (
        <span className="hbg-card__ammo">
          <AmmoChip k={o.ammo} label={o.ammo_label_es} />
          {m.options.length > 1 && <small className="hbg-more">+{m.options.length - 1} opción{m.options.length > 2 ? "es" : ""}</small>}
        </span>
      )}
      {o && (
        <span className="hbg-card__guns">
          {o.gun_pre && (
            <span className="hbg-cg">
              <Icon kind="equip" type="heavy-bowgun" rarity={o.gun_pre.rarity} size="sm" />
              <span>
                <small>Antes del endgame</small>
                {gunName(o.gun_pre)}
              </span>
            </span>
          )}
          {!pre && o.gun_end && (
            <span className="hbg-cg">
              <Icon kind="equip" type="heavy-bowgun" rarity={o.gun_end.rarity} size="sm" />
              <span>
                <small>Endgame</small>
                {gunName(o.gun_end)}
              </span>
            </span>
          )}
        </span>
      )}
      <span className="hbg-card__foot">
        {m.stage === "iceborne" && <span className="badge">Iceborne</span>}
        {m.needs_review && <span className="badge badge--warn">Revisar</span>}
      </span>
    </button>
  );
}

const WEAK_KEYS: [string, string, "element" | "status"][] = [
  ...ELEMENTS.map(([k, l]) => [k, l, "element"] as [string, string, "element" | "status"]),
  ...STATUSES.map(([k, l]) => [k, l, "status"] as [string, string, "element" | "status"]),
];

function MonsterDetail({ m, archById, gunById }: { m: HbgMonster; archById: Map<string, import("./types").Archetype>; gunById: Map<number, Gun> }) {
  const a = archById.get(m.primary_arch);
  const b = m.secondary_arch ? archById.get(m.secondary_arch) : undefined;
  const reduced = useReducedMotion();
  const vid = useRef<HTMLVideoElement>(null);
  const first = m.options[0];
  const slots = slotsFor(first?.gun_pre ?? null, gunById);
  const play = () => {
    if (reduced) return;
    const v = vid.current;
    if (v) {
      v.currentTime = 0;
      void v.play().catch(() => {});
    }
  };
  return (
    <div className="hbg-det">
      <div className="hbg-det__head">
        <Icon kind="monster" id={m.monster_id} size="xl" />
        <div>
          <p className="hbg-det__en">{m.name_es && m.name_es !== m.name_en ? m.name_en : ""}</p>
          <div className="hbg-det__arch">
            <Emblem arch={a} size={30} withLabel />
            {b && (
              <>
                <span className="muted small">y también</span>
                <Emblem arch={b} size={26} withLabel />
              </>
            )}
          </div>
          {m.stage === "iceborne" && <span className="badge">Iceborne</span>}
        </div>
      </div>
      <ReviewNote show={m.needs_review} />

      <h3 className="hbg-h3">Opciones de munición</h3>
      <ul className="hbg-opts">
        {m.options.map((o) => (
          <li key={o.ammo} className="hbg-opt">
            <AmmoChip k={o.ammo} label={o.ammo_label_es} size={20} />
            {o.target_es && <p className="hbg-opt__t">{o.target_es}</p>}
            <div className="hbg-opt__guns">
              {o.gun_pre && (
                <div>
                  <GunLink g={o.gun_pre} tag="Antes del endgame" />
                  <CellBadges cell={o.gun_pre.ammo} />
                </div>
              )}
              {o.gun_end && (
                <div>
                  <GunLink g={o.gun_end} tag="Endgame" />
                  <CellBadges cell={o.gun_end.ammo} />
                </div>
              )}
            </div>
          </li>
        ))}
      </ul>

      {m.weak && (
        <>
          <h3 className="hbg-h3">Debilidades</h3>
          <ul className="hbg-weak">
            {WEAK_KEYS.filter(([k]) => (m.weak?.[k as keyof typeof m.weak] ?? 0) > 0).map(([k, l, t]) => (
              <li key={k}>
                <Icon kind="ui" name={`${t}-${k}`} size="sm" />
                <span>{l}</span>
                <Stars n={m.weak![k as keyof typeof m.weak]} max={3} size={14} />
              </li>
            ))}
          </ul>
        </>
      )}
      {m.shot_part && (
        <p className="hbg-det__p">
          <b>Mejor zona para disparar:</b>{" "}
          {m.shot_part.hitzone_es ? (
            m.shot_part.hitzone_es
          ) : (
            <span className="muted">
              {m.shot_part.hitzone_en} <small>(sin traducción)</small>
            </span>
          )}{" "}
          (valor {m.shot_part.shot}).
        </p>
      )}
      {m.tempered_es && (
        <p className="hbg-det__p">
          <b>Curtidos:</b> {m.tempered_es}
        </p>
      )}
      {m.changes_es && (
        <div className="hbg-fix">
          <b>Corregido respecto a la hoja original</b>
          <p>{m.changes_es}</p>
        </div>
      )}

      <div className="hbg-det__links">
        <Link className="btn btn--ghost" to={`/bestiario/${m.monster_id}`}>
          Ver en el Bestiario
        </Link>
        <Link
          className="btn hbg-seal"
          to={constructorLink({ arch: m.primary_arch, monster: m.monster_id, slots })}
          onMouseEnter={play}
          onFocus={play}
        >
          {!reduced && <video ref={vid} className="hbg-seal__v" src="/ui/hbg/anim/build-seal.webm" muted playsInline preload="none" aria-hidden />}
          <span>Abrir build en el Constructor</span>
        </Link>
      </div>
    </div>
  );
}
