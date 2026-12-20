export function constructorLink(opts: { arch: string; monster?: number; slots?: number[] | null }) {
  const p = new URLSearchParams({ arma: "heavy-bowgun", arquetipo: opts.arch, rank: "MR" });
  if (opts.monster != null) p.set("monster", String(opts.monster));
  if (opts.slots?.length) p.set("ranuras", opts.slots.join(","));
  return `/constructor?${p.toString().replace(/%2C/g, ",")}`;
}

