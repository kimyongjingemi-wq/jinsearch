#!/usr/bin/env python3
"""가족·궁합 카드(HTML) 생성기 — saju 스킬 전용

여러 사람의 manse.py --json 결과와 궁합 풀이 JSON을 합쳐 한 장짜리 궁합 페이지를 만든다.
짝별 합·충은 먼저 manse.relations()로 계산해 두고(머리로 계산 금지) 그 근거로 family.json을 쓴다.

사용:
  python3 render_family.py --member 아빠=dad.json --member 엄마=mom.json ... --reading family.json --out family.html

family.json 스키마:
{
  "title": "우리 가족 궁합",
  "headline": "한 줄 요약", "roast": "한 줄 뼈때리기",
  "flow": "가족 전체 오행 흐름 설명", "flow_chain": [["아빠·큰아들", "金"], ["엄마", "水"], ["작은아들", "木"]],
  "members": {"아빠": {"role": "1976 · 신유(辛酉) 일주", "one": "한 줄 캐릭터"}},
  "pairs": [{"a": "아빠", "b": "엄마", "stars": 4, "title": "...", "good": ["..."], "bad": ["..."], "tip": "..."}],
  "year": {"year": 2027, "title": "(선택) 섹션 제목", "items": ["..."]},
  "advice": ["..."], "caution": "..."
}
짝 궁합 없이 가족 신년운세만 보일 때는 pairs를 비우고 year.items에 사람별 한 줄을 넣는다.
"""
import argparse
import html
import json

from render_card import EL, EL_KO2HAN, STEM_INFO, css, stars

e = html.escape


def member_card(name, m, info):
    ds = m["원국"][2]["천간"]
    sk, sel, smean = STEM_INFO[ds]
    cls = EL[EL_KO2HAN[sel]][2]
    gzs = " ".join(p["간지"].split("(")[0] for p in m["원국"])
    return f"""<div class="mem">
  <div class="mem-han el-{cls}">{ds}</div>
  <div class="mem-body"><b>{e(name)}</b><span class="mem-role">{e(info.get('role', ''))}</span>
  <span class="mem-me">{sk}{sel}({ds}{EL_KO2HAN[sel]}) · {e(smean)}</span>
  <span class="mem-gz">{e(gzs)}</span>
  <p>{e(info.get('one', ''))}</p></div></div>"""


def pair_card(p):
    good = "".join(f"<li>{e(x)}</li>" for x in p.get("good", []))
    bad = "".join(f"<li>{e(x)}</li>" for x in p.get("bad", []))
    tip = f'<p class="tip"><b>요령</b> {e(p["tip"])}</p>' if p.get("tip") else ""
    return f"""<article class="pair">
  <header><b>{e(p['a'])} <span class="x">×</span> {e(p['b'])}</b>{stars(p.get('stars', 3))}</header>
  <p class="pair-t">{e(p.get('title', ''))}</p>
  <div class="gb"><div><h3 class="g">잘 맞는 점</h3><ul>{good}</ul></div><div><h3 class="b">부딪히는 점</h3><ul>{bad}</ul></div></div>
  {tip}
</article>"""


def render(members, r):
    parts = [f"""<header style="display:grid;gap:8px">
  <h1>{e(r.get('title', '우리 가족 궁합'))}</h1>
  {f'<p class="headline">{e(r["headline"])}</p>' if r.get('headline') else ''}
  {f'<p class="roast"><b>뼈 때리는 한마디</b> — {e(r["roast"])}</p>' if r.get('roast') else ''}
</header>"""]
    info = r.get("members", {})
    parts.append('<section><div class="mems">' + "".join(member_card(n, m, info.get(n, {})) for n, m in members) + "</div></section>")
    if r.get("flow") or r.get("flow_chain"):
        chain = ""
        if r.get("flow_chain"):
            nodes = [f'<span class="n el-{EL[el][2]}">{el}({EL[el][1]}) · {e(who)}</span>' for who, el in r["flow_chain"]]
            chain = '<div class="flow">' + '<span aria-hidden="true">→</span>'.join(nodes) + "</div>"
        parts.append(f'<section class="block"><h2>가족 오행(五行) 흐름</h2>\n  {chain}\n  <p style="margin:0">{e(r.get("flow", ""))}</p></section>')
    if r.get("pairs"):
        parts.append('<section><h2 style="margin-bottom:10px">짝별 궁합(宮合)</h2><div class="pairs">' + "".join(pair_card(p) for p in r["pairs"]) + "</div></section>")
    y = r.get("year")
    if y and y.get("items"):
        title = y.get("title") or f"{y.get('year', '')}년 우리 가족"
        parts.append(f'<section class="block"><h2>{e(title)}</h2><ul class="items">' + "".join(f"<li>{e(x)}</li>" for x in y["items"]) + "</ul></section>")
    if r.get("advice"):
        parts.append('<section class="block"><h2>우리 가족 처방</h2><ol class="advice">' + "".join(f"<li>{e(x)}</li>" for x in r["advice"]) + "</ol></section>")
    parts.append(f'<p class="foot">{e(r.get("caution", "사주 궁합은 전통 해석 체계에 따른 참고용입니다."))}</p>')
    return f"""<title>{e(r.get('title', '우리 가족 궁합'))}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@500;700;900&family=Noto+Sans+KR:wght@400;500;700&display=swap">
<style>
{css('family.css')}</style>
<div class="wrap">
{chr(10).join(parts)}
</div>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--member", action="append", required=True, help="이름=manse.json")
    ap.add_argument("--reading", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    members = []
    for s in a.member:
        n, p = s.split("=", 1)
        members.append((n, json.load(open(p, encoding="utf8"))))
    r = json.load(open(a.reading, encoding="utf8"))
    with open(a.out, "w", encoding="utf8") as f:
        f.write(render(members, r))
    print(a.out)


if __name__ == "__main__":
    main()
