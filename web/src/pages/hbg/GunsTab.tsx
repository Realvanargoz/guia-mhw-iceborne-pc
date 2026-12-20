import { Fragment, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Icon } from "../../components/Icon";
import { Section } from "../../components/ui";
import { Md, AMMO_GROUPS, Glyph, gunName, groupOf, sectionsOf } from "./util";
import { RECOIL_DEV_LEGEND, RECOIL_NO_DATA, ammoGlyph, deviationEs, recoilKnown, reloadEs, specialEs } from "../../labels";
import { CellBadges } from "./parts";
import type { GunRef, HbgData } from "./types";

const RANK_ORDER = ["sticky3", "pierce3", "spread3", "normal3", "cluster3", "flaming", "water", "thunder", "freeze", "dragon"];

function RankTable({ title, rows }: { title: string; rows: GunRef[] }) {
  return (
    <div className="hbg-rank">
      <h4 className="hbg-h4">{title}</h4>
      {rows.length === 0 ? (
        <p className="muted small">Sin ballestas para esta munición.</p>
      ) : (
        <div className="hbg-scroll">
          <table className="hbg-table">
            <thead>
              <tr>
                <th scope="col">Ballesta</th>
                <th scope="col">Rareza</th>
                <th scope="col">Ataque</th>
                <th scope="col">Cargador, retroceso y recarga</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((g) => (
                <tr key={g.weapon_id}>
                  <th scope="row">
                    <Link className="hbg-gun" to={`/armas/${g.weapon_id}`}>
                      <Icon kind="equip" type="heavy-bowgun" rarity={g.rarity} size="sm" />
                      <span>{gunName(g)}</span>
                    </Link>
                  </th>
                  <td>R{g.rarity}</td>
                  <td>{g.attack}</td>
                  <td>
                    <CellBadges cell={g.ammo} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function GunsTab({ data }: { data: HbgData }) {
  const keys = useMemo(() => {
    const ks = Object.keys(data.ammo_rank);
    return ks.sort((a, b) => RANK_ORDER.indexOf(a) - RANK_ORDER.indexOf(b));
  }, [data]);
  const [ammo, setAmmo] = useState(keys[0] ?? "");
  const rank = data.ammo_rank[ammo];

  // matrix columns: every ammo key present, grouped
  const cols = useMemo(() => {
    const present = new Set<string>();
    for (const g of data.guns) for (const k of Object.keys(g.ammo)) present.add(k);
    const out: { group: string; keys: string[] }[] = [];
    for (const grp of AMMO_GROUPS) {
      const ks = [...present].filter((k) => groupOf(k) === grp.id).sort();
      if (ks.length) out.push({ group: grp.label, keys: ks });
    }
    return out;
  }, [data]);
  const allKeys = cols.flatMap((c) => c.keys);
  const how = sectionsOf(data, "ballestas");

  return (
    <div>
      <Section title="¿Qué ballesta para cada munición?">
        <div className="hbg-gems" role="group" aria-label="Munición">
          {keys.map((k) => (
            <button key={k} type="button" aria-pressed={k === ammo} className={k === ammo ? "hbg-gembtn hbg-gembtn--on" : "hbg-gembtn"} onClick={() => setAmmo(k)}>
              <Glyph name={ammoGlyph(k)} size={20} />
              <span className="hbg-gembtn__t">{data.ammo_labels[k] ?? k}</span>
            </button>
          ))}
        </div>
        {rank && (
          <div className="hbg-rank2">
            <RankTable title="Antes del endgame" rows={rank.pre} />
            <RankTable title="Endgame" rows={rank.end} />
          </div>
        )}
      </Section>

      <Section title="Matriz de munición">
        <p className="muted small">
          Cada celda es el tamaño del cargador. <b>»</b> marca disparo rápido. Pasa el cursor para ver retroceso y recarga.
        </p>
        <p className="muted small">{RECOIL_DEV_LEGEND}</p>
        <div className="hbg-scroll hbg-scroll--matrix" tabIndex={0} role="region" aria-label="Matriz de munición por ballesta">
          <table className="hbg-table hbg-matrix">
            <thead>
              <tr>
                <th scope="col" rowSpan={2} className="hbg-sticky">
                  Ballesta
                </th>
                {cols.map((c) => (
                  <th key={c.group} scope="colgroup" colSpan={c.keys.length} className="hbg-grp">
                    {c.group}
                  </th>
                ))}
                <th scope="col" rowSpan={2}>
                  Desvío
                </th>
                <th scope="col" rowSpan={2}>
                  Especial
                </th>
              </tr>
              <tr>
                {allKeys.map((k) => (
                  <th key={k} scope="col" className="hbg-ammoh" title={data.ammo_labels[k] ?? k}>
                    <Glyph name={ammoGlyph(k)} size={16} />
                    <span className="hbg-ammoh__t">{(data.ammo_labels[k] ?? k).replace(/^[^\d]*/, "") || (data.ammo_labels[k] ?? k)}</span>
                    <span className="sr-only">{data.ammo_labels[k] ?? k}</span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.guns.map((g, i) => (
                <Fragment key={g.weapon_id}>
                  {(i === 0 || data.guns[i - 1].tier !== g.tier) && (
                    <tr className="hbg-tier-row">
                      <th scope="rowgroup" colSpan={allKeys.length + 3}>
                        {g.tier === "end" ? "Endgame" : "Antes del endgame"}
                      </th>
                    </tr>
                  )}
                  <tr>
                    <th scope="row" className="hbg-sticky">
                      <Link className="hbg-gun" to={`/armas/${g.weapon_id}`}>
                        <Icon kind="equip" type="heavy-bowgun" rarity={g.rarity} size="sm" />
                        <span>{gunName(g)}</span>
                      </Link>
                    </th>
                    {allKeys.map((k) => {
                      const c = g.ammo[k];
                      if (!c) return <td key={k} className="hbg-no" aria-label="No disponible">–</td>;
                      const t = `${data.ammo_labels[k] ?? k}: cargador ${c.clip}${c.rapid ? ", disparo rápido" : ""}${recoilKnown(c.recoil) ? `, retroceso ${c.recoil}` : `, retroceso: ${RECOIL_NO_DATA}`}${c.reload ? `, recarga ${reloadEs(c.reload).toLowerCase()}` : ""}`;
                      return (
                        <td key={k} title={t} className={c.rapid ? "hbg-rapid" : undefined}>
                          <span aria-hidden>
                            {c.clip}
                            {c.rapid ? "»" : ""}
                          </span>
                          <span className="sr-only">{t}</span>
                        </td>
                      );
                    })}
                    <td>{g.deviation == null ? "–" : `Desvío: ${deviationEs(g.deviation)}`}</td>
                    <td>{specialEs(g.special) || "–"}</td>
                  </tr>
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      {how.map((s) => (
        <Section key={s.id} title={s.title_es}>
          <Md md={s.body_md_es} />
        </Section>
      ))}
    </div>
  );
}
