import asyncio, json
from playwright.async_api import async_playwright

BASE = "http://localhost:8080"

PROBE = r"""
async () => {
  const cv = document.createElement('canvas').getContext('2d');
  const S = "At Amara Care Center, wellbeing begins with attention to detail.";
  const meas = (f) => { cv.font = f; return Math.round(cv.measureText(S).width*100)/100; };

  // force the faces we care about, then settle
  try { await document.fonts.load('400 24px Satoshi'); } catch(e) {}
  try { await document.fonts.load('400 16px Satoshi'); } catch(e) {}
  await document.fonts.ready;

  const faces = [...document.fonts].map(f => f.family+'|'+f.weight+'|'+f.style+'|'+f.status);
  const wSat   = meas('400 24px Satoshi, __NOPE__');
  const wBogus = meas('400 24px __NOPE__');
  const wSans  = meas('400 24px sans-serif');

  const p = [...document.querySelectorAll('p')]
      .find(e => e.textContent.trim().startsWith('At Amara Care Center'));
  if (!p) return {error: 'intro paragraph NOT FOUND'};

  const cs  = getComputedStyle(p);
  const sec = p.closest('section');
  const eb  = sec ? [...sec.querySelectorAll('p,span,div,h1,h2,h3')]
        .find(e => e.children.length === 0 &&
                   e.textContent.trim().toLowerCase() === 'what sets us apart') : null;

  const lineRects = () => {
    const r = document.createRange();
    r.selectNodeContents(p);
    return [...r.getClientRects()]
      .filter(x => x.height > 2 && x.width > 0)
      .map(x => ({w:Math.round(x.width*10)/10, x:Math.round(x.x*10)/10,
                  y:Math.round(x.y*10)/10, h:Math.round(x.height*10)/10}));
  };

  const pass1 = lineRects();
  await new Promise(r => setTimeout(r, 600));
  const pass2 = lineRects();

  const pr   = p.getBoundingClientRect();
  const txt  = p.textContent;
  const norm = txt.trim().replace(/\s+/g, ' ');

  cv.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
  const oneLine = Math.round(cv.measureText(norm).width*10)/10;
  cv.font = cs.fontWeight + ' ' + cs.fontSize + ' Satoshi, __NOPE__';
  const oneLineSat = Math.round(cv.measureText(norm).width*10)/10;

  const grid = sec ? sec.querySelector('.grid') : null;
  const gr   = grid ? grid.getBoundingClientRect() : null;

  return {
    fontProof: {
      satoshi: wSat, bogusFallback: wBogus, sansSerif: wSans,
      satoshiIsDistinct: wSat !== wBogus,
      check400_24: document.fonts.check('400 24px Satoshi'),
      check400_16: document.fonts.check('400 16px Satoshi'),
      faces: faces
    },
    computed: {
      fontFamily: cs.fontFamily, fontWeight: cs.fontWeight, fontSize: cs.fontSize,
      lineHeight: cs.lineHeight, letterSpacing: cs.letterSpacing,
      wordSpacing: cs.wordSpacing, textAlign: cs.textAlign, color: cs.color,
      maxWidth: cs.maxWidth, fontStretch: cs.fontStretch,
      fontSynthesis: cs.fontSynthesis, textRendering: cs.textRendering
    },
    box: {width: Math.round(pr.width*10)/10, height: Math.round(pr.height*10)/10,
          x: Math.round(pr.x*10)/10, clientWidth: p.clientWidth},
    lineCountPass1: pass1.length,
    lineCountPass2: pass2.length,
    linesPass1: pass1,
    linesPass2: pass2,
    sumPass1: Math.round(pass1.reduce((a,b)=>a+b.w,0)*10)/10,
    sumPass2: Math.round(pass2.reduce((a,b)=>a+b.w,0)*10)/10,
    stable: JSON.stringify(pass1) === JSON.stringify(pass2),
    singleLineAdvanceComputedFont: oneLine,
    singleLineAdvanceSatoshi: oneLineSat,
    text: norm,
    textLen: norm.length,
    hasNbsp: /\u00a0/.test(txt),
    oddCharCodes: [...new Set([...norm].filter(ch => ch.charCodeAt(0) > 126)
                                        .map(ch => ch.charCodeAt(0)))],
    hasOncommunityTypo: /oncommunity/.test(txt),
    hasOnCommunityCorrect: /on community/.test(txt),
    eyebrow: eb ? {text: eb.textContent.trim(), color: getComputedStyle(eb).color,
                   fontSize: getComputedStyle(eb).fontSize,
                   lineHeight: getComputedStyle(eb).lineHeight,
                   letterSpacing: getComputedStyle(eb).letterSpacing,
                   textTransform: getComputedStyle(eb).textTransform} : null,
    grid: gr ? {w: Math.round(gr.width), h: Math.round(gr.height), x: Math.round(gr.x),
                cards: [...grid.children].map(c => Math.round(c.getBoundingClientRect().height))} : null
  };
}
"""

