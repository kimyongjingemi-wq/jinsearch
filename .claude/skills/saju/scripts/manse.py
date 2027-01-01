#!/usr/bin/env python3
"""만세력(萬歲曆) 계산기 — saju 스킬 전용

생년월일시 → 사주 원국·십성·지장간·12운성·합충형파해·신살·공망·대운·세운·계산 민감도 경고.

규칙
- 년·월주: 절기(節氣) '순간' 기준. lunar_python의 절기 시각은 북경시(UTC+8)이므로 출생 순간을 북경시로 바꿔 비교한다.
- 일주: JDN 기반 (index = (JDN+49) % 60, 0 = 甲子).
- 시주: 오서둔(五鼠遁). 출생지 경도로 보정한 평균태양시(기본) 또는 균시차까지 넣은 진태양시.
- 한국 표준시 이력(UTC+8:30 / +9)과 서머타임(1948–60, 1987–88) 반영.
- 자시: 야자시(기본, 23시대는 당일 일주) / 조자시(23시부터 다음 날 일주).
- 대운: 절입까지 일수 ÷ 3 = 대운수. 양년간 남자·음년간 여자 순행, 그 반대 역행.

사용
  python3 manse.py --date 1976-02-10 --calendar lunar --time 22:00 --place 전주 --gender M --ref-year 2027 [--json]
"""
import argparse
import json
import math
from datetime import datetime, timedelta, date

try:
    from lunar_python import Solar, Lunar
except ImportError:  # pragma: no cover
    raise SystemExit("lunar_python 이 필요합니다: pip install lunar_python")

