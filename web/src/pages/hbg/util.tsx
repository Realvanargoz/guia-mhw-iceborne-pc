import DOMPurify from "dompurify";
import { marked } from "marked";
import { useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { safeHref } from "../../safeUrl";
import type { Archetype, Gun, GunRef, HbgData, HbgVideo, Section } from "./types";

/** Accent-insensitive lowercase for searching. */
export const norm = (s: string | null | undefined) =>
  (s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

export { ARCH_GLYPH, Glyph, archColor, modGlyph } from "./glyph";

/* ---------------------------------------------------------------- ammo groups for the matrix */
export const AMMO_GROUPS: { id: string; label: string; test: (k: string) => boolean }[] = [
  { id: "normal", label: "Normal", test: (k) => k.startsWith("normal") },
  { id: "pierce", label: "Perforante", test: (k) => k.startsWith("pierce") },
  { id: "spread", label: "Abanico", test: (k) => k.startsWith("spread") },
  { id: "sticky", label: "Explosiva", test: (k) => k.startsWith("sticky") },
  { id: "cluster", label: "Racimo", test: (k) => k.startsWith("cluster") },
  { id: "elem", label: "Elemental", test: (k) => ["flaming", "water", "thunder", "freeze", "dragon"].includes(k) },
  { id: "status", label: "Estado", test: (k) => ["poison", "paralysis", "sleep", "exhaust", "tranq"].includes(k) },
  { id: "special", label: "Especial", test: () => true },
];
export const groupOf = (k: string) => AMMO_GROUPS.find((g) => g.test(k))!.id;

/* ---------------------------------------------------------------- misc helpers */
const UNOFFICIAL_RE = /\s*\(traducci[oó]n no oficial\)\s*$/i;
/** Quita el sufijo «(traducción no oficial)» del nombre de una mod y avisa de si lo tenía. */
export function modLabel(raw: string | null | undefined): { name: string; unofficial: boolean } {
  const s = raw ?? "";
  return { name: s.replace(UNOFFICIAL_RE, ""), unofficial: UNOFFICIAL_RE.test(s) };
}
export function UnofficialBadge() {
  return (
    <span className="hbg-b hbg-b--unoff" title="No se ha confirmado un nombre oficial en español; es una traducción propia.">
      Nombre no oficial
    </span>
  );
}
/** Nombre de mod sin el sufijo, con insignia «Nombre no oficial» si procede. */
export function ModName({ raw, badge = true }: { raw: string | null | undefined; badge?: boolean }) {
  const { name, unofficial } = modLabel(raw);
  return (
    <>
      {name}
      {badge && unofficial && (
        <>
          {" "}
          <UnofficialBadge />
        </>
      )}
    </>
  );
}

export const gunName = (g: { name_es: string | null; name_en: string }) => g.name_es || g.name_en;

export { constructorLink } from "./constructorLink";

/** Slots of the gun_pre of a monster option, if the guns list knows them. */
export function slotsFor(ref: GunRef | null, guns: Map<number, Gun>): number[] | null {
  if (!ref) return null;
  return guns.get(ref.weapon_id)?.slots ?? null;
}

export function useArchById(data: HbgData) {
  return useMemo(() => new Map(data.archetypes.map((a) => [a.id, a] as [string, Archetype])), [data]);
}
export function videosFor(data: HbgData, ids: string[] | undefined): HbgVideo[] {
  if (!ids?.length) return [];
  const by = new Map(data.videos.map((v) => [v.youtube_id, v]));
  return ids.map((i) => by.get(i)).filter((v): v is HbgVideo => !!v);
}
export const sectionsOf = (data: HbgData, tab: Section["tab"]) => data.sections.filter((s) => s.tab === tab);

/* ---------------------------------------------------------------- markdown (private DOMPurify instance) */
/** Ruta interna: empieza por «/» pero no por «//» ni «/\\». */
const INTERNAL_RE = /^\/(?![\/\\])/;
let purifier: ReturnType<typeof DOMPurify> | null = null;
function sanitize(html: string): string {
  if (!purifier) {
    purifier = DOMPurify(window);
    purifier.addHook("afterSanitizeAttributes", (node) => {
      if (node instanceof HTMLAnchorElement) {
        const raw = node.getAttribute("href") ?? "";
        const href = safeHref(raw);
        if (href) {
          node.setAttribute("href", href);
          node.setAttribute("target", "_blank");
          node.setAttribute("rel", "noopener noreferrer");
        } else if (!INTERNAL_RE.test(raw)) node.removeAttribute("href");
      }
    });
  }
  return purifier.sanitize(html, {
    FORBID_TAGS: ["style", "form", "input", "button", "iframe", "object", "embed", "svg", "math"],
    FORBID_ATTR: ["style", "srcset"],
  });
}
export function Md({ md }: { md: string | null | undefined }) {
  const nav = useNavigate();
  const html = useMemo(() => (md ? sanitize(marked.parse(md, { async: false }) as string) : ""), [md]);
  if (!html) return null;
  return (
    <div
      className="prose hbg-prose"
      onClick={(e) => {
        const a = (e.target as HTMLElement).closest?.("a");
        const h = a?.getAttribute("href");
        if (a && h && INTERNAL_RE.test(h) && !e.metaKey && !e.ctrlKey && !e.shiftKey && e.button === 0) {
          e.preventDefault();
          nav(h);
        }
      }}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
