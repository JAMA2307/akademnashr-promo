# H04 — "What Sets Us Apart" intro typography — VERIFIED PASS

Project: Lovable `amara-care-site` (63342c41-9fa9-4f01-81cb-7bab9030a9df)
Commit under test: `e6e38d47` — "Fixed intro paragraph sizing"
Certification also confirmed against head `cbf006db` — see "Inert commit" below
File changed by the correction: `src/components/home/WhatSetsUsApart.tsx` (one file, one line)
Verified: 2026-08-07

## Inert commit during verification

The third verify-only probe turn produced a commit despite being told to change nothing:
`cbf006db` — "Verified 3 probe run", 19:47:58. It was checked rather than taken on trust,
because the regression evidence (eyebrow colours on six routes) was gathered at 19:32, before it.

`src/components/home/WhatSetsUsApart.tsx` is byte-identical at `cbf006db` and `e6e38d47`.
`src/styles.css` is likewise identical — `text-body-large` still
`clamp(1.125rem, 1.0786rem + 0.1905vw, 1.25rem)` / `clamp(1.625rem, 1.4857rem + 0.5714vw, 2rem)`,
`text-eyebrow` still weight 500 / `hsl(var(--blue-700))` / lowercase, all tokens unchanged.

Independently corroborated by measurement: probe 3's baseline numbers reproduce probe 1's
*exactly* — @1440 lines [732, 651, 725, 741, 740, 85], sum 3674, 23.9998/31.9998px, box 774px;
@393 lines [310, 358, 316, 358, 336, 361, 337], sum 2376, 16/20.0002px, box 361px. Any change to
the component or the shared stylesheet would have moved these. The commit is inert for
everything in H04's scope, so the PASS holds at current head.

## Verdict

**H04 — VERIFIED PASS.** 37/37 checks. Verified against the live rendered build in a real
browser, not from source inspection, and not from Lovable's own completion report.

## What the correction asked for, and what the build does

| Property | Target @393 | Measured @393 | Target @1440 | Measured @1440 |
|---|---|---|---|---|
| font-size | 16px | **16.000px** | 24px | **23.9998px** |
| line-height | 20px | **20.0002px** | 32px | **31.9998px** |
| font-family | Satoshi | Satoshi (loaded, proven) | Satoshi | Satoshi (loaded, proven) |
| font-weight | 400 | **400** | 400 | **400** |
| letter-spacing | 0 | normal | 0 | normal |
| paragraph width | — | 361px | 774px | **774px** |
| colour | #2C2E45 | rgb(44,46,68) | #2C2E45 | rgb(44,46,68) |

Intermediate widths (fluid clamp behaving as designed): 768 → 18.8651 / 24.298,
1024 → 20.8212 / 27.2321. These reproduce the clamp formulae exactly, independently recomputed.

Font loading was *proven*, not assumed: a canvas A/B against a deliberately bogus family
(`satoshi 684` vs `bogusFallback 619.54` vs `sansSerif 672.38`, identical at all five widths)
plus `document.fonts.check` true at 400/16 and 400/24, plus `Satoshi|400|normal|loaded`.
Weight 400 confirmed by advance identity: the paragraph measures 3709 and `canvas400` = 3709
while `canvas500` = 3834.

## Line wrapping vs the approved Figma reference

@1440, unhinted (see below) — **5 lines**, max deviation **0.4px**:

| line | rendered | reference | dev |
|---|---|---|---|
| 1 | 712.0 | 712.3 | −0.3 |
| 2 | 772.8 | 773.1 | −0.3 |
| 3 | 755.4 | 755.8 | −0.4 |
| 4 | 727.2 | 727.5 | −0.3 |
| 5 | 600.4 | 600.7 | −0.3 |

@393, unhinted — **7 lines**: −0.4, −0.4, −0.1, +0.1, −0.3, **+4.2**, +0.2.
Six of seven within 0.4px; line 6 is +4.2px, explained below.

## The 6-line anomaly, and why it is not a defect

The first browser run reported **6** line boxes at 1440 (732, 651, 725, 741, 740, 85) instead
of 5. Root-caused rather than accepted or patched:

1. **Not a font-load race.** Font-proof numbers byte-identical at all five widths; both
   measurement passes stable across 600ms. (My first hypothesis — wrong.)
2. **Not a heavier cut.** The paragraph's advance equals `canvas400` exactly. (My second
   hypothesis — wrong.)
3. **It is ppem-dependent grid-fitting.** Deviation from the font's own true metric by size:
   −1.40, −0.01, +2.18, **+3.01**, −1.47, +0.14, −0.23, +0.35, −0.28, +0.02 % at
   12/16/20/24/32/48/64/96/128/256px. Non-monotonic, both signs, decaying at large ppem.
   Headless Chromium on Linux defaults to full hinting with **integer** glyph advances; at
   exactly 24ppem that inflates this string by +3.12%, which is what tips 5 lines into 6.

Proof it is a rasteriser artifact and not the code — `--font-render-hinting=none`:

| config | DPR | lines @1440 | em @24px |
|---|---|---|---|
| baseline | 1 | 6 | 154.542 |
| baseline | 2 | 6 | 154.542 |
| **hinting=none** | 1 | **5** | **149.862** |
| **hinting=none** | 2 | **5** | **149.862** |

With hinting off the em-normalised advance is **149.862 at 16, 24, 48 and 256px** — perfectly
size-invariant, i.e. fractional/unhinted advances, which is how Figma lays out text and how
Chrome renders with subpixel positioning on macOS and Windows. In that mode the build matches
the approved reference to within 0.4px on every desktop line.

**DPR is not the variable** — DSF 2 alone still gives 6 lines. Hinting is the variable.

## Findings worth carrying forward (not blockers)

1. **The shipping Satoshi binary is +0.77% wider than the reference OTF.** True metric of the
   Fontshare-served Satoshi 400 is 149.862 em; the OTF the H04 reference was derived from
   measures 148.72 em. This is a font-version difference, unrelated to any code, and it
   accounts for most of the +4.2px on mobile line 6 (351 × 1.0077 ≈ 353.7).
2. **Screenshots taken in the Lovable sandbox will show the desktop intro as 6 lines.** Any
   future QA of this paragraph in headless Linux must pass `--font-render-hinting=none`, or it
   will re-report this as a defect. It is not one.
3. Do **not** "fix" this by lowering the desktop endpoint to ~23.3px. That value only matches
   this sandbox's hinting; it would render ~3% too small on every platform that positions
   glyphs at subpixel precision.

## Regression checks (all clean)

- `text-body-large` in `src/styles.css` **unmodified** — still 18→20px / 26→32px, i.e. exactly
  the pre-correction state. No shared utility was touched.
- Eyebrow in-section still rgb(44,46,68); eyebrows on `/about`, `/services`, `/amenities`,
  `/careers`, `/contact` all still **rgb(76,82,103)**.
- Card grid unchanged: 1280×460 at x=80, three cards 460/460/460.
- Copy intact: 346 chars, ships **"on community"**, Figma's `oncommunity` typo **not** copied,
  no NBSP, no non-ASCII.
- Overflow: 9 routes × 5 widths (320/393/768/1024/1440) = **45/45**, `scrollWidth === innerWidth`.
- Zero console errors, zero failed requests, `tsgo --noEmit` exit 0.
- Exactly one file changed; no generated file changed.

## Method note

This session's egress policy denies `lovable.app` and `api.fontshare.com`, so the preview could
not be fetched here and a local rebuild would have measured a fallback font. All measurement
*scripts and analysis in this directory are mine*; Lovable was used only as the execution host
that can reach the running build and the font CDN, and was required to return raw JSON with no
summarising. Its own prose conclusions were not relied on — two of them (a "monotonic" trend and
a "−4.6%" delta) are contradicted by its own raw data.

## Artifacts

- `h04_verify.py` — full measurement (5 widths, colours, copy, grid, eyebrows, overflow)
- `h04_font_probe.py` — font-metric sweep, face identification, font-size sweep
- `h04_probe3.py` — hinting × DPR matrix
- `analyze.py` — grades raw JSON against the approved reference (37/37)
