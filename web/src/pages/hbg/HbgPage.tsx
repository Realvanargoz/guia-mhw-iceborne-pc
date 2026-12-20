import { useCallback } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useApi } from "../../api";
import { ErrorBox, Loading, TabPanel, Tabs } from "../../components/ui";
import { usePageTitle } from "../../usePageTitle";
import { ArchetypesTab } from "./ArchetypesTab";
import { CustomTab } from "./CustomTab";
import { GunsTab } from "./GunsTab";
import { HandlingTab } from "./HandlingTab";
import { MonstersTab } from "./MonstersTab";
import type { HbgData } from "./types";
import "../../builder.css";
import "../../hbg.css";

const TABS = [
  { id: "monstruos", label: "Por monstruo" },
  { id: "arquetipos", label: "Arquetipos y builds" },
  { id: "ballestas", label: "Ballestas" },
  { id: "personalizacion", label: "Personalización" },
  { id: "manejo", label: "Manejo y vídeos" },
] as const;
type TabId = (typeof TABS)[number]["id"];

export default function HbgPage() {
  usePageTitle("Ballesta pesada");
  const [sp, setSp] = useSearchParams();
  const raw = sp.get("tab");
  const tab: TabId = TABS.find((t) => t.id === raw)?.id ?? "monstruos";
  const { data, error, loading } = useApi<HbgData>("/heavy-bowgun");
  const mRaw = Number(sp.get("m"));
  const selected = Number.isInteger(mRaw) && mRaw > 0 ? mRaw : null;
  const focus = sp.get("a");

  const update = useCallback(
    (fn: (n: URLSearchParams) => void) =>
      setSp(
        (prev) => {
          const n = new URLSearchParams(prev);
          fn(n);
          return n;
        },
        { replace: true },
      ),
    [setSp],
  );
  const go = (v: TabId) =>
    update((n) => {
      n.set("tab", v);
      n.delete("m");
      n.delete("a");
    });
  const onSelect = useCallback(
    (id: number | null) =>
      update((n) => {
        if (id == null) n.delete("m");
        else n.set("m", String(id));
      }),
    [update],
  );

  return (
    <div className="hbg">
      <h1 className="page-title">Ballesta pesada</h1>
      <p className="lead">
        Cinco estilos de juego según la munición: A Explosivos, B Perforante, C Abanico, D Elemental y E Normal. Elige monstruo, estilo o ballesta; la guía
        completa con vídeos está en <Link to="/guias/ballesta-pesada">Guías: Ballesta pesada</Link>.
      </p>
      <Tabs tabs={TABS.map((t) => ({ id: t.id, label: t.label }))} value={tab} onChange={go} idPrefix="hbg" label="Secciones de la guía" />
      {loading && !data && <Loading />}
      {error && <ErrorBox error={error} />}
      {data && (
        <TabPanel prefix="hbg" id={tab}>
          {tab === "monstruos" && <MonstersTab data={data} selected={selected} onSelect={onSelect} />}
          {tab === "arquetipos" && <ArchetypesTab data={data} focus={focus} />}
          {tab === "ballestas" && <GunsTab data={data} />}
          {tab === "personalizacion" && <CustomTab data={data} />}
          {tab === "manejo" && <HandlingTab data={data} />}
        </TabPanel>
      )}
    </div>
  );
}
