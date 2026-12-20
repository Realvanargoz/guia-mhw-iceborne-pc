import { Link } from "react-router-dom";
import { Icon } from "../../components/Icon";
import type { AmmoCell, Archetype, GunRef } from "./types";
import { RECOIL_NO_DATA, ammoGlyph, recoilKnown, reloadEs } from "../../labels";
import { ARCH_GLYPH, Glyph, archColor } from "./glyph";
import { gunName } from "./util";

/** Archetype emblem: coloured disc with the arch glyph plus the letter A–E (never colour alone). */
export function Emblem({ arch, size = 28, withLabel = false }: { arch: Archetype | undefined; size?: number; withLabel?: boolean }) {
  if (!arch) return null;
  return (
    <span className="hbg-emb" style={archColor(arch.id)}>
      <span className="hbg-emb__disc" style={{ width: size, height: size }}>
        <Glyph name={ARCH_GLYPH[arch.id] ?? "arch-normal"} size={Math.round(size * 0.62)} />
      </span>
      <b className="hbg-emb__l" aria-hidden>{arch.letter}</b>
      <span className={withLabel ? "hbg-emb__t" : "sr-only"}>
        {withLabel ? "" : "Arquetipo "}
        {withLabel ? `${arch.label_es}` : `${arch.letter}: ${arch.label_es}`}
      </span>
    </span>
  );
}

export function AmmoChip({ k, label, size = 16 }: { k: string; label: string; size?: number }) {
  return (
    <span className="hbg-chip">
      <Glyph name={ammoGlyph(k)} size={size} />
      <span>{label}</span>
    </span>
  );
}

export function CellBadges({ cell }: { cell: AmmoCell | null | undefined }) {
  if (!cell) return null;
  return (
    <span className="hbg-cell">
      <span className="hbg-b" title="Cargador">Cargador {cell.clip}</span>
      {cell.rapid && <span className="hbg-b hbg-b--rapid" title="Disparo rápido">Rápido</span>}
      {recoilKnown(cell.recoil) ? (
        <span className="hbg-b" title="Retroceso (mayor = más retroceso)">Retr. {cell.recoil}</span>
      ) : (
        <span className="hbg-b" title={RECOIL_NO_DATA}>
          Retr. <span aria-hidden>—</span>
          <span className="sr-only">{RECOIL_NO_DATA}</span>
        </span>
      )}
      {cell.reload && <span className="hbg-b" title="Velocidad de recarga">Rec. {reloadEs(cell.reload).toLowerCase()}</span>}
    </span>
  );
}

export function GunLink({ g, tag }: { g: GunRef; tag?: string }) {
  return (
    <Link className="hbg-gun" to={`/armas/${g.weapon_id}`}>
      <Icon kind="equip" type="heavy-bowgun" rarity={g.rarity} size="sm" />
      <span>
        {tag && <small className="hbg-gun__tag">{tag}</small>}
        {gunName(g)}
      </span>
    </Link>
  );
}

export function LevelPips({ level, max }: { level: number; max: number }) {
  return (
    <span className="bv-lv" role="img" aria-label={`Nivel ${level} de ${max}`}>
      {Array.from({ length: Math.max(max, 1) }, (_, i) => (
        <i key={i} className={i < level ? "on" : ""} />
      ))}
    </span>
  );
}
