import asyncio, json
from playwright.async_api import async_playwright

BASE = "http://localhost:8080"

PROBE = r"""
async () => {
  await document.fonts.ready;
  const S = "At Amara Care Center, wellbeing begins with attention to detail. Our newly renovated Haskell, NJ facility offers a calm, welcoming environment where residents receive skilled nursing care tailored to their needs. From the moment you arrive, the focus is on community, consistency, and a sense of reassurance for both residents and their families.";
  const cv = document.createElement('canvas').getContext('2d');
  const SIZES = [12,16,20,24,32,48,64,96,128,256];
  const WGTS  = [400,500,700];

  // A. canvas advance, em-normalised, per weight per size
  const canvas = {};
  for (const w of WGTS) {
    canvas[w] = SIZES.map(s => {
      cv.font = w + ' ' + s + 'px Satoshi, __NOPE__';
      const x = cv.measureText(S).width;
      return {size:s, w:Math.round(x*100)/100, em:Math.round(x/s*1000)/1000};
    });
  }

  // B. DOM advance (nowrap), same grid — catches canvas-vs-layout differences
  const host = document.createElement('div');
  host.style.cssText = 'position:absolute;left:-99999px;top:0;white-space:nowrap;';
  document.body.appendChild(host);
  const dom = {};
  for (const w of WGTS) {
    dom[w] = SIZES.map(s => {
      host.style.font = w + ' ' + s + 'px Satoshi, __NOPE__';
      host.textContent = S;
      const x = host.getBoundingClientRect().width;
      return {size:s, w:Math.round(x*100)/100, em:Math.round(x/s*1000)/1000};
    });
  }
  host.remove();

  // C. which font files were actually fetched
  const fontFiles = performance.getEntriesByType('resource')
      .filter(r => /\.(woff2?|otf|ttf)(\?|$)/i.test(r.name) || /font/i.test(r.initiatorType))
      .map(r => ({name:r.name, size:r.encodedBodySize, type:r.initiatorType}));

  // D. @font-face rules, where the stylesheet is readable
  const rules = [];
  for (const sheet of document.styleSheets) {
    let rs; try { rs = sheet.cssRules; } catch(e) { rules.push({blocked: sheet.href}); continue; }
    for (const r of rs || []) {
      if (r.type === 5) {
        const fam = r.style.getPropertyValue('font-family');
        if (/satoshi/i.test(fam)) rules.push({
          family: fam,
          weight: r.style.getPropertyValue('font-weight'),
          stretch: r.style.getPropertyValue('font-stretch'),
          src: r.style.getPropertyValue('src').slice(0, 400)
        });
      }
    }
  }

  // E. face identification: the real paragraph vs canvas at 400 and 500, same size
  const p  = [...document.querySelectorAll('p')]
      .find(e => e.textContent.trim().startsWith('At Amara Care Center'));
  const cs = getComputedStyle(p);
  const fs = parseFloat(cs.fontSize);
  const ident = {};
  for (const w of WGTS) {
    cv.font = w + ' ' + fs + 'px Satoshi, __NOPE__';
    ident['canvas' + w] = Math.round(cv.measureText(S).width * 10) / 10;
  }
  host.remove();

  // F. size sweep on a faithful 774px clone -> which size yields the 5-line reference wrap
  const box = document.createElement('div');
  box.style.cssText = 'position:absolute;left:-99999px;top:0;width:774px;text-align:center;';
  box.style.fontFamily    = cs.fontFamily;
  box.style.fontWeight    = cs.fontWeight;
  box.style.letterSpacing = cs.letterSpacing;
  box.textContent = S;
  document.body.appendChild(box);
  const sweep = [];
  for (let s = 21.0; s <= 25.001; s = Math.round((s + 0.05) * 100) / 100) {
    box.style.fontSize   = s + 'px';
    box.style.lineHeight = (s * 4 / 3) + 'px';
    const r = document.createRange();
    r.selectNodeContents(box);
    const rects = [...r.getClientRects()].filter(x => x.height > 2 && x.width > 0)
                    .map(x => Math.round(x.width * 10) / 10);
    sweep.push({size: s, lines: rects.length, widths: rects});
  }
  box.remove();

  return {
    paragraph: {fontSize: cs.fontSize, fontWeight: cs.fontWeight,
                fontFamily: cs.fontFamily, letterSpacing: cs.letterSpacing},
    identify: ident,
    canvas: canvas,
    dom: dom,
    fontFiles: fontFiles,
    fontFaceRules: rules,
    sweep5: sweep.filter(x => x.lines === 5),
    sweepCounts: sweep.map(x => [x.size, x.lines])
  };
}
"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True)
        c = await b.new_context(viewport={"width": 1440, "height": 2000})
        pg = await c.new_page()
        await pg.goto(BASE + "/", wait_until="networkidle")
        await pg.wait_for_timeout(1500)
        out = await pg.evaluate(PROBE)
        await b.close()
    print("<<<<<BEGIN_JSON>>>>>")
    print(json.dumps(out, indent=1))
    print("<<<<<END_JSON>>>>>")

asyncio.run(main())