EYEBROW_PROBE = r"""
async () => {
  await document.fonts.ready;
  const e = [...document.querySelectorAll('p,span,div')]
      .find(x => x.children.length === 0 && x.className &&
                 String(x.className).includes('text-eyebrow'));
  return e ? {text: e.textContent.trim(), color: getComputedStyle(e).color,
              fontSize: getComputedStyle(e).fontSize} : null;
}
"""

ROUTES = ["/", "/about", "/services", "/amenities", "/careers", "/contact",
          "/privacy-policy", "/terms-of-use", "/this-route-does-not-exist-xyz"]
WIDTHS = [320, 393, 768, 1024, 1440]


async def main():
    out = {}
    errs, bad = [], []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True)

        # --- A. intro paragraph measurement at each width ---
        out["intro"] = {}
        for w in WIDTHS:
            c = await b.new_context(viewport={"width": w, "height": 2000},
                                    device_scale_factor=1)
            pg = await c.new_page()
            await pg.goto(BASE + "/", wait_until="networkidle")
            await pg.wait_for_timeout(1200)
            out["intro"][str(w)] = await pg.evaluate(PROBE)
            await c.close()

        # --- B. eyebrow colour on the other routes ---
        eb = {}
        c = await b.new_context(viewport={"width": 1440, "height": 1200})
        pg = await c.new_page()
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        pg.on("response", lambda r: bad.append(str(r.status) + " " + r.url) if r.status >= 400 else None)
        for r_ in ["/about", "/services", "/amenities", "/careers", "/contact"]:
            await pg.goto(BASE + r_, wait_until="networkidle")
            await pg.wait_for_timeout(400)
            eb[r_] = await pg.evaluate(EYEBROW_PROBE)
        out["eyebrows_other_routes"] = eb
        await c.close()

        # --- C. overflow regression ---
        fails = []
        for r_ in ROUTES:
            for w in WIDTHS:
                c = await b.new_context(viewport={"width": w, "height": 900})
                pg = await c.new_page()
                pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
                pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
                pg.on("response", lambda r: bad.append(str(r.status) + " " + r.url) if r.status >= 400 else None)
                await pg.goto(BASE + r_, wait_until="networkidle")
                d = await pg.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
                if d[0] != d[1]:
                    fails.append({"route": r_, "width": w, "scrollWidth": d[0], "innerWidth": d[1]})
                await c.close()
        out["overflow_failures"] = fails
        out["overflow_checks_run"] = len(ROUTES) * len(WIDTHS)
        out["console_errors"] = errs[:20]
        out["failed_requests"] = bad[:20]
        await b.close()

    print("<<<<<BEGIN_JSON>>>>>")
    print(json.dumps(out, indent=1))
    print("<<<<<END_JSON>>>>>")

asyncio.run(main())
