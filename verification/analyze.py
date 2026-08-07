#!/usr/bin/env python3
"""Grade the raw H04 verification JSON against the approved Figma reference.

Reference (as restated and approved by the user in the H04 second-turn brief):
  family        Satoshi
  weight        400
  letter-spacing 0
  container     max-width 774px
  1440: font-size 24px, line-height 32px, 5 lines
        Figma line widths 712, 772, 755, 719, 599
        our line 4 expected ~+8px (Figma has the "oncommunity" typo, we ship "on community")
        => our expected 712, 773, 756, 727, 601
  393:  font-size 16px, line-height 20px, 7 lines
        expected 314, 358, 315, 359, 333, 351, 338
"""
import json, sys

TOL_SIZE = 0.05      # px, on font-size / line-height
TOL_LINE = 8.0       # px, per line box vs simulation

REF = {
    "1440": {"fs": 24.0, "lh": 32.0, "lines": [712, 773, 756, 727, 601]},
    "393":  {"fs": 16.0, "lh": 20.0, "lines": [314, 358, 315, 359, 333, 351, 338]},
}

def num(s):
    return float(str(s).replace("px", "").strip())

def main(path):
    d = json.load(open(path))
    intro = d["intro"]
    results = []
    def check(name, ok, detail):
        results.append((ok, name, detail))

    for w in ("393", "1440"):
        if w not in intro:
            check(f"@{w} present", False, "missing from output"); continue
        m = intro[w]
        if m.get("error"):
            check(f"@{w} element found", False, m["error"]); continue
        c, fp, ref = m["computed"], m["fontProof"], REF[w]

        # --- font identity ---
        check(f"@{w} font-family declares Satoshi",
              "satoshi" in c["fontFamily"].lower(), c["fontFamily"])
        check(f"@{w} Satoshi ACTUALLY loaded (canvas A/B)",
              bool(fp["satoshiIsDistinct"]),
              f"satoshi={fp['satoshi']} bogus={fp['bogusFallback']} sans={fp['sansSerif']}")
        check(f"@{w} document.fonts.check 400",
              bool(fp["check400_24"]) and bool(fp["check400_16"]),
              f"24px={fp['check400_24']} 16px={fp['check400_16']}")

        # --- typography ---
        check(f"@{w} font-weight 400", num(c["fontWeight"]) == 400, c["fontWeight"])
        check(f"@{w} font-size {ref['fs']}px",
              abs(num(c["fontSize"]) - ref["fs"]) <= TOL_SIZE, c["fontSize"])
        check(f"@{w} line-height {ref['lh']}px",
              abs(num(c["lineHeight"]) - ref["lh"]) <= TOL_SIZE, c["lineHeight"])
        ls = c["letterSpacing"]
        check(f"@{w} letter-spacing 0",
              ls in ("normal", "0px") or abs(num(ls)) < 0.01, ls)

        # --- container ---
        exp_w = 774.0 if w == "1440" else None
        if exp_w:
            check(f"@{w} paragraph width 774px",
                  abs(m["box"]["width"] - exp_w) <= 0.5, m["box"]["width"])
        check(f"@{w} max-width token 774px", c["maxWidth"] == "774px", c["maxWidth"])

        # --- measurement stability (font race detector) ---
        check(f"@{w} line boxes stable across 600ms",
              bool(m["stable"]),
              f"pass1={m['lineCountPass1']}x sum {m['sumPass1']} / "
              f"pass2={m['lineCountPass2']}x sum {m['sumPass2']}")

        # --- wrapping ---
        got = [l["w"] for l in m["linesPass2"]]
        check(f"@{w} line count {len(ref['lines'])}",
              len(got) == len(ref["lines"]), f"got {len(got)}: {got}")
        if len(got) == len(ref["lines"]):
            devs = [round(g - e, 1) for g, e in zip(got, ref["lines"])]
            check(f"@{w} per-line widths within {TOL_LINE}px",
                  all(abs(x) <= TOL_LINE for x in devs),
                  f"got {got} vs ref {ref['lines']} dev {devs}")

        # --- em-normalised cross-check between the two endpoints ---
        m["_em"] = round(m["sumPass2"] / num(c["fontSize"]), 2)

        # --- copy integrity ---
        check(f"@{w} ships 'on community' (not Figma typo)",
              bool(m["hasOnCommunityCorrect"]) and not m["hasOncommunityTypo"],
              f"correct={m['hasOnCommunityCorrect']} typo={m['hasOncommunityTypo']}")
        check(f"@{w} no NBSP / exotic chars",
              not m["hasNbsp"] and not m["oddCharCodes"],
              f"nbsp={m['hasNbsp']} odd={m['oddCharCodes']}")
        check(f"@{w} intro colour rgb(44, 46, 68)",
              c["color"].replace(" ", "") == "rgb(44,46,68)", c["color"])
        if m.get("eyebrow"):
            check(f"@{w} eyebrow colour rgb(44, 46, 68)",
                  m["eyebrow"]["color"].replace(" ", "") == "rgb(44,46,68)",
                  m["eyebrow"]["color"])
        else:
            check(f"@{w} eyebrow found", False, "not found in section")

    # em consistency between endpoints — the decisive cross-check
    if "393" in intro and "1440" in intro and "_em" in intro["393"] and "_em" in intro["1440"]:
        a, b = intro["393"]["_em"], intro["1440"]["_em"]
        check("em-normalised total advance agrees at 393 vs 1440",
              abs(a - b) / max(a, b) < 0.01, f"393={a} em, 1440={b} em")

    # regression
    check("eyebrows on other routes are rgb(76, 82, 103)",
          all(v and v["color"].replace(" ", "") == "rgb(76,82,103)"
              for v in d["eyebrows_other_routes"].values()),
          json.dumps({k: (v or {}).get("color") for k, v in d["eyebrows_other_routes"].items()}))
    check("no horizontal overflow anywhere",
          not d["overflow_failures"],
          f"{d['overflow_checks_run']} checks, failures={d['overflow_failures']}")
    check("zero console errors", not d["console_errors"], str(d["console_errors"])[:300])
    check("zero failed requests", not d["failed_requests"], str(d["failed_requests"])[:300])
    if "1440" in intro and intro["1440"].get("grid"):
        g = intro["1440"]["grid"]
        check("card grid unchanged (1280 wide @x=80, 3 cards)",
              g["w"] == 1280 and g["x"] == 80 and len(g["cards"]) == 3,
              json.dumps(g))

    npass = sum(1 for ok, _, _ in results if ok)
    for ok, name, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}\n        {detail}")
    print(f"\n{npass}/{len(results)} checks passed")
    print("VERDICT:", "PASS" if npass == len(results) else "FAIL")
    return 0 if npass == len(results) else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
