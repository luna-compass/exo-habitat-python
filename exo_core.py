# -*- coding: utf-8 -*-
"""
exo_core.py — 系外惑星・生命可能性判定 計算エンジン(純粋ロジック層)
====================================================================
UIに依存しない計算モジュール。JS版 exo-habitat-lab.html と同一の数式。

科学的根拠:
- ハビタブルゾーン: Kopparapu et al. (2013)
    保守的 = 暴走温室効果(内縁)〜最大温室効果(外縁)
    楽観的 = 最近の金星(内縁)〜初期の火星(外縁)
- ESI(地球類似性指数): Schulze-Makuch et al. (2011)
    半径・密度・脱出速度・表面温度の4項目
- 平衡温度: アルベド0.3を仮定
- 総合スコアは上記を組み合わせた本ツール独自の目安
"""

import math
from dataclasses import dataclass, field

# ---------------- Kopparapu et al. (2013) 係数 ----------------
# Seff = c0 + c1*T + c2*T^2 + c3*T^3 + c4*T^4  (T = Teff - 5780, 有効範囲 2600-7200K)
KOPP = {
    "rv": (1.776,  2.136e-4, 2.533e-8, -1.332e-11, -3.097e-15),  # 最近の金星
    "rg": (1.107,  1.332e-4, 1.580e-8, -8.308e-12, -1.931e-15),  # 暴走温室効果
    "mg": (0.356,  6.171e-5, 1.698e-9, -3.198e-12, -5.575e-16),  # 最大温室効果
    "em": (0.320,  5.547e-5, 1.526e-9, -2.874e-12, -5.011e-16),  # 初期の火星
}

T_EARTH_EQ = 255.0  # 地球の平衡温度(K, アルベド0.3)


def seff_bounds(teff):
    """恒星有効温度 → 各HZ境界の実効フラックス Seff"""
    t = min(7200.0, max(2600.0, teff)) - 5780.0
    out = {}
    for k, c in KOPP.items():
        out[k] = c[0] + c[1]*t + c[2]*t*t + c[3]*t**3 + c[4]*t**4
    return out


def hz_distances(teff, L):
    """HZ境界の距離(AU)。rg_in〜mg_out が保守的、rv_in〜em_out が楽観的"""
    b = seff_bounds(teff)
    d = lambda s: math.sqrt(L / s)
    return {
        "rv_in": d(b["rv"]), "rg_in": d(b["rg"]),
        "mg_out": d(b["mg"]), "em_out": d(b["em"]),
        "seff": b,
    }


def eq_temp(L, a, albedo=0.3):
    """平衡温度(K)"""
    return 278.6 * ((1 - albedo) * L) ** 0.25 / math.sqrt(a)


def esi(R, M, teq):
    """地球類似性指数(0〜1)。R, M は地球単位"""
    rho = M / R**3
    v_esc = math.sqrt(M / R)
    term = lambda x, x0, w: (1 - abs((x - x0) / (x + x0))) ** (w / 4)
    return (term(R, 1, 0.57) * term(rho, 1, 1.07)
            * term(v_esc, 1, 0.70) * term(teq, T_EARTH_EQ, 5.58))


def star_class(teff):
    if teff < 3900: return "M型(赤色矮星)"
    if teff < 5300: return "K型(橙色矮星)"
    if teff < 6000: return "G型(太陽型)"
    return "F型(白色)"


def star_mass(L):
    """質量光度関係の粗い逆算(M☉)"""
    return L ** 0.25


def tidal_locked(L, a):
    """潮汐ロックの可能性(粗い目安)"""
    return a < 0.5 * star_mass(L) ** (1 / 3)


# ---------------- 総合評価 ----------------
@dataclass
class Result:
    total: int
    hz_score: float
    size_score: float
    esi_score: float
    star_score: float
    verdict: str
    seff: float
    teq: float
    esi_val: float
    star_cls: str
    hz: dict
    locked: bool
    notes: list = field(default_factory=list)


