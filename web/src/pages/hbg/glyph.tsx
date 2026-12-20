import type { CSSProperties } from "react";

/* Piezas visuales ligeras (sin DOMPurify/marked) compartidas por la guía y el Bestiario. */
export const ARCH_GLYPH: Record<string, string> = {
  hbg_sticky: "arch-sticky",
  hbg_pierce: "arch-pierce",
  hbg_spread: "arch-spread",
  hbg_elemental: "arch-elemental",
  hbg_normal: "arch-normal",
};
export function modGlyph(id: string): string {
  const m: Record<string, string> = {
    recoil: "mod-recoil",
    reload: "mod-reload",
    deviation: "mod-deviation",
    close_range: "mod-close",
    long_range: "mod-long",
    shield: "mod-shield",
    long_barrel: "mod-barrel",
    power_barrel: "mod-barrel",
    special: "mod-special",
    scope: "mod-scope",
  };
  return m[id] ?? "mod-special";
}

/** SVG drawn as a CSS mask filled with currentColor. `name` es un nombre de /ui/hbg/ o una ruta completa (labels.ammoGlyph). Decorative. */
export function Glyph({ name, size = 18, className = "" }: { name: string; size?: number; className?: string }) {
  const url = name.startsWith("/") ? name : `/ui/hbg/${name}.svg`;
  const style = { "--gs": `${size}px`, "--glyph": `url(${url})` } as CSSProperties;
  return <span className={`hbg-glyph ${className}`.trim()} style={style} aria-hidden />;
}

export function archColor(id: string): CSSProperties {
  return { "--ac": `var(--hbg-${id.replace("hbg_", "")})` } as CSSProperties;
}