STEMS, STEMS_KO = "甲乙丙丁戊己庚辛壬癸", "갑을병정무기경신임계"
BRANCHES, BRANCHES_KO = "子丑寅卯辰巳午未申酉戌亥", "자축인묘진사오미신유술해"
ELS = "木火土金水"
EL_KO = {"木": "목", "火": "화", "土": "토", "金": "금", "水": "수"}
STEM_EL = {s: ELS[i // 2] for i, s in enumerate(STEMS)}
STEM_YANG = {s: i % 2 == 0 for i, s in enumerate(STEMS)}
BRANCH_EL = dict(zip(BRANCHES, "水土木木土火火土金金土水"))
BRANCH_YANG = {b: i % 2 == 0 for i, b in enumerate(BRANCHES)}
HIDDEN = {
    "子": [("壬", 10), ("癸", 20)], "丑": [("癸", 9), ("辛", 3), ("己", 18)], "寅": [("戊", 7), ("丙", 7), ("甲", 16)],
    "卯": [("甲", 10), ("乙", 20)], "辰": [("乙", 9), ("癸", 3), ("戊", 18)], "巳": [("戊", 7), ("庚", 7), ("丙", 16)],
    "午": [("丙", 10), ("己", 9), ("丁", 11)], "未": [("丁", 9), ("乙", 3), ("己", 18)], "申": [("戊", 7), ("壬", 7), ("庚", 16)],
    "酉": [("庚", 10), ("辛", 20)], "戌": [("辛", 9), ("丁", 3), ("戊", 18)], "亥": [("戊", 7), ("甲", 7), ("壬", 16)],
}
MAIN_QI = {b: v[-1][0] for b, v in HIDDEN.items()}
TEN = [("비견", "겁재"), ("식신", "상관"), ("편재", "정재"), ("편관", "정관"), ("편인", "정인")]
STAGES = ["장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절", "태", "양"]
CHANGSHENG = {"甲": "亥", "丙": "寅", "戊": "寅", "庚": "巳", "壬": "申", "乙": "午", "丁": "酉", "己": "酉", "辛": "子", "癸": "卯"}
HOUR_START = {"甲": "甲", "己": "甲", "乙": "丙", "庚": "丙", "丙": "戊", "辛": "戊", "丁": "庚", "壬": "庚", "戊": "壬", "癸": "壬"}
GROUP = {"비견": "비겁", "겁재": "비겁", "식신": "식상", "상관": "식상", "편재": "재성", "정재": "재성",
         "편관": "관성", "정관": "관성", "편인": "인성", "정인": "인성"}

# 경도 (동경, 도)
CITIES = {
    "서울": 126.978, "부산": 129.075, "대구": 128.601, "인천": 126.705, "광주": 126.852, "대전": 127.385, "울산": 129.311,
    "세종": 127.289, "수원": 127.029, "성남": 127.137, "고양": 126.832, "용인": 127.178, "의정부": 127.034, "동두천": 127.061,
    "파주": 126.780, "양주": 127.045, "남양주": 127.216, "안양": 126.951, "부천": 126.783, "평택": 127.112, "이천": 127.443,
    "춘천": 127.730, "원주": 127.920, "강릉": 128.876, "속초": 128.592, "청주": 127.489, "충주": 127.926, "제천": 128.191,
    "천안": 127.152, "아산": 127.002, "공주": 127.119, "논산": 127.099, "보령": 126.613, "서산": 126.450, "홍성": 126.661,
    "전주": 127.148, "익산": 126.958, "군산": 126.737, "정읍": 126.856, "남원": 127.390, "김제": 126.881,
    "목포": 126.392, "여수": 127.662, "순천": 127.487, "나주": 126.711, "포항": 129.343, "경주": 129.225, "안동": 128.729,
    "구미": 128.344, "김천": 128.114, "상주": 128.159, "영주": 128.624, "창원": 128.681, "마산": 128.572, "진주": 128.108,
    "김해": 128.889, "통영": 128.433, "거제": 128.621, "양산": 129.037, "제주": 126.531, "서귀포": 126.560,
    "평양": 125.754, "도쿄": 139.692, "오사카": 135.502, "베이징": 116.407, "상하이": 121.474,
}

KR_STD = [("1908-04-01", "1911-12-31", 8.5), ("1912-01-01", "1954-03-20", 9.0),
          ("1954-03-21", "1961-08-09", 8.5), ("1961-08-10", "2999-12-31", 9.0)]
KR_DST = [("1948-06-01", "1948-09-12"), ("1949-04-03", "1949-09-10"), ("1950-04-01", "1950-09-09"),
          ("1951-05-06", "1951-09-08"), ("1955-05-05", "1955-09-08"), ("1956-05-20", "1956-09-29"),
          ("1957-05-05", "1957-09-21"), ("1958-05-04", "1958-09-20"), ("1959-05-03", "1959-09-19"),
          ("1960-05-01", "1960-09-17"), ("1987-05-10", "1987-10-10"), ("1988-05-08", "1988-10-08")]
JIE_KO = {"立春": "입춘", "惊蛰": "경칩", "清明": "청명", "立夏": "입하", "芒种": "망종", "小暑": "소서", "立秋": "입추",
          "白露": "백로", "寒露": "한로", "立冬": "입동", "大雪": "대설", "小寒": "소한"}


def ko(ch):
    if ch in STEMS:
        return STEMS_KO[STEMS.index(ch)]
    if ch in BRANCHES:
        return BRANCHES_KO[BRANCHES.index(ch)]
    return ch


def gz(s, b):
    return f"{s}{b}({ko(s)}{ko(b)})"


def ten_god(day, other):
    r = (ELS.index(STEM_EL[other]) - ELS.index(STEM_EL[day])) % 5
    return TEN[r][0 if STEM_YANG[day] == STEM_YANG[other] else 1]


def stage(stem, branch):
    st, i = BRANCHES.index(CHANGSHENG[stem]), BRANCHES.index(branch)
    return STAGES[(i - st) % 12 if STEM_YANG[stem] else (st - i) % 12]


def jdn(y, m, d):
    a = (14 - m) // 12
    yy, mm = y + 4800 - a, m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


def day_pillar(y, m, d):
    i = (jdn(y, m, d) + 49) % 60
    return STEMS[i % 10], BRANCHES[i % 12]


def gz_index(s, b):
    for i in range(60):
        if STEMS[i % 10] == s and BRANCHES[i % 12] == b:
            return i
    raise ValueError(s + b)


def kongmang(s, b):
    start = gz_index(s, b) - gz_index(s, b) % 10
    return BRANCHES[(start + 10) % 12] + BRANCHES[(start + 11) % 12]


def eot_minutes(dt):
    n = dt.timetuple().tm_yday
    b = 2 * math.pi * (n - 81) / 364
    return 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)


def hour_idx(dt):
    mins = dt.hour * 60 + dt.minute + dt.second / 60
    return int(((mins + 60) % 1440) // 120)


def kr_offset(dstr, warn):
    base = None
    for s, e, o in KR_STD:
        if s <= dstr <= e:
            base = o
            break
    if base is None:
        base = 9.0
        warn.append("1908년 이전 출생: 표준시 제정 전이라 현지 시각 기록 가능성 — --tz-offset 직접 지정 권장")
    dst = 0
    d0 = date.fromisoformat(dstr)
    for s, e in KR_DST:
        if s <= dstr <= e:
            dst = 1
        ds, de = date.fromisoformat(s), date.fromisoformat(e)
        if d0 in (ds, de, de + timedelta(days=1)):
            warn.append(f"서머타임 시작·종료일({s}~{e}) 부근 출생 — 시각 자료가 엇갈려 시주 재확인 필요")
    for s, _, _ in KR_STD[1:]:
        if abs((date.fromisoformat(s) - d0).days) <= 1:
            warn.append(f"표준시 변경일({s}) 부근 출생 — 재확인 필요")
    return base, dst


# ------------------------------------------------------------------ 관계
def P(s):
    return "".join(sorted(s))


STEM_COMB = {P("甲己"): "土", P("乙庚"): "金", P("丙辛"): "水", P("丁壬"): "木", P("戊癸"): "火"}
STEM_CLASH = {P(x) for x in ["甲庚", "乙辛", "丙壬", "丁癸"]}
SIX = {P("子丑"): "土", P("寅亥"): "木", P("卯戌"): "火", P("辰酉"): "金", P("巳申"): "水", P("午未"): "火/土"}
THREE = {"申子辰": "水", "亥卯未": "木", "寅午戌": "火", "巳酉丑": "金"}
DIRECTION = {"寅卯辰": "木", "巳午未": "火", "申酉戌": "金", "亥子丑": "水"}
CLASH = {P(x) for x in ["子午", "丑未", "寅申", "卯酉", "辰戌", "巳亥"]}
BREAK = {P(x) for x in ["子酉", "卯午", "辰丑", "未戌", "寅亥", "巳申"]}
HARM = {P(x) for x in ["子未", "丑午", "寅巳", "卯辰", "申亥", "酉戌"]}
WONJIN = {P(x) for x in ["子未", "丑午", "寅酉", "卯申", "辰亥", "巳戌"]}
GWIMUN = {P(x) for x in ["子酉", "丑午", "寅未", "卯申", "辰亥", "巳戌"]}
SANHYEONG = {"寅巳申": "무은지형", "丑戌未": "지세지형"}


def relations(pillars):
    """pillars: [(label, stem, branch)] → 관계 문자열 목록"""
    out = []
    n = len(pillars)
    for i in range(n):
        for j in range(i + 1, n):
            li, si, bi = pillars[i]
            lj, sj, bj = pillars[j]
            tag = f"({li}-{lj})"
            ps, pb = P(si + sj), P(bi + bj)
            if si != sj and ps in STEM_COMB:
                out.append(f"천간합 {si}{sj}→{STEM_COMB[ps]} {tag}")
            if ps in STEM_CLASH:
                out.append(f"천간충 {si}{sj} {tag}")
            if bi != bj and pb in SIX:
                out.append(f"육합 {bi}{bj}→{SIX[pb]} {tag}")
            if pb in CLASH:
                out.append(f"충 {bi}{bj} {tag}")
            if pb == P("子卯"):
                out.append(f"형 무례지형({bi}{bj}) {tag}")
            if bi == bj and bi in "辰午酉亥":
                out.append(f"자형 {bi}{bj} {tag}")
            if pb in BREAK:
                out.append(f"파 {bi}{bj} {tag}")
            if pb in HARM:
                out.append(f"해 {bi}{bj} {tag}")
            if pb in WONJIN:
                out.append(f"원진 {bi}{bj} {tag}")
            if pb in GWIMUN:
                out.append(f"귀문 {bi}{bj} {tag} [신살·근거 낮음]")
            for t, nm in SANHYEONG.items():
                if bi != bj and bi in t and bj in t and pb != P("巳申"):
                    out.append(f"형(2자) {bi}{bj} {tag} — {nm}({t})의 일부")
    bs = [p[2] for p in pillars]
    bset = set(bs)
    for t, el in THREE.items():
        hit = [b for b in t if b in bset]
        if len(hit) == 3:
            out.append(f"삼합 {t}→{el}국")
        elif len(hit) == 2:
            if t[1] in hit:
                out.append(f"반합 {''.join(hit)}→{el} (왕지 {t[1]} 포함)")
            else:
                out.append(f"반합(왕지 없음, 약함) {''.join(hit)}→{el}")
    for t, el in DIRECTION.items():
        if all(b in bset for b in t):
            out.append(f"방합 {t}→{el}")
    for t, nm in SANHYEONG.items():
        if all(b in bset for b in t):
            out.append(f"삼형 {nm}({t})")
    return out


def shinsal(yb, ds, db, pillars):
    groups = {"寅午戌": ("申", "卯", "戌"), "申子辰": ("寅", "酉", "辰"), "巳酉丑": ("亥", "午", "丑"), "亥卯未": ("巳", "子", "未")}
    names = [("역마", "驛馬·이동·변화"), ("도화", "桃花·매력·인기"), ("화개", "華蓋·학문·예술·고독")]
    out, seen = [], set()
    for basename, base in (("년지", yb), ("일지", db)):
        for g, targets in groups.items():
            if base in g:
                for k, tb in enumerate(targets):
                    for l, _, b in pillars:
                        key = names[k][0] + l
                        if b == tb and key not in seen:
                            seen.add(key)
                            out.append(f"{names[k][0]}({b}·{names[k][1]}) — {basename} 기준, 위치: {l}")
    nob = {"甲": "丑未", "戊": "丑未", "庚": "丑未", "乙": "子申", "己": "子申", "丙": "亥酉", "丁": "亥酉",
           "辛": "寅午", "壬": "巳卯", "癸": "巳卯"}
    for l, _, b in pillars:
        if b in nob[ds]:
            out.append(f"천을귀인({b}·天乙貴人·도와주는 귀인) — 위치: {l}")
    yangin = {"甲": "卯", "丙": "午", "戊": "午", "庚": "酉", "壬": "子"}
    for l, _, b in pillars:
        if yangin.get(ds) == b:
            out.append(f"양인({b}·羊刃·강한 추진력) — 위치: {l}")
    if ds + db in ("庚辰", "庚戌", "壬辰", "壬戌", "戊戌"):
        out.append(f"괴강({ds}{db}·魁罡·강한 리더십·고집) — 위치: 일주")
    for l, s, b in pillars:
        if s + b in ("甲辰", "乙未", "丙戌", "丁丑", "戊辰", "壬戌", "癸丑"):
            out.append(f"백호({s}{b}·白虎·강한 기운·사고 주의 비유) — 위치: {l}")
    hongyeom = {"甲": "午", "乙": "午", "丙": "寅", "丁": "未", "戊": "辰", "己": "辰", "庚": "戌", "辛": "酉", "壬": "子", "癸": "申"}
    for l, _, b in pillars:
        if hongyeom[ds] == b:
            out.append(f"홍염({b}·紅艶·이성 매력) — 위치: {l} [대조표 학파차 큼, 근거 낮음]")
    return out


# ------------------------------------------------------------------ 계산
def solar_dt(s):
    return datetime(s.getYear(), s.getMonth(), s.getDay(), s.getHour(), s.getMinute(), s.getSecond())


def compute(a):
    warn = []
    y, m, d = map(int, a.date.split("-"))
    if a.calendar == "lunar":
        try:
            s = Lunar.fromYmdHms(y, -m if a.leap else m, d, 12, 0, 0).getSolar()
        except Exception:
            raise SystemExit("해당 음력 날짜가 없습니다. 윤달 여부와 날짜를 확인하세요.")
        y, m, d = s.getYear(), s.getMonth(), s.getDay()
    solar_date = f"{y:04d}-{m:02d}-{d:02d}"
    unknown = a.unknown_time or not a.time
    hh, mi = (12, 0) if unknown else map(int, a.time.split(":"))
    civil = datetime(y, m, d, hh, mi)

    if a.lon is not None:
        lon, place = a.lon, a.place or f"경도 {a.lon}"
    elif a.place:
        if a.place not in CITIES:
            raise SystemExit(f"'{a.place}' 경도를 모릅니다. --lon 으로 경도를 넣어 주세요.")
        lon, place = CITIES[a.place], a.place
    else:
        lon, place = 127.0, "미상(경도 127.0 가정)"
        warn.append("출생지 미상 — 경도 127.0° 가정, 시주 경계 확인 필요")

    if a.tz_offset is not None:
        std, dst = a.tz_offset, 0
    else:
        std, dst = kr_offset(solar_date, warn)
    if a.dst:
        dst = 1
    if a.no_dst:
        dst = 0
    utc = civil - timedelta(hours=std + dst)
    lmt = utc + timedelta(minutes=lon * 4)
    e = eot_minutes(lmt)
    tst = lmt + timedelta(minutes=e)
    local = tst if a.solar_time == "true" else lmt
    bj = utc + timedelta(hours=8)

    lun = Solar.fromYmdHms(bj.year, bj.month, bj.day, bj.hour, bj.minute, bj.second).getLunar()
    ec = lun.getEightChar()
    ys, yb = ec.getYear()[0], ec.getYear()[1]
    ms_, mb = ec.getMonth()[0], ec.getMonth()[1]
    pj, nj = lun.getPrevJie(), lun.getNextJie()
    pjt, njt = solar_dt(pj.getSolar()), solar_dt(nj.getSolar())
    to_prev = (bj - pjt).total_seconds() / 3600
    to_next = (njt - bj).total_seconds() / 3600
    if min(to_prev, to_next) < 24:
        near = pj if to_prev < to_next else nj
        nm = JIE_KO.get(near.getName(), near.getName())
        warn.append(f"⚠ 절입({nm}) ±24시간 이내 출생 → 월주(입춘이면 년주까지) 경계. 출생 시각 정확도 확인 필수")

    late_zi = local.hour == 23
    nxt = local + timedelta(days=1)
    if a.zi_school == "jo" and late_zi:
        ds, db = day_pillar(nxt.year, nxt.month, nxt.day)
    else:
        ds, db = day_pillar(local.year, local.month, local.day)
    hour = None
    alt_day = None
    if not unknown:
        hi = hour_idx(local)
        base = day_pillar(nxt.year, nxt.month, nxt.day)[0] if late_zi else ds
        hour = (STEMS[(STEMS.index(HOUR_START[base]) + hi) % 10], BRANCHES[hi])
        mins = local.hour * 60 + local.minute
        dist = min(min((mins - (h * 120 - 60)) % 1440, (-(mins - (h * 120 - 60))) % 1440) for h in range(12))
        if dist <= 15:
            warn.append(f"⚠ 시(時) 경계 ±{dist}분 이내 — 시주가 바뀔 수 있음 (--solar-time mean/true 비교)")
        if late_zi or local.hour == 0:
            warn.append("⚠ 자시(23~01시) 출생 — 야자시/조자시에 따라 일주가 달라질 수 있음 (--zi-school ya/jo 비교)")
        if late_zi:
            alt_day = day_pillar(local.year, local.month, local.day) if a.zi_school == "jo" else day_pillar(nxt.year, nxt.month, nxt.day)
        alt = lmt if a.solar_time == "true" else tst
        if hour_idx(alt) != hi:
            warn.append("⚠ 평균태양시와 진태양시의 시지(時支)가 다름 — 학파에 따라 시주가 달라짐")
    else:
        warn.append("태어난 시각 미상 — 시주 없이 세 기둥만 봄")

    pillars = [("년주", ys, yb), ("월주", ms_, mb), ("일주", ds, db)]
    if hour:
        pillars.append(("시주", hour[0], hour[1]))

    rows = []
    for l, s, b in pillars:
        rows.append({
            "주": l, "천간": s, "지지": b, "간지": gz(s, b),
            "천간십성": "일간(나)" if l == "일주" else ten_god(ds, s),
            "지지십성": ten_god(ds, MAIN_QI[b]),
            "지장간": [{"간": h, "일수": n, "십성": ten_god(ds, h)} for h, n in HIDDEN[b]],
            "12운성_일간": stage(ds, b), "12운성_자좌": stage(s, b),
        })
    cnt = {e_: 0 for e_ in ELS}
    wt = {e_: 0.0 for e_ in ELS}
    tens = {}
    for l, s, b in pillars:
        cnt[STEM_EL[s]] += 1
        cnt[BRANCH_EL[b]] += 1
        for h, n in HIDDEN[b]:
            wt[STEM_EL[h]] += n / 30
        wt[STEM_EL[s]] += 1
        if l != "일주":
            g = ten_god(ds, s)
            tens[g] = tens.get(g, 0) + 1
        g = ten_god(ds, MAIN_QI[b])
        tens[g] = tens.get(g, 0) + 1
    wt = {k: round(v, 2) for k, v in wt.items()}

    de = STEM_EL[ds]
    sup = {de, ELS[(ELS.index(de) + 4) % 5]}
    W = {"년": (1, 1), "월": (1, 3), "일": (0, 1.5), "시": (1, 1)}
    s_sup = s_dr = 0.0
    deuk_se = []
    for l, s, b in pillars:
        ws, wb = W[l[0]]
        if l != "일주":
            if STEM_EL[s] in sup:
                s_sup += ws
                deuk_se.append(f"{l}:{s}")
            else:
                s_dr += ws
        if STEM_EL[MAIN_QI[b]] in sup:
            s_sup += wb
        else:
            s_dr += wb

    daeun = None
    if a.gender:
        male = a.gender == "M"
        fwd = STEM_YANG[ys] == male
        days = (to_next if fwd else to_prev) / 24
        yf = days / 3
        su = max(1, round(yf))
        steps = []
        for k in range(1, 11):
            o = k if fwd else -k
            s = STEMS[(STEMS.index(ms_) + o) % 10]
            b = BRANCHES[(BRANCHES.index(mb) + o) % 12]
            steps.append({"순번": k, "간지": gz(s, b), "천간": s, "지지": b,
                          "시작나이(만, 대운수 기준)": su + (k - 1) * 10, "시작연도(약)": y + su + (k - 1) * 10,
                          "천간십성": ten_god(ds, s), "지지십성": ten_god(ds, MAIN_QI[b]), "12운성": stage(ds, b)})
        yrs, mons = int(yf), int(round((yf - int(yf)) * 12))
        daeun = {"방향": "순행" if fwd else "역행",
                 "근거": f"년간 {ys}({'양' if STEM_YANG[ys] else '음'}) + {'남' if male else '여'}",
                 "기준절기까지": f"{days:.2f}일 → {yrs}년 {mons}개월 (3일=1년)",
                 "대운수(반올림)": su, "대운수_참고": "대운수 반올림·절사 방식, 만/세는 나이 표기는 학파·만세력마다 다름",
                 "대운": steps}

    ry = a.ref_year or datetime.now().year
    cur = None
    if daeun:
        for st in daeun["대운"]:
            if st["시작연도(약)"] <= ry < st["시작연도(약)"] + 10:
                cur = st
    base_rel = set(relations(pillars))
    seun = []
    for yy in range(ry - 1, ry + 10):
        i = (yy - 4) % 60
        s, b = STEMS[i % 10], BRANCHES[i % 12]
        rel = [r for r in relations(pillars + [("세운", s, b)]) if "세운" in r or r not in base_rel]
        seun.append({"연도": yy, "간지": gz(s, b), "천간": s, "지지": b, "천간십성": ten_god(ds, s),
                     "지지십성": ten_god(ds, MAIN_QI[b]), "12운성": stage(ds, b), "원국과의 관계": rel})

    fmt = lambda t: t.strftime("%Y-%m-%d %H:%M")
    return {
        "입력": {
            "원입력": f"{a.date} ({'음력' + (' 윤달' if a.leap else '') if a.calendar == 'lunar' else '양력'}) {'시각미상' if unknown else a.time}",
            "양력환산": solar_date, "출생지": place, "경도": lon, "표준시(UTC+)": std, "서머타임": "적용(+1h)" if dst else "없음",
            "성별": {"M": "남", "F": "여"}.get(a.gender, "미상"),
            "UTC": fmt(utc), "북경시(절기비교용)": fmt(bj), "평균태양시": fmt(lmt), "균시차(분)": round(e, 1), "진태양시": fmt(tst),
            "시주 판정 기준": "진태양시(균시차 포함)" if a.solar_time == "true" else "평균태양시(경도보정)",
            "자시 학파": "조자시(23시부터 다음 날 일주)" if a.zi_school == "jo" else "야자시(23시는 당일 일주 유지)",
            "직전 절입": f"{JIE_KO.get(pj.getName(), pj.getName())} {fmt(pjt)}(북경시)",
            "다음 절입": f"{JIE_KO.get(nj.getName(), nj.getName())} {fmt(njt)}(북경시)",
            "기준연도": ry,
        },
        "원국": rows,
        "다른자시학파_일주": gz(*alt_day) if alt_day else None,
        "오행_8글자": cnt, "오행_지장간가중": wt, "십성분포": tens,
        "신강약_재료": {
            "일간": f"{ds}({ko(ds)}) {de}{'양' if STEM_YANG[ds] else '음'}",
            "득령": STEM_EL[MAIN_QI[mb]] in sup, "득지": STEM_EL[MAIN_QI[db]] in sup, "득세": deuk_se,
            "생조": s_sup, "극설": s_dr,
            "주의": "참고용 수치. 최종 판정은 합·충으로 인한 오행 변화, 투간·통근, 조후를 함께 보고 학파별로 논증할 것",
        },
        "합충형파해": relations(pillars),
        "신살": shinsal(yb, ds, db, pillars),
        "공망": kongmang(ds, db),
        "대운": daeun, "현재대운": cur, "세운": seun, "경고": warn,
    }


def print_text(r):
    i = r["입력"]
    print("=" * 60 + "\n만세력 계산 결과\n" + "=" * 60)
    for k, v in i.items():
        print(f"- {k}: {v}")
    print("\n[원국] " + " ".join(p["간지"] for p in r["원국"]))
    print("\n| 주 | 간지 | 천간십성 | 지지십성 | 지장간 | 12운성(일간) | 12운성(자좌) |\n|---|---|---|---|---|---|---|")
    for p in r["원국"]:
        hid = " ".join(f"{h['간']}{h['일수']}({h['십성']})" for h in p["지장간"])
        print(f"| {p['주']} | {p['간지']} | {p['천간십성']} | {p['지지십성']} | {hid} | {p['12운성_일간']} | {p['12운성_자좌']} |")
    if r["다른자시학파_일주"]:
        print(f"\n※ 다른 자시 학파 적용 시 일주: {r['다른자시학파_일주']}")
    c, w = r["오행_8글자"], r["오행_지장간가중"]
    print("\n[오행 8글자] " + ", ".join(f"{e}({EL_KO[e]}) {c[e]}" for e in ELS))
    print("[오행 지장간가중] " + ", ".join(f"{e}({EL_KO[e]}) {w[e]}" for e in ELS))
    print("[십성 분포] " + ", ".join(f"{k} {v}" for k, v in r["십성분포"].items()))
    s = r["신강약_재료"]
    print(f"\n[신강·신약 판정 재료]\n- 일간: {s['일간']}\n- 득령: {s['득령']} / 득지: {s['득지']} / 득세: {s['득세']}")
    print(f"- 휴리스틱 점수: 생조 {s['생조']} vs 극설 {s['극설']} (월지3·일지1.5·기타1 가중)\n- 주의: {s['주의']}")
    print("\n[합·충·형·파·해] " + ("; ".join(r["합충형파해"]) or "없음"))
    print("[신살] " + ("; ".join(r["신살"]) or "없음"))
    print("[공망] " + r["공망"])
    du = r["대운"]
    if du:
        print(f"\n[대운] {du['방향']} ({du['근거']}), {du['기준절기까지']}, 대운수 {du['대운수(반올림)']}")
        print("  ※ " + du["대운수_참고"])
        for st in du["대운"]:
            print(f"  {st['시작나이(만, 대운수 기준)']:>3}세({st['시작연도(약)']}~) {st['간지']} {st['천간십성']}/{st['지지십성']} {st['12운성']}")
        if r["현재대운"]:
            print(f"  → {i['기준연도']}년 현재 대운: {r['현재대운']['간지']}")
    print(f"\n[세운 {r['세운'][0]['연도']}~{r['세운'][-1]['연도']}]")
    for sy in r["세운"]:
        print(f"  {sy['연도']} {sy['간지']} {sy['천간십성']}/{sy['지지십성']} {sy['12운성']} | {'; '.join(sy['원국과의 관계']) or '-'}")
    print("\n[계산 민감도 경고]")
    for x in r["경고"] or ["없음 (경계 조건에 걸리지 않음)"]:
        print("- " + x)


def main():
    ap = argparse.ArgumentParser(description="만세력 계산기")
    ap.add_argument("--date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--calendar", choices=["solar", "lunar"], default="solar")
    ap.add_argument("--leap", action="store_true", help="음력 윤달")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--time", help="HH:MM (24시간)")
    g.add_argument("--unknown-time", action="store_true")
    ap.add_argument("--place", help="출생 도시 (목록에 없으면 --lon)")
    ap.add_argument("--lon", type=float, help="동경 경도")
    ap.add_argument("--tz-offset", type=float, help="해외 출생: 당시 표준시 UTC 오프셋(시간)")
    ap.add_argument("--dst", action="store_true", help="서머타임 강제 적용")
    ap.add_argument("--no-dst", action="store_true", help="서머타임 강제 해제")
    ap.add_argument("--gender", choices=["M", "F"])
    ap.add_argument("--solar-time", choices=["mean", "true"], default="mean")
    ap.add_argument("--zi-school", choices=["ya", "jo"], default="ya")
    ap.add_argument("--ref-year", type=int)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.time and not a.unknown_time:
        ap.error("--time 또는 --unknown-time 중 하나가 필요합니다")
    r = compute(a)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print_text(r)


if __name__ == "__main__":
    main()
