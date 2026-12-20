import { useMemo, useState } from "react";
import { ReviewNote, Section, Sources } from "../../components/ui";
import { VideoList as VideoListSafe } from "../../components/YouTube";
import { Md, Glyph, ModName, UnofficialBadge, modGlyph, modLabel, sectionsOf, videosFor } from "./util";
import { Emblem } from "./parts";
import type { HbgData } from "./types";

type Part = "barrel" | "scope" | "shield" | "magazine" | "stock";
const PARTS: { id: Part; label: string; x: number; y: number; mods: string[] }[] = [
  { id: "barrel", label: "Cañón", x: 60, y: 132, mods: ["long_barrel", "power_barrel", "close_range", "long_range", "deviation"] },
  { id: "scope", label: "Mira", x: 356, y: 84, mods: ["scope"] },
  { id: "shield", label: "Escudo", x: 188, y: 176, mods: ["shield"] },
  { id: "magazine", label: "Cargador", x: 430, y: 214, mods: ["reload", "special"] },
  { id: "stock", label: "Culata", x: 622, y: 150, mods: ["recoil"] },
];

export function CustomTab({ data }: { data: HbgData }) {
  const [part, setPart] = useState<Part | null>(null);
  const hot = useMemo(() => new Set(PARTS.find((p) => p.id === part)?.mods ?? []), [part]);
  const secs = sectionsOf(data, "personalizacion");
  const slotsSec = secs.find((s) => s.id === "ranuras");
  const rows: { rarity: string; slots: number }[] = slotsSec?.data?.slots_by_rarity ?? [];
  const modName = useMemo(() => new Map(data.mods.map((m) => [m.id, m.name_es || m.name_en])), [data]);
  const matrixMods = useMemo(() => {
    const ids = new Set<string>();
    for (const a of data.archetypes) for (const m of a.mods) ids.add(m.mod_id);
    return [...ids];
  }, [data]);
  const others = secs.filter((s) => s.id !== "ranuras");
  const vids = data.videos.filter((v) => v.topics?.includes("personalizacion"));

  return (
    <div>
      <Section title="Piezas de la ballesta">
        <p className="muted small">Pulsa una pieza del esquema para resaltar las modificaciones que le afectan.</p>
        <div className="hbg-diagram">
          <img src="/ui/hbg/hbg-diagram.webp" alt="Esquema de una ballesta pesada con cañón, mira, escudo, cargador y culata" width={720} height={300} />
          {PARTS.map((p) => (
            <button
              key={p.id}
              type="button"
              className={part === p.id ? "hbg-hot hbg-hot--on" : "hbg-hot"}
              style={{ left: `${(p.x / 720) * 100}%`, top: `${(p.y / 300) * 100}%` }}
              aria-pressed={part === p.id}
              aria-label={p.label}
              onClick={() => setPart(part === p.id ? null : p.id)}
            >
              <span className="hbg-hot__l">{p.label}</span>
            </button>
          ))}
        </div>
        <div className="hbg-seg hbg-seg--wrap" role="group" aria-label="Pieza">
          {PARTS.map((p) => (
            <button key={p.id} type="button" aria-pressed={part === p.id} className={part === p.id ? "hbg-seg__b hbg-seg__b--on" : "hbg-seg__b"} onClick={() => setPart(part === p.id ? null : p.id)}>
              {p.label}
            </button>
          ))}
        </div>
      </Section>

      <Section title="Modificaciones">
        <ul className="hbg-mods">
          {data.mods.map((m) => (
            <li key={m.id} className={hot.has(m.id) ? "hbg-mod hbg-mod--hot parchment" : "hbg-mod parchment"}>
              <span className="hbg-mod__h">
                <Glyph name={modGlyph(m.id)} size={26} />
                <b>{modLabel(m.name_es || m.name_en).name}</b>
                {modLabel(m.name_es || m.name_en).unofficial && <UnofficialBadge />}
                {hot.has(m.id) && <span className="badge badge--ok">Relacionada</span>}
                {m.needs_review && <span className="badge badge--warn">Revisar</span>}
              </span>
              {m.effect_es && <p>{m.effect_es}</p>}
              {m.limit_es && (
                <p className="muted small">
                  <b>Límite:</b> {m.limit_es}
                </p>
              )}
              {m.notes_es && <p className="muted small">{m.notes_es}</p>}
            </li>
          ))}
        </ul>
      </Section>

      {rows.length > 0 && (
        <Section title="Ranuras por rareza">
          <div className="hbg-scroll">
            <table className="hbg-table">
              <thead>
                <tr>
                  <th scope="col">Rareza</th>
                  <th scope="col">Ranuras de modificación</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.rarity}>
                    <th scope="row">{r.rarity}</th>
                    <td>{r.slots}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {slotsSec?.data?.notes_es && <p className="muted small">{slotsSec.data.notes_es}</p>}
          <Md md={slotsSec?.body_md_es} />
          <ReviewNote show={slotsSec?.needs_review} />
        </Section>
      )}

      <Section title="Modificaciones recomendadas por arquetipo">
        <div className="hbg-scroll" tabIndex={0} role="region" aria-label="Modificaciones por arquetipo">
          <table className="hbg-table hbg-matrix">
            <thead>
              <tr>
                <th scope="col" className="hbg-sticky">
                  Arquetipo
                </th>
                {matrixMods.map((id) => (
                  <th key={id} scope="col" className="hbg-ammoh" title={modLabel(modName.get(id) ?? id).name}>
                    <Glyph name={modGlyph(id)} size={18} />
                    <span className="hbg-ammoh__t">
                      <ModName raw={modName.get(id) ?? id} />
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.archetypes.map((a) => (
                <tr key={a.id}>
                  <th scope="row" className="hbg-sticky">
                    <Emblem arch={a} size={24} withLabel />
                  </th>
                  {matrixMods.map((id) => {
                    const m = a.mods.find((x) => x.mod_id === id);
                    return m ? (
                      <td key={id} title={m.why_es}>
                        <b>×{m.count}</b>
                        <span className="sr-only">
                          {modLabel(modName.get(id)).name}: {m.count}. {m.why_es}
                        </span>
                      </td>
                    ) : (
                      <td key={id} className="hbg-no" aria-label="Ninguna">
                        –
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      {others.map((s) => (
        <Section key={s.id} title={s.title_es}>
          <ReviewNote show={s.needs_review} />
          <Md md={s.body_md_es} />
          {videosFor(data, s.video_ids).length > 0 && <VideoListSafe videos={videosFor(data, s.video_ids)} />}
          <Sources sources={s.sources} />
        </Section>
      ))}

      {vids.length > 0 && (
        <Section title="Vídeos de personalización">
          <VideoListSafe videos={vids} />
        </Section>
      )}
    </div>
  );
}
