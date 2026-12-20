import { useState } from "react";
import { ReviewNote, Section, Sources } from "../../components/ui";
import { VideoList } from "../../components/YouTube";
import type { HbgData } from "./types";
import { Md, sectionsOf, videosFor } from "./util";

export function HandlingTab({ data }: { data: HbgData }) {
  const secs = sectionsOf(data, "manejo");
  const [open, setOpen] = useState<Set<string>>(() => new Set(secs[0] ? [secs[0].id] : []));
  const flip = (id: string) =>
    setOpen((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });
  return (
    <div>
      <div className="hbg-acc">
        {secs.map((s) => {
          const on = open.has(s.id);
          const vids = videosFor(data, s.video_ids);
          return (
            <section key={s.id} className="hbg-acc__item parchment">
              <h2 className="hbg-acc__h">
                <button type="button" aria-expanded={on} aria-controls={`hbg-s-${s.id}`} onClick={() => flip(s.id)}>
                  <span className="hbg-acc__chev" aria-hidden>
                    {on ? "▾" : "▸"}
                  </span>
                  {s.title_es}
                  {s.needs_review && <span className="badge badge--warn">Revisar</span>}
                </button>
              </h2>
              {on && (
                <div id={`hbg-s-${s.id}`} className="hbg-acc__body">
                  <ReviewNote show={s.needs_review} />
                  <Md md={s.body_md_es} />
                  {vids.length > 0 && <VideoList videos={vids} />}
                  <Sources sources={s.sources} />
                </div>
              )}
            </section>
          );
        })}
      </div>

      <Section title="Vídeos">
        {data.videos.length ? <VideoList videos={data.videos} /> : <p className="muted">Sin vídeos todavía.</p>}
      </Section>

      <Section title="Créditos">
        <p className="muted small">Esta guía se apoya en el trabajo de estos creadores. Visita sus canales.</p>
        <ul className="hbg-credits">
          {data.credits.map((c) => (
            <li key={c.name} className="parchment">
              <b>{c.name}</b>
              <span>{c.role_es}</span>
              <span className="hbg-credits__v">
                {videosFor(data, c.video_ids).map((v) => (
                  <a key={v.youtube_id} href={v.url || `https://www.youtube.com/watch?v=${v.youtube_id}`} target="_blank" rel="noreferrer noopener">
                    {v.title}
                  </a>
                ))}
              </span>
            </li>
          ))}
        </ul>
      </Section>
    </div>
  );
}
