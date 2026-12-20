# design/ - Hunter's Notes UI art

Original decorative UI art (parchment pages, dark wood, engraved gold frames, ribbon, stars, crowns,
gems, festival wax seals) in the spirit of the in-game bestiary. All art is drawn from scratch as
parametric SVG/HTML/CSS/GSAP (`art.mjs`, `anim.mjs`) and rendered with
[HeyGen HyperFrames](https://github.com/heygen-com/hyperframes) (`hyperframes@0.9.52`, Apache-2.0,
GSAP 3.13.0 vendored in `vendor/`). Nothing is copied or traced from Capcom artwork.

## Re-render everything

Requirements: Node >= 22, FFmpeg on PATH (the bundled headless Chrome is downloaded by HyperFrames on first run).

    cd design
    npm install
    npm run render        # node build.mjs -> writes web/public/ui/** and design/out/contact.png

Partial rebuild: `node build.mjs <prefix>` (e.g. `parchment`, `fest-`, `anim`, `contact`).
Stills are rendered as 1-frame RGBA PNG sequences; animations as VP9 WebM with alpha.
Palette constants live in `art.mjs` (`C`). Output is deterministic (seeded noise).

## Assets (web/public/ui/)

| File | Size | Notes |
|---|---|---|
| parchment.webp, parchment-dark.webp, wood.webp | 512x512 | seamless tiles (feTurbulence stitchTiles); wood has two plank seams |
| corner.png | 128x128 | top-left filigree, mirror in CSS |
| divider.png | 640x32 | ornamental rule |
| header-frame.png | 600x64 | 9-slice |
| tab.png, tab-active.png | 360x56 | 9-slice |
| ribbon.png | 48x160 | red bookmark |
| star, star-empty, crown-mini, crown-silver, crown-gold, gem, gem-active (.svg) | 24x24 viewBox | inline-able, ids are file-prefixed (`mhw-*`) |
| fest-spring/summer/autumn/winter/appreciation.png | 160x160 | wax seals |
| anim/page-turn.webm | 480x320, 2.6 s | page flip, alpha |
| anim/crown-shine.webm | 96x96, 2 s | gold glint, alpha |
| anim/fest-seal.webm | 160x160, 2.4 s | stamp + shine, alpha |

### Canteen simulator (web/public/ui/canteen/) - `node build.mjs canteen` (~105 KB total, budget 150 KB)

| File | Size | Notes |
|---|---|---|
| table.webp | 960x600, ~12 KB | top-down dark plank tabletop, warm centre glow + vignette; not a tile (use `background-size: cover`) |
| plate.webp | 440x440, ~22 KB | lossy webp with alpha (png was ~4x larger). Outer radius 206, gold band 186-206, well radius 146 (`PLATE` in art.mjs); keep slots inside the well |
| branch-{courage,resilience,vigor,acumen,artillery,perception,fortune,preparation,trailblazer}.svg | 24x24 viewBox, 0.25-0.9 KB | `fill="currentColor"` single colour; mask ids `mhw-br-<id>-m` (inline each glyph once per page or use `<img>`/CSS mask) |
| anim/fresh-sparkle.webm | 64x64, 1.6 s, ~16 KB | green twinkles in the top-right corner, seamless loop (`loop muted autoplay playsinline`) |
| anim/skill-seal.webm | 128x128, 1.2 s, ~27 KB | gold wax seal stamps in, ring burst, shine; plays once and the last frame holds the seal |
| anim/vapor.webm | 160x220, 2.4 s, ~24 KB | three soft wisps rising from y~196, seamless loop; faint brown under-shadow so it reads on the light plate |

### Heavy bowgun guide (web/public/ui/hbg/) - `node build.mjs hbg` (~59 KB total, budget 150 KB)

All glyphs: 24x24 viewBox, `fill="currentColor"`, single colour, no ids/masks (safe to inline repeatedly). Source: `hbgIcons` in `art.mjs`.

| File | Size | Notes |
|---|---|---|
| arch-{sticky,pierce,spread,elemental,normal}.svg | 24x24, ~0.3-0.5 KB | archetype emblems (charge+burst, bolt through rings, 3-pellet fan, flame drop with bolt cut-out, single round) |
| ammo-{normal,pierce,spread,sticky,cluster,fire,water,thunder,ice,dragon,status,wyvern,slicing}.svg | 24x24, ~0.2-0.6 KB | ammo glyphs; status = vial, dragon = slit eye, wyvern = heart with bolt, slicing = toothed disc |
| mod-{recoil,reload,deviation,close,long,shield,barrel,special,scope}.svg | 24x24, ~0.2-0.6 KB | mod glyphs |
| hbg-diagram.webp | 720x300, ~7 KB | original side-view heavy bowgun, engraved gold line-art, lossy webp with alpha (`HBG_ZONES`/`hbgDiagramSvg` in art.mjs) |
| anim/muzzle-flash.webm | 96x96, 0.8 s, ~14 KB | barrel kick + gold/orange flash, plays once, last frame transparent |
| anim/build-seal.webm | 128x128, 1.2 s, ~28 KB | skill-seal approach with a crosshair emblem (`skillSealSvg(emblem)`), last frame holds |

Diagram hotspot anchors (px in the 720x300 image, centre of each zone; multiply by rendered width/720):

| Zone | x, y | Region |
|---|---|---|
| barrel (left) | 60, 132 | x 26-340, y 116-150 |
| scope (top) | 356, 84 | x 300-412, y 84-108 |
| shield mount (front underside) | 188, 176 | x 146-238, y 156-200 |
| magazine (middle) | 430, 214 | x 388-474, y 192-232 |
| stock (right) | 622, 150 | x 536-712, y 94-218 |

## 9-slice insets (CSS `border-image`)

- header-frame.png: slice `24 48` -> `border-image: url(header-frame.png) 24 48 fill / 24px 48px stretch;` (design height 64 px; the 16 px middle band stretches if taller).
- tab.png / tab-active.png: slice `20` -> `border-image: url(tab.png) 20 fill / 20px stretch;` (bottom edge is open so the active tab merges with the page).

## Licenses

HyperFrames: Apache-2.0. GSAP 3.13.0 (standard no-charge license, gsap.com/standard-license). Artwork in this
folder and web/public/ui: original, produced for this project.

## Nota sobre GSAP

GSAP no se incluye en el repositorio (licencia propia de GreenSock): instálalo con npm o descárgalo en `design/vendor/` para regenerar el arte.
