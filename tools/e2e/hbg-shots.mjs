// Capturas de la guía de Ballesta pesada para revisión visual (no es un test).
//   node tools/e2e/hbg-shots.mjs http://127.0.0.1:8781 [outDir]
import puppeteer from "puppeteer-core";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const BASE = process.argv.find((a) => a.startsWith("http")) ?? "http://127.0.0.1:8765";
const OUT = process.argv[3] ?? path.join(os.tmpdir(), "mhw-hbg-shots");
const CHROME = process.env.CHROME ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
fs.mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: "new", defaultViewport: { width: 1360, height: 900 },
  userDataDir: fs.mkdtempSync(path.join(os.tmpdir(), "mhw-hbg-")),
});
const page = await browser.newPage();
const errors = [];
page.on("pageerror", (e) => errors.push(`pageerror ${page.url()} ${e.message}`));
page.on("console", (m) => { if (m.type() === "error") errors.push(`console ${page.url()} ${m.text()}`); });
page.on("response", (r) => { if (r.status() >= 400 && r.url().startsWith(BASE)) errors.push(`http${r.status()} ${r.url()}`); });

const shots = [
  ["monstruos", "/ballesta-pesada"],
  ["monstruo-panel", "/ballesta-pesada?tab=monstruos&m=17"],
  ["arquetipos", "/ballesta-pesada?tab=arquetipos"],
  ["ballestas", "/ballesta-pesada?tab=ballestas"],
  ["personalizacion", "/ballesta-pesada?tab=personalizacion"],
  ["manejo", "/ballesta-pesada?tab=manejo"],
  ["bestiario-equipo", "/bestiario/17?tab=equipo"],
  ["arma-municion", "/armas/20105"],
  ["guia", "/guias/ballesta-pesada"],
  ["cantina-videos", "/guias/cooking"],
  ["tabla-armas", "/armas?weapon_type=heavy-bowgun"],
  ["constructor-link", "/constructor?arma=heavy-bowgun&arquetipo=hbg_sticky&rank=MR&monster=17&ranuras=4,2,0"],
];
for (const [name, url] of shots) {
  await page.goto(BASE + url, { waitUntil: "networkidle0" });
  await new Promise((r) => setTimeout(r, 900));
  await page.screenshot({ path: path.join(OUT, `${name}.png`), fullPage: name !== "monstruo-panel" });
  if (name === "bestiario-equipo") {
    const el = await page.$("[class*=hbg], section:has(a[href*='ballesta-pesada'])");
    if (el) await el.screenshot({ path: path.join(OUT, "bestiario-bloque.png") });
  }
}
// Narrow window (drawer layout)
await page.setViewport({ width: 900, height: 900 });
await page.goto(BASE + "/ballesta-pesada", { waitUntil: "networkidle0" });
await page.screenshot({ path: path.join(OUT, "monstruos-900.png") });
await browser.close();
console.log(OUT);
console.log(errors.length ? errors.join("\n") : "sin errores");
