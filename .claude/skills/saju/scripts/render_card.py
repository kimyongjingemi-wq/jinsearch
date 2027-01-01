#!/usr/bin/env python3
"""한 장짜리 사주 요약 카드(HTML) 생성기 — saju 스킬 전용

manse.py --json 결과 + 풀이 JSON(reading.json) → 아티팩트로 게시할 HTML.
명식 표의 한자 풀이(천간·지지·십성·오행)는 이 스크립트가 자동으로 붙인다.

사용:
  python3 render_card.py --manse manse.json --reading reading.json --out saju-이름.html

reading.json 스키마 (없는 필드는 건너뜀):
{
  "title": "1976 병진생 사주",            # 2–4단어. 실명은 사용자가 준 경우만
  "subject": "남성 · 음력 1976년 2월 10일 22시",
  "focus_year": 2027,
  "headline": "한 줄 요약", "roast": "한 줄 뼈 때리기(품위 있게)",
  "keywords": ["신금(辛金·보석) 일간", "..."],
  "nature": "타고난 성향 2–3문장",
  "strength": {"label": "중간에서 약간 강한 편", "text": "근거"},
  "yongsin": {"label": "물 水(수)", "text": "이유"},
  "scores": [{"label": "재운(財運·돈)", "stars": 4, "text": "..."}],
  "sections": [{"title": "성격", "items": ["...", "..."]}],
  "years": [{"year": 2027, "tone": "good|mid|bad", "text": "..."}],   # 간지는 세운에서 자동
  "advice": ["현실적 행동", "..."],
  "caution": "참고용 고지"
}
"""
import argparse
import html
import json
import os

e = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))

EL = {  # 한자: (한글, 뜻, css class)
    "木": ("목", "나무", "wood"), "火": ("화", "불", "fire"), "土": ("토", "흙", "earth"),
    "金": ("금", "쇠", "metal"), "水": ("수", "물", "water"),
}
EL_KO2HAN = {"목": "木", "화": "火", "토": "土", "금": "金", "수": "水"}
STEM_INFO = {  # 한자: (한글, 오행 한글, 뜻)
    "甲": ("갑", "목", "큰 나무"), "乙": ("을", "목", "풀·꽃"), "丙": ("병", "화", "태양"), "丁": ("정", "화", "촛불"),
    "戊": ("무", "토", "큰 산"), "己": ("기", "토", "논밭 흙"), "庚": ("경", "금", "바위·무쇠"), "辛": ("신", "금", "보석·칼날"),
    "壬": ("임", "수", "바다·큰 강"), "癸": ("계", "수", "비·이슬"),
}
BRANCH_INFO = {
    "子": ("자", "수", "쥐(한겨울 밤)"), "丑": ("축", "토", "소(늦겨울)"), "寅": ("인", "목", "호랑이(초봄)"),
    "卯": ("묘", "목", "토끼(한봄)"), "辰": ("진", "토", "용(늦봄)"), "巳": ("사", "화", "뱀(초여름)"),
    "午": ("오", "화", "말(한여름 낮)"), "未": ("미", "토", "양(늦여름)"), "申": ("신", "금", "원숭이(초가을)"),
    "酉": ("유", "금", "닭(한가을)"), "戌": ("술", "토", "개(늦가을)"), "亥": ("해", "수", "돼지(초겨울)"),
}
TEN_GOD_INFO = {
    "비견": ("比肩", "나와 같은 사람·친구·경쟁"), "겁재": ("劫財", "내 몫을 나눠 가는 경쟁자"),
    "식신": ("食神", "재능·여유·먹을 복"), "상관": ("傷官", "말솜씨·비판·튀는 재능"),
    "편재": ("偏財", "큰돈·사업·유동 재산"), "정재": ("正財", "월급·고정 수입"),
    "편관": ("偏官", "압박·규율·도전"), "정관": ("正官", "직장·명예·규칙"),
    "편인": ("偏印", "독특한 생각·특수 공부"), "정인": ("正印", "학문·문서·도와주는 사람"),
    "일간(나)": ("日干", "나 자신"),
}
PILLAR_MEAN = {"년주": "뿌리 · 조상·어린 시절", "월주": "줄기 · 부모·사회", "일주": "꽃 · 나와 배우자", "시주": "열매 · 자녀·노년"}
TONE = {"good": "유리", "mid": "보통", "bad": "주의"}


