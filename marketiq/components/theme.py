from __future__ import annotations

import streamlit as st


MARKETIQ_CSS = r"""
<style>
:root {
  --miq-navy: #14243A;
  --miq-blue: #2563EB;
  --miq-bg: #F7F9FC;
  --miq-teal: #0F766E;
  --miq-muted: #64748B;
  --miq-border: #E2E8F0;
}
html, body, [class*="css"] { font-family: 'DM Sans', Inter, ui-sans-serif, system-ui, -apple-system, sans-serif; }
[data-testid="stAppViewContainer"] { background: var(--miq-bg); }
[data-testid="stHeader"] { background: rgba(247,249,252,0.92); }
[data-testid="stMainBlockContainer"] { max-width: 1500px; padding-top: 1.25rem; padding-bottom: 3rem; }
[data-testid="stSidebar"] { background: var(--miq-navy); border-right: 1px solid rgba(255,255,255,.08); }
[data-testid="stSidebar"] > div:first-child { background: var(--miq-navy); }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #CBD5E1; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color: #E2E8F0; font-weight: 600; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] { color: #DCE5F2; border-radius: 10px; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover { background: rgba(255,255,255,.09); color: #fff; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] { border: 1px solid rgba(255,255,255,.18); background: transparent; color: #E2E8F0; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover { border-color: #93C5FD; color: white; }
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-testid="stDateInput"] [data-baseweb="input"] { background: #20344F; border-color: #41536B; color: #F8FAFC; }
[data-testid="stSidebar"] input { color: #F8FAFC !important; }
[data-testid="stSidebar"] [data-baseweb="tag"] { background: #2563EB; }
h1, h2, h3 { font-family: 'Manrope', 'DM Sans', sans-serif; color: var(--miq-navy); letter-spacing: -0.025em; }
h1 { font-weight: 800; }
h2 { font-weight: 750; }
h3 { font-weight: 700; }
p, li { color: #475569; }
[data-testid="stButton"] > button,
[data-testid="stDownloadButton"] > button {
  border-radius: 10px; font-weight: 650; min-height: 2.6rem; transition: .15s ease;
}
[data-testid="stButton"] > button[kind="primary"],
[data-testid="stDownloadButton"] > button[kind="primary"] {
  background: var(--miq-blue); border: 1px solid var(--miq-blue); color: white;
}
[data-testid="stButton"] > button[kind="primary"]:hover,
[data-testid="stDownloadButton"] > button[kind="primary"]:hover { background: #1D4ED8; border-color: #1D4ED8; box-shadow: 0 6px 16px rgba(37,99,235,.18); }
[data-testid="stButton"] > button:focus-visible,
[data-testid="stPageLink-NavLink"]:focus-visible { outline: 3px solid rgba(37,99,235,.4); outline-offset: 2px; }
[data-testid="stDataFrame"] { border: 1px solid var(--miq-border); border-radius: 12px; overflow: hidden; }
[data-testid="stPlotlyChart"] { background: #fff; border: 1px solid #E8EDF4; border-radius: 16px; padding: .25rem .25rem 0; box-shadow: 0 4px 16px rgba(20,36,58,.035); }
[data-testid="stExpander"] { background: #fff; border: 1px solid var(--miq-border); border-radius: 12px; }
div[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border:1px solid #E4EAF1; border-radius:16px; padding:.8rem 1rem; box-shadow:0 4px 15px rgba(20,36,58,.035); }
[data-testid="stAlert"] { border-radius: 12px; }
[data-testid="stMetric"] { background: white; border: 1px solid var(--miq-border); padding: 14px 16px; border-radius: 14px; box-shadow: 0 4px 12px rgba(20,36,58,.035); }
[data-testid="stMetricLabel"] p { color: #64748B; font-weight: 600; }
[data-testid="stMetricValue"] { color: var(--miq-navy); font-family: 'Manrope', sans-serif; }
.miq-logo { display: flex; align-items: center; gap: 10px; font-family: 'Manrope', sans-serif; font-weight: 800; font-size: 1.2rem; color: var(--miq-navy); letter-spacing: -.04em; }
.miq-logo-mark { width: 34px; height: 34px; border-radius: 10px; background: var(--miq-blue); display: inline-flex; align-items: center; justify-content: center; color: white; box-shadow: 0 5px 12px rgba(37,99,235,.22); }
.miq-logo-mark svg { width: 20px; height: 20px; }
.sidebar-logo { color: #fff; margin: .3rem 0 1.4rem; }
.sidebar-logo .miq-logo-mark { background: #2F70FF; }
.sidebar-section-label { color: #91A4BD; font-size: .68rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; margin: .8rem 0 .45rem; }
.sidebar-active { color: #fff; background: rgba(37,99,235,.22); border: 1px solid rgba(147,197,253,.2); border-radius: 10px; padding: .57rem .72rem; margin: .22rem 0; font-weight: 700; display: flex; gap: .62rem; align-items: center; }
.sidebar-active span:first-child { color: #93C5FD; width: 1.1rem; text-align: center; }
.page-topline { display:flex; justify-content:space-between; align-items:center; gap:1rem; border-bottom:1px solid #E5EAF1; padding: .25rem 0 .9rem; margin: 0 0 1.45rem; }
.page-eyebrow { color:#2563EB; font-size:.72rem; font-weight:800; text-transform:uppercase; letter-spacing:.11em; margin-bottom:.25rem; }
.page-title { font-family:'Manrope',sans-serif; color:#14243A; font-weight:800; letter-spacing:-.035em; font-size:1.58rem; line-height:1.2; }
.page-subtitle { color:#64748B; font-size:.93rem; margin-top:.28rem; }
.dataset-pill { white-space:nowrap; color:#0F766E; background:#ECFDF5; border:1px solid #C6F0E3; border-radius:999px; padding:.42rem .7rem; font-size:.77rem; font-weight:700; }
.miq-kpi-card { background:#fff; min-height:135px; border:1px solid #E4EAF1; border-radius:16px; padding:17px 18px 15px; box-shadow:0 5px 18px rgba(20,36,58,.045); position:relative; overflow:hidden; }
.miq-kpi-card:before { content:''; position:absolute; width:4px; left:0; top:14px; bottom:14px; background:#2563EB; border-radius:0 4px 4px 0; }
.miq-kpi-card .kpi-label { color:#64748B; font-size:.78rem; font-weight:700; letter-spacing:.01em; margin-bottom:.65rem; }
.miq-kpi-card .kpi-value { color:#14243A; font-family:'Manrope',sans-serif; font-size:1.48rem; line-height:1.15; letter-spacing:-.03em; font-weight:800; white-space:nowrap; }
.miq-kpi-card .kpi-helper { color:#94A3B8; font-size:.73rem; margin-top:.52rem; }
.miq-kpi-card .kpi-delta { font-size:.76rem; font-weight:700; margin-top:.5rem; }
.kpi-positive { color:#0F766E; } .kpi-negative { color:#DC2626; } .kpi-neutral { color:#64748B; }
.section-heading { display:flex; justify-content:space-between; align-items:flex-end; gap:1rem; margin:1.25rem 0 .7rem; }
.section-heading h2 { margin:0; font-size:1.18rem; }
.section-heading p { margin:.2rem 0 0; font-size:.82rem; color:#64748B; }
.miq-panel { background:#fff; border:1px solid #E4EAF1; border-radius:16px; padding:1.05rem 1.2rem; box-shadow:0 4px 15px rgba(20,36,58,.035); }
.insight-card { display:flex; gap:.75rem; align-items:flex-start; background:#fff; border:1px solid #E4EAF1; border-radius:13px; padding:.85rem 1rem; margin:.35rem 0; }
.insight-icon { color:#2563EB; background:#EFF6FF; min-width:1.65rem; height:1.65rem; display:flex; align-items:center; justify-content:center; border-radius:8px; font-weight:800; }
.insight-text { color:#334155; font-size:.89rem; line-height:1.45; }
.hero-wrap { padding: 2.3rem 0 1.6rem; }
.hero-tag { display:inline-flex; align-items:center; gap:.45rem; background:#EFF6FF; color:#1D4ED8; padding:.42rem .75rem; border-radius:999px; font-weight:800; font-size:.72rem; letter-spacing:.08em; text-transform:uppercase; }
.hero-title { font-family:'Manrope',sans-serif; font-size:clamp(2.4rem,5.2vw,4.35rem); line-height:1.05; letter-spacing:-.055em; color:#14243A; font-weight:800; margin:1rem 0 1.05rem; max-width:790px; }
.hero-title em { color:#2563EB; font-style:normal; }
.hero-copy { color:#526174; font-size:1.08rem; line-height:1.7; max-width:670px; }
.hero-preview { background:#fff; border:1px solid #E1E8F0; border-radius:22px; padding:1rem; box-shadow:0 18px 50px rgba(20,36,58,.10); }
.preview-top { display:flex; justify-content:space-between; align-items:center; margin:.15rem .2rem .6rem; color:#14243A; font-weight:750; }
.preview-dot { display:inline-flex; align-items:center; gap:.35rem; color:#0F766E; background:#ECFDF5; border:1px solid #D1FAE5; padding:.28rem .55rem; border-radius:999px; font-size:.68rem; font-weight:800; }
.feature-card { background:#fff; border:1px solid #E4EAF1; border-radius:16px; padding:1.15rem 1.15rem 1.05rem; min-height:174px; box-shadow:0 4px 14px rgba(20,36,58,.035); }
.feature-icon { width:40px; height:40px; display:flex; align-items:center; justify-content:center; color:#2563EB; background:#EFF6FF; border-radius:12px; font-size:1.15rem; font-weight:800; margin-bottom:.75rem; }
.feature-card h3 { font-size:1rem; margin:0 0 .35rem; letter-spacing:-.015em; }
.feature-card p { font-size:.83rem; line-height:1.5; margin:0; }
.step-card { background:#fff; border:1px solid #E4EAF1; border-radius:15px; padding:1rem; min-height:142px; }
.step-number { color:#2563EB; font:800 1.05rem 'Manrope',sans-serif; }
.step-card h3 { font-size:.95rem; margin:.55rem 0 .3rem; }
.step-card p { font-size:.81rem; line-height:1.5; margin:0; }
.lauc-card { background:#14243A; color:#CBD5E1; border:1px solid #243B58; border-radius:15px; padding:1rem; min-height:132px; }
.lauc-card .math-symbol { color:#93C5FD; font:800 1.3rem 'Manrope',sans-serif; }
.lauc-card h3 { color:#fff; font-size:.92rem; margin:.3rem 0; }
.lauc-card p { color:#B8C7D9; font-size:.79rem; line-height:1.45; margin:0; }
.landing-section { padding:1.65rem 0; }
.landing-section-title { color:#14243A; font-family:'Manrope',sans-serif; font-weight:800; font-size:1.75rem; letter-spacing:-.035em; margin:.15rem 0 .55rem; }
.landing-section-copy { color:#64748B; max-width:730px; line-height:1.65; }
.team-panel { background:#fff; border:1px solid #E4EAF1; border-radius:18px; padding:1.35rem; }
.footer-box { background:#14243A; color:#CBD5E1; border-radius:20px; padding:1.5rem 1.6rem; margin-top:1.3rem; }
.footer-box h3 { color:white; margin:0 0 .35rem; font-size:1rem; }
.footer-box p { color:#CBD5E1; font-size:.82rem; margin:.25rem 0; }
.math-module { background:#fff; border:1px solid #E4EAF1; border-radius:16px; padding:1.1rem; margin:.35rem 0 .8rem; }
.math-label { color:#2563EB; text-transform:uppercase; letter-spacing:.1em; font-size:.68rem; font-weight:800; }
.math-module h3 { font-size:1.06rem; margin:.25rem 0 .6rem; }
.muted-note { color:#64748B; font-size:.82rem; line-height:1.55; }
@media (max-width: 768px) {
  [data-testid="stMainBlockContainer"] { padding: .8rem .85rem 2rem; }
  .hero-wrap { padding-top:1.2rem; }
  .hero-title { font-size:2.55rem; }
  .page-topline { align-items:flex-start; }
  .dataset-pill { white-space:normal; text-align:center; }
  .miq-kpi-card { min-height:122px; padding:14px; }
  .miq-kpi-card .kpi-value { font-size:1.25rem; }
}
</style>
"""


def inject_theme() -> None:
    st.markdown(MARKETIQ_CSS, unsafe_allow_html=True)
