import asyncio, json
from playwright.async_api import async_playwright

BASE = "http://localhost:8080"

PROBE = r"""
async () => {
  await document.fonts.ready;
  const S = "At Amara Care Center, wellbeing begins with attention to detail. Our newly renovated Haskell, NJ facility offers a calm, welcoming environment where residents receive skilled nursing care tailored to their needs. From the moment you arrive, the focus is on community, consistency, and a sense of reassurance for both residents and their families.";
  const cv = document.createElement('canvas').getContext('2d');
  const emAt = (w, s) => { cv.font = w + ' ' + s + 'px Satoshi, __NOPE__';
                           const x = cv.measureText(S).width;
                           return {w: Math.round(x*100)/100, em: Math.round(x/s*1000)/1000}; };

  const p  = [...document.querySelectorAll('p')]
      .find(e => e.textContent.trim().startsWith('At Amara Care Center'));
  const cs = getComputedStyle(p);
  const r  = document.createRange();
  r.selectNodeContents(p);
  const lines = [...r.getClientRects()].filter(x => x.height > 2 && x.width > 0)
                  .map(x => Math.round(x.width*10)/10);

  return {
    dpr: window.devicePixelRatio,
    fontSize: cs.fontSize, lineHeight: cs.lineHeight,
    fontWeight: cs.fontWeight, letterSpacing: cs.letterSpacing,
    boxWidth: Math.round(p.getBoundingClientRect().width*10)/10,
    lineCount: lines.length,
    lines: lines,
    sum: Math.round(lines.reduce((a,b)=>a+b,0)*10)/10,
    canvas400_at16: emAt(400,16), canvas400_at24: emAt(400,24),
    canvas400_at48: emAt(400,48), canvas400_at256: emAt(400,256)
  };
}
"""

CONFIGS = [
    ("baseline_dsf1",        [],                            1),
    ("hintingNone_dsf1",     ["--font-render-hinting=none"], 1),
    ("baseline_dsf2",        [],                            2),
    ("hintingNone_dsf2",     ["--font-render-hinting=none"], 2),
]


async def main():
    out = {}
    async with async_playwright() as pw:
        for name, args, dsf in CONFIGS:
            b = await pw.chromium.launch(headless=True, args=args)
            out[name] = {"launchArgs": args, "deviceScaleFactor": dsf,
                         "browserVersion": b.version}
            for vw in (1440, 393):
                c = await b.new_context(viewport={"width": vw, "height": 2000},
                                        device_scale_factor=dsf)
                pg = await c.new_page()
                await pg.goto(BASE + "/", wait_until="networkidle")
                await pg.wait_for_timeout(1200)
                out[name][str(vw)] = await pg.evaluate(PROBE)
                await c.close()
            await b.close()
    print("<<<<<BEGIN_JSON>>>>>")
    print(json.dumps(out, indent=1))
    print("<<<<<END_JSON>>>>>")

asyncio.run(main())