def css(name):
    with open(os.path.join(HERE, "..", "assets", name), encoding="utf8") as f:
        return f.read()


def stars(n):
    n = max(1, min(5, int(n)))
    return f'<span class="stars" aria-label="5점 만점에 {n}점">{"★" * n}<span class="off">{"★" * (5 - n)}</span></span>'


def god(g):
    han, mean = TEN_GOD_INFO.get(g, ("", ""))
    return f'<div class="p-god"><span class="god" title="{e(mean)}">{e(g)}<small>{han}</small></span><span class="god-mean">{e(mean)}</span></div>'


def char_cell(ch, info):
    k, el, mean = info[ch]
    cls = EL[EL_KO2HAN[el]][2]
    return f'<div class="char el-{cls}"><span class="han">{ch}</span><span class="read">{k}{el} · {e(mean)}</span></div>'


def chart(m):
    cols = []
    rows = m["원국"]
    if len(rows) == 3:
        cols.append('<div class="pillar empty">시주<br>(시각 미상)</div>')
    for p in reversed(rows):
        me = " me" if p["주"] == "일주" else ""
        cols.append(f"""
    <div class="pillar{me}">
      <div class="p-label">{p['주']}<small>{PILLAR_MEAN[p['주']]}</small></div>
      {god(p['천간십성'])}
      {char_cell(p['천간'], STEM_INFO)}
      {char_cell(p['지지'], BRANCH_INFO)}
      {god(p['지지십성'])}
    </div>""")
    return "".join(cols)


def bars(m):
    w = m["오행_지장간가중"]
    tot = sum(w.values()) or 1
    out = []
    for h, (k, mean, cls) in EL.items():
        out.append(f"""<div class="bar-row"><span class="bar-name">{h}<small>{k}·{mean}</small></span>
        <span class="bar-track"><span class="bar-fill el-{cls}" style="width:{w[h] / tot * 100:.0f}%"></span></span>
        <span class="bar-val">{w[h]:g}</span></div>""")
    return "\n".join(out)