def evaluate(teff, L, a, R, M):
    hz = hz_distances(teff, L)
    b = hz["seff"]
    seff = L / (a * a)
    teq = eq_temp(L, a)
    e = esi(R, M, teq)
    notes = []

    # HZスコア(40)
    if b["mg"] <= seff <= b["rg"]:
        hz_sc = 40.0
        notes.append("🟢 保守的ハビタブルゾーンの内側 ✓")
    elif b["em"] <= seff <= b["rv"]:
        hz_sc = 27.0
        notes.append("🟢 楽観的ハビタブルゾーン(境界域)")
    else:
        ratio = seff / b["rv"] if seff > b["rv"] else b["em"] / seff
        hz_sc = max(0.0, 20.0 / ratio**1.5)
        notes.append("🔴 HZより内側 — 暑すぎる可能性" if seff > b["rv"]
                     else "🔴 HZより外側 — 寒すぎる可能性")

    # サイズスコア(25)
    size_sc = 25.0 * math.exp(-((R - 1) / 0.9) ** 2)
    if R < 0.8:
        size_sc *= (R / 0.8) ** 2
        notes.append("🟡 小型惑星 — 重力が弱く大気を保持しにくい")
    if R > 2.5:
        notes.append("🔴 半径2.5R⊕超 — ミニネプチューン/ガス惑星の可能性(固体表面がないかも)")
    elif R > 1.6:
        notes.append("🟡 半径1.6R⊕超 — 岩石惑星かガス惑星か境界域")
    else:
        notes.append("🟢 岩石惑星の可能性が高いサイズ")

    # ESIスコア(20)
    esi_sc = 20.0 * e

    # 恒星スコア(15)
    cls = star_class(teff)
    if teff < 3900: star_sc = 7.0
    elif teff < 5300: star_sc = 14.0
    elif teff < 6000: star_sc = 15.0
    else: star_sc = 10.0
    if teff < 3400:
        star_sc = max(3.0, star_sc - 3.0)
        notes.append("🔴 晩期M型星 — フレアによる大気剥ぎ取りのリスク")

    locked = tidal_locked(L, a)
    if locked:
        notes.append("🟡 潮汐ロックの可能性大 — 昼半球と夜半球が固定される")
    if teq > 340:
        notes.append(f"🔴 平衡温度 {teq:.0f}K — 表面はかなりの高温")
    if teq < 175:
        notes.append(f"🔴 平衡温度 {teq:.0f}K — 大気の温室効果がなければ極寒")

    total = round(hz_sc + size_sc + esi_sc + star_sc)
    if total >= 80: verdict = "非常に有望な候補 🌏"
    elif total >= 60: verdict = "興味深い候補 🔭"
    elif total >= 40: verdict = "可能性は低め 🌫"
    else: verdict = "地球型生命には厳しい環境 🌑"

    return Result(total, hz_sc, size_sc, esi_sc, star_sc, verdict,
                  seff, teq, e, cls, hz, locked, notes)


# ---------------- 実在惑星カタログ ----------------
# est: 推定値のフィールド名リスト
PRESETS = [
    dict(id="earth", name="地球(基準) — 太陽系", teff=5772, L=1.0, a=1.0, R=1.0, M=1.0, est=[]),
    dict(id="venus", name="金星 — 太陽系", teff=5772, L=1.0, a=0.723, R=0.95, M=0.815, est=[]),
    dict(id="mars", name="火星 — 太陽系", teff=5772, L=1.0, a=1.524, R=0.532, M=0.107, est=[]),
    dict(id="proxb", name="プロキシマ・ケンタウリb — 最も近い系外惑星(4.2光年)",
         teff=3042, L=0.0017, a=0.0486, R=1.1, M=1.07, est=["R"]),
    dict(id="t1e", name="TRAPPIST-1e — 7惑星系の最有力候補",
         teff=2600, L=0.000553, a=0.0293, R=0.92, M=0.69, est=[]),
    dict(id="t1f", name="TRAPPIST-1f — 同系のやや外側",
         teff=2600, L=0.000553, a=0.0385, R=1.05, M=1.04, est=[]),
    dict(id="toi700d", name="TOI-700d — TESSが見つけたHZ惑星",
         teff=3480, L=0.0233, a=0.163, R=1.19, M=1.72, est=["M"]),
    dict(id="k186f", name="ケプラー186f — 初の地球サイズHZ惑星",
         teff=3755, L=0.055, a=0.432, R=1.17, M=1.4, est=["M"]),
    dict(id="g667cc", name="グリーゼ667Cc — 三重連星系の惑星",
         teff=3700, L=0.0137, a=0.125, R=1.5, M=3.8, est=["R"]),
    dict(id="lhs1140b", name="LHS 1140b — 高密度スーパーアース",
         teff=3096, L=0.0038, a=0.0946, R=1.73, M=5.6, est=[]),
    dict(id="k452b", name="ケプラー452b — 「地球のいとこ」",
         teff=5757, L=1.21, a=1.046, R=1.63, M=5.0, est=["M"]),
    dict(id="k22b", name="ケプラー22b — 初期の有名HZ惑星",
         teff=5518, L=0.79, a=0.849, R=2.4, M=9.1, est=["M"]),
    dict(id="k218b", name="K2-18b — 大気に水蒸気を検出",
         teff=3457, L=0.023, a=0.143, R=2.61, M=8.63, est=[]),
]


def ranking():
    """カタログ全惑星のスコアランキング(list of dict)"""
    rows = []
    for p in PRESETS:
        r = evaluate(p["teff"], p["L"], p["a"], p["R"], p["M"])
        rows.append({
            "惑星": p["name"].split(" — ")[0],
            "スコア": r.total,
            "判定": r.verdict,
            "ESI": round(r.esi_val, 3),
            "平衡温度(K)": round(r.teq),
            "半径(R⊕)": p["R"],
        })
    rows.sort(key=lambda x: -x["スコア"])
    return rows
