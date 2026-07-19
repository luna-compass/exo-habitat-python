# -*- coding: utf-8 -*-
"""
app.py — EXO HABITAT LAB(Streamlit版)
========================================
起動方法:
    pip install -r requirements.txt
    streamlit run app.py

exo_core.py(計算エンジン)を import して使う。
Luna-compass と同じ Streamlit 構成なので、Streamlit Cloud で公開も可能。
"""

import math

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge
import pandas as pd
import streamlit as st

import exo_core as core

# 日本語フォント(Windows/Mac/Linux の代表的なものを順に探す)
matplotlib.rcParams["font.family"] = [
    "Yu Gothic", "Meiryo", "Hiragino Sans", "Noto Sans CJK JP", "sans-serif"]
matplotlib.rcParams["axes.unicode_minus"] = False

st.set_page_config(page_title="EXO HABITAT LAB", page_icon="🔭", layout="centered")

st.title("🔭 EXO HABITAT LAB")
st.caption("系外惑星・生命可能性判定 — Kopparapu HZ / ESI に基づく推定")

# ---------------- セッション初期化 ----------------
DEFAULTS = dict(teff=5772, logL=0.0, logA=0.0, R=1.0, logM=0.0, pname="地球(基準)")
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------------- プリセット読み込み ----------------
names = ["(選択してください)"] + [p["name"] for p in core.PRESETS]
col_a, col_b = st.columns([3, 1])
with col_a:
    sel = st.selectbox("実在の惑星カタログ", names, label_visibility="collapsed")
with col_b:
    # 明示的ボタン方式(on_changeより確実。モバイルでも安定)
    if st.button("読み込む", use_container_width=True):
        p = next((x for x in core.PRESETS if x["name"] == sel), None)
        if p:
            st.session_state.teff = p["teff"]
            st.session_state.logL = math.log10(p["L"])
            st.session_state.logA = math.log10(p["a"])
            st.session_state.R = float(p["R"])
            st.session_state.logM = math.log10(p["M"])
            st.session_state.pname = p["name"]
            st.rerun()

# ---------------- パラメータ入力 ----------------
with st.expander("⚙️ パラメータ(動かすとカスタム惑星になります)", expanded=True):
    teff = st.slider("恒星の温度 (K)", 2600, 7200, key="teff", step=10)
    logL = st.slider("恒星の明るさ log₁₀(L/L☉)", -4.0, 1.0, key="logL", step=0.01)
    logA = st.slider("軌道距離 log₁₀(AU)", -2.0, 0.7, key="logA", step=0.01)
    R = st.slider("惑星の半径 (R⊕)", 0.3, 4.0, key="R", step=0.01)
    logM = st.slider("惑星の質量 log₁₀(M⊕)", -1.3, 1.3, key="logM", step=0.01)

L = 10 ** logL
a = 10 ** logA
M = 10 ** logM
st.caption(f"L = {L:.4g} L☉ / a = {a:.4g} AU / M = {M:.3g} M⊕")

# ---------------- 評価 ----------------
r = core.evaluate(teff, L, a, R, M)

st.subheader(st.session_state.pname if st.session_state.pname else "カスタム惑星")
c1, c2 = st.columns([1, 2])
with c1:
    st.metric("生命可能性スコア", f"{r.total} / 100")
    st.markdown(f"**{r.verdict}**")
with c2:
    for label, val, mx in (("HZ", r.hz_score, 40), ("サイズ", r.size_score, 25),
                            ("ESI", r.esi_score, 20), ("恒星", r.star_score, 15)):
        st.progress(min(1.0, val / mx), text=f"{label}  {val:.0f}/{mx}")

m1, m2, m3, m4 = st.columns(4)
m1.metric("恒星タイプ", r.star_cls.split("(")[0], help=r.star_cls)
m2.metric("HZ(保守的)", f'{r.hz["rg_in"]:.3f}–{r.hz["mg_out"]:.3f} AU')
m3.metric("平衡温度", f"{r.teq:.0f} K", f"{r.teq - 273:.0f} ℃", delta_color="off")
m4.metric("ESI", f"{r.esi_val:.3f}")

for n in r.notes:
    st.markdown(n)

# ---------------- 軌道図 ----------------
st.subheader("軌道とハビタブルゾーン")
fig, ax = plt.subplots(figsize=(7, 5.2))
fig.patch.set_facecolor("#05070C")
ax.set_facecolor("#05070C")
ax.set_aspect("equal")
ax.axis("off")

a_max = max(a, r.hz["em_out"]) * 1.3
px = lambda d: 0.18 + 0.82 * math.sqrt(d / a_max)   # √スケールで見やすく

# 楽観的HZ → 保守的HZ の順に重ねる
ax.add_patch(Wedge((0, 0), px(r.hz["em_out"]), 0, 360,
                   width=px(r.hz["em_out"]) - px(r.hz["rv_in"]),
                   color="#4CAF7D", alpha=0.14))
ax.add_patch(Wedge((0, 0), px(r.hz["mg_out"]), 0, 360,
                   width=px(r.hz["mg_out"]) - px(r.hz["rg_in"]),
                   color="#4CAF7D", alpha=0.30))
for d in (r.hz["rg_in"], r.hz["mg_out"]):
    ax.add_patch(Circle((0, 0), px(d), fill=False, color="#4CAF7D",
                        alpha=0.55, lw=0.8))

# 恒星(温度で色分け)
if teff < 3400: scol = "#FF8A5C"
elif teff < 3900: scol = "#FFAB70"
elif teff < 5300: scol = "#FFCE8A"
elif teff < 6000: scol = "#FFF2C9"
else: scol = "#F2F5FF"
srad = 0.05 + 0.03 * min(1.0, L ** 0.18)
ax.add_patch(Circle((0, 0), srad * 1.9, color=scol, alpha=0.25))
ax.add_patch(Circle((0, 0), srad, color=scol))

# 軌道と惑星
orb = px(a)
ax.add_patch(Circle((0, 0), orb, fill=False, color="#E8EAEF",
                    alpha=0.4, ls=(0, (3, 4)), lw=1))
if r.total >= 80: pcol = "#7BD88F"
elif r.total >= 60: pcol = "#FFB454"
elif r.total >= 40: pcol = "#C9A96A"
else: pcol = "#FF6B6B"
prad = 0.014 + 0.012 * min(2.2, R)
ax.add_patch(Circle((orb * 0.707, orb * 0.707), prad, color=pcol, ec="#E8EAEF", lw=0.8))
ax.annotate(f"{a:.3g} AU", (orb * 0.707, orb * 0.707),
            xytext=(8, 6), textcoords="offset points",
            color="#8B93A5", fontsize=8)
ax.text(px(r.hz["mg_out"]) * 0.5, px(r.hz["mg_out"]) * 0.76, "HABITABLE ZONE",
        color="#4CAF7D", fontsize=8, alpha=0.9)

lim = 1.06
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
st.pyplot(fig)
plt.close(fig)

# ---------------- カタログランキング ----------------
st.subheader("📊 カタログ・ランキング")
df = pd.DataFrame(core.ranking())
st.dataframe(df, use_container_width=True, hide_index=True)

st.caption(
    "計算根拠: HZは Kopparapu et al. (2013)、ESIは Schulze-Makuch et al. (2011)、"
    "平衡温度はアルベド0.3を仮定。総合スコアは本ツール独自の目安であり、"
    "実際の生命可能性は大気の有無・組成など未知の要素に大きく依存します。")