def render(m, r):
    inp = m["입력"]
    ds = m["원국"][2]["천간"]
    sk, sel, _ = STEM_INFO[ds]
    yang = "양" if "甲丙戊庚壬".find(ds) >= 0 else "음"
    focus = r.get("focus_year") or inp.get("기준연도")
    seun = {s["연도"]: s for s in m.get("세운", [])}
    parts = []
    sub = " · ".join(x for x in [r.get("subject", ""), f"양력 {inp['양력환산']}", str(inp.get("출생지", ""))] if x)
    kw = "".join(f"<li>{e(k)}</li>" for k in r.get("keywords", []))
    parts.append(f"""<header>
  <div class="sub">{e(sub)}</div>
  <h1>{e(r.get('title', '사주'))}</h1>
  {f'<p class="headline">{e(r["headline"])}</p>' if r.get('headline') else ''}
  {f'<ul class="kw">{kw}</ul>' if kw else ''}
  {f'<p class="roast"><b>뼈 때리는 한마디</b> — {e(r["roast"])}</p>' if r.get('roast') else ''}
</header>""")
    parts.append(f"""<section class="block">
  <h2>사주 명식(命式) <small>태어난 순간의 여덟 글자 · 테두리 칸이 '나'</small></h2>
  <div class="scroll-x"><div class="chart">{chart(m)}</div></div>
  <p class="muted" style="margin-top:10px">위 칸 = 천간(天干·하늘 기운), 아래 칸 = 지지(地支·땅 기운). 글자 위아래 작은 글씨는 '나'와의 관계(십성·十星).</p>
</section>""")
    kv = [f'<div><b>타고난 나</b><span>{ds}({sk}) {EL_KO2HAN[sel]}{yang}</span><p>{e(r.get("nature", ""))}</p></div>']
    if r.get("strength"):
        kv.append(f'<div><b>힘의 세기 · 신강신약(身强身弱)</b><span>{e(r["strength"]["label"])}</span><p>{e(r["strength"].get("text", ""))}</p></div>')
    if r.get("yongsin"):
        kv.append(f'<div><b>도움 되는 기운 · 용신(用神)</b><span>{e(r["yongsin"]["label"])}</span><p>{e(r["yongsin"].get("text", ""))}</p></div>')
    parts.append(f"""<div class="two">
  <section class="block">
    <h2>오행(五行) 균형 <small>나무·불·흙·쇠·물</small></h2>
    {bars(m)}
    <p class="muted" style="margin-top:8px">숨은 기운(지장간·支藏干)까지 반영한 비중</p>
  </section>
  <section class="block kv">
    <h2>핵심 판정</h2>
    {''.join(kv)}
  </section>
</div>""")
    if r.get("scores"):
        sc = "".join(f'<div class="score"><div class="score-head"><b>{e(s["label"])}</b>{stars(s.get("stars", 3))}</div><p>{e(s.get("text", ""))}</p></div>' for s in r["scores"])
        parts.append(f'<section class="block"><h2>{focus}년 운세 한눈에</h2><div class="scores">{sc}</div></section>')
    for sec in r.get("sections", []):
        items = "".join(f"<li>{e(x)}</li>" for x in sec.get("items", []))
        parts.append(f'<section class="block"><h2>{e(sec["title"])}</h2><ul class="items">{items}</ul></section>')
    if r.get("years"):
        li = []
        for yv in r["years"]:
            yy = int(yv["year"])
            tone = yv.get("tone", "mid")
            g = seun.get(yy, {}).get("간지", "")
            fc = " focus" if yy == focus else ""
            li.append(f'<li class="yr tone-{tone}{fc}"><span class="yr-y">{yy}</span><span class="yr-gz">{e(g)}</span><span class="yr-tone">{TONE.get(tone, "보통")}</span><span class="yr-t">{e(yv.get("text", ""))}</span></li>')
        parts.append(f'<section class="block"><h2>해마다의 흐름 · 세운(歲運)</h2><ul class="yrs">{"".join(li)}</ul></section>')
    du = m.get("대운")
    if du:
        cur = (m.get("현재대운") or {}).get("순번")
        li = "".join(f'<li class="du{" now" if st["순번"] == cur else ""}"><span class="du-age">{st["시작나이(만, 대운수 기준)"]}세~</span><span class="du-gz">{st["간지"]}</span><span class="du-g">{st["천간십성"]}·{st["지지십성"]}</span></li>' for st in du["대운"][:9])
        parts.append(f"""<section class="block"><h2>대운(大運) <small>10년마다 바뀌는 인생의 계절</small></h2>
        <p class="muted">{du['방향']} · {du['근거']} · 대운수 {du['대운수(반올림)']} (만세력에 따라 ±1년 차이 가능)</p>
        <div class="scroll-x"><ol class="du-list">{li}</ol></div></section>""")
    if r.get("advice"):
        parts.append('<section class="block"><h2>이렇게 하면 좋습니다</h2><ol class="advice">' + "".join(f"<li>{e(a)}</li>" for a in r["advice"]) + "</ol></section>")
    warn = m.get("경고") or ["경계 조건 없음 — 네 기둥 모두 확정"]
    calc = [f"입력: {inp['원입력']} → 양력 {inp['양력환산']}",
            f"시각 보정: 표준시 UTC+{inp['표준시(UTC+)']:.2f}h, 서머타임 {inp['서머타임']}, 경도 {inp['경도']}° → 평균태양시 {inp['평균태양시']} / 진태양시 {inp['진태양시']}",
            f"시주 기준: {inp['시주 판정 기준']} · 자시 학파: {inp['자시 학파']}",
            f"절입: 직전 {inp['직전 절입']}, 다음 {inp['다음 절입']}"] + warn
    parts.append('<section class="block">\n  <details>\n    <summary>계산 근거 보기</summary>\n    <ul class="calc">'
                 + "".join(f"<li>{e(x)}</li>" for x in calc) + "</ul>\n  </details>\n</section>")
    parts.append(f'<p class="foot">{e(r.get("caution", "사주는 전통 해석 체계에 따른 참고용입니다. 건강·투자·진로 같은 실제 결정은 전문가와 상의하세요."))}</p>')
    return f"""<title>{e(r.get('title', '사주'))}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@500;700;900&family=Noto+Sans+KR:wght@400;500;700&display=swap">
<style>
{css('card.css')}</style>
<div class="wrap">
{chr(10).join(parts)}
</div>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manse", required=True)
    ap.add_argument("--reading", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    m = json.load(open(a.manse, encoding="utf8"))
    r = json.load(open(a.reading, encoding="utf8"))
    with open(a.out, "w", encoding="utf8") as f:
        f.write(render(m, r))
    print(a.out)


if __name__ == "__main__":
    main()
