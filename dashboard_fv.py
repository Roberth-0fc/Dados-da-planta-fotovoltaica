# -*- coding: utf-8 -*-
"""
DASHBOARD DE ANÁLISE DE USINA FOTOVOLTAICA

Aplicação criada do zero com Streamlit, Pandas e Plotly.

Como executar:
    pip install -r requirements.txt
    streamlit run dashboard_fv.py

Coloque o CSV "Dados Unificados - 15min (08h as 17h) - 01-10-2023 a 31-03-2024.csv"
na mesma pasta deste arquivo ou carregue outro CSV pelo menu lateral.

Premissas utilizadas nos indicadores:
- A coluna G é apresentada como irradiância (W/m²), pois seus valores são
  compatíveis com essa grandeza. A coluna Piranometro (G) está zerada na base
  fornecida e, por isso, não é usada nos indicadores.
- A energia é estimada integrando a potência do módulo em intervalos de
  15 minutos: E = P(W) x 0,25 h / 1000.
- A irradiação é estimada integrando G em intervalos de 15 minutos:
  H = G(W/m²) x 0,25 h / 1000.
- Intervalos sem medição não são preenchidos com zero.
- Para cartões ambientais, leituras de temperatura fora de -10 a 85 °C são
  tratadas como suspeitas e ficam fora das médias. A página Análises permite
  visualizar os dados brutos e ligar/desligar esse filtro.
"""

from __future__ import annotations

import io
import html
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------

st.set_page_config(
    page_title="Usina Fotovoltaica | Dashboard",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_FILE = "Dados Unificados - 15min (08h as 17h) - 01-10-2023 a 31-03-2024.csv"
INTERVAL_HOURS = 0.25
EXPECTED_SAMPLES_PER_DAY = 37  # 08:00, 08:15, ... 17:00
TEMP_MIN_VALID = -10.0
TEMP_MAX_VALID = 85.0

MONTHS_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}
MONTHS_SHORT = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}

VARIABLE_LABELS = {
    "G": "Irradiância — G (W/m²)",
    "PV Module Voltage (V)": "Tensão do módulo fotovoltaico (V)",
    "PV Module Current (A)": "Corrente do módulo fotovoltaico (A)",
    "PV Module Power (W)": "Potência do módulo fotovoltaico (W)",
    "Temp_Solo": "Temperatura do solo (Temp_Solo)",
    "Temp_T_FVF": "Temperatura T_FVF",
    "Temp_T_Livre": "Temperatura T_Livre",
    "Temp_Ambiente": "Temperatura ambiente (°C)",
    "Suspenso": "Sensor Suspenso",
    "Sub_Inf": "Sensor Sub_Inf",
    "Sub_Mod": "Sensor Sub_Mod",
    "Sub_sup": "Sensor Sub_sup",
    "LDR": "LDR",
    "Anemometro (Vw)": "Anemômetro (Vw)",
    "Piranometro (G)": "Piranômetro (G)",
    "Prof_S_FVF": "Prof_S_FVF",
    "Prof_S_Livre": "Prof_S_Livre",
    "Umidade": "Umidade",
    "S2s_FVF": "S2s_FVF",
    "S2c_FVF": "S2c_FVF",
    "S2i_FVF": "S2i_FVF",
    "S1s_FVF": "S1s_FVF",
    "S1c_FVF": "S1c_FVF",
    "S1i_FVF": "S1i_FVF",
    "S2s_FV": "S2s_FV",
    "S2c_FV": "S2c_FV",
    "S2i_FV": "S2i_FV",
    "S1s_FV": "S1s_FV",
    "S1c_FV": "S1c_FV",
    "S1i_FV": "S1i_FV",
}

TEMP_COLUMNS = [
    c for c in [
        "Temp_Solo", "Temp_T_FVF", "Temp_T_Livre", "Temp_Ambiente",
        "Suspenso", "Sub_Inf", "Sub_Mod", "Sub_sup",
        "S2s_FVF", "S2c_FVF", "S2i_FVF", "S1s_FVF", "S1c_FVF", "S1i_FVF",
        "S2s_FV", "S2c_FV", "S2i_FV", "S1s_FV", "S1c_FV", "S1i_FV",
    ]
]

COLORS = {
    "blue": "#12A8FF",
    "cyan": "#27D3FF",
    "green": "#00D69A",
    "orange": "#FF941F",
    "purple": "#8064FF",
    "red": "#FF5277",
    "text": "#EDF5FF",
    "muted": "#9EB5D8",
    "grid": "rgba(146, 181, 225, 0.13)",
}


# -----------------------------------------------------------------------------
# ESTILO VISUAL
# -----------------------------------------------------------------------------

st.markdown(
    """
    <style>
    :root {
        --bg-0: #04112a;
        --bg-1: #071a3a;
        --bg-2: #0b2450;
        --panel: rgba(9, 27, 59, .88);
        --panel-2: rgba(13, 37, 77, .88);
        --stroke: rgba(104, 158, 226, .20);
        --text: #edf5ff;
        --muted: #a9bfdf;
        --cyan: #12a8ff;
    }

    html, body, [data-testid="stAppViewContainer"] {
        background:
          radial-gradient(ellipse at 78% 0%, rgba(24, 94, 174, .25), transparent 34%),
          radial-gradient(ellipse at 4% 34%, rgba(16, 83, 150, .16), transparent 32%),
          linear-gradient(145deg, #06142f 0%, #071a3c 52%, #031027 100%);
        color: var(--text);
    }
    [data-testid="stHeader"] { background: rgba(0,0,0,0); }
    [data-testid="stToolbar"] { right: 1rem; }
    .block-container {
        max-width: 1800px;
        padding-top: 1.15rem;
        padding-bottom: 2.4rem;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #091a3a 0%, #071630 65%, #06122a 100%);
        border-right: 1px solid rgba(113, 164, 224, .22);
    }
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.1rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #dce9ff;
    }
    [data-testid="stSidebar"] label {
        color: #dce9ff !important;
        font-weight: 600 !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background: rgba(15, 37, 75, .88) !important;
        border: 1px solid rgba(111, 161, 224, .20) !important;
        border-radius: 10px !important;
        color: white !important;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] * { color: #eff6ff !important; }
    [data-testid="stSidebar"] .stRadio label { color: #dce9ff !important; }
    [data-testid="stSidebar"] hr { border-color: rgba(125, 165, 219, .22); }

    h1, h2, h3, h4, p, label { color: var(--text); }
    h1, h2, h3 { letter-spacing: -.025em; }
    .muted { color: var(--muted); }
    .small-note { color: #9eb5d8; font-size: .82rem; }

    .brand-block {
        text-align: center;
        padding: 7px 4px 19px;
        margin-bottom: 17px;
        border-bottom: 1px solid rgba(121, 165, 224, .22);
    }
    .brand-icon {
        display: inline-flex; align-items: center; justify-content: center;
        width: 82px; height: 72px; font-size: 49px;
        margin-bottom: 5px;
        filter: drop-shadow(0 0 16px rgba(255, 174, 43, .45));
    }
    .brand-title { font-size: 1.34rem; line-height: 1.2; font-weight: 800; color: #fff; }
    .brand-sub { color: #a9bfdf; margin-top: 7px; font-size: .92rem; }
    .side-foot {
        margin-top: 24px; padding: 15px 13px; border-radius: 15px;
        background: linear-gradient(145deg, rgba(16, 46, 89, .82), rgba(7, 23, 50, .9));
        border: 1px solid rgba(119, 169, 230, .18);
        color: #dceaff; font-size: .88rem;
    }
    .side-foot strong { color: #fff; }

    .hero {
        position: relative; overflow: hidden;
        min-height: 178px; padding: 25px 28px;
        border: 1px solid rgba(122, 179, 241, .25);
        border-radius: 21px;
        background:
          radial-gradient(circle at 77% 17%, rgba(255, 201, 79, .34) 0 3%, transparent 3.5%),
          radial-gradient(ellipse at 85% 0%, rgba(72, 148, 245, .48), transparent 37%),
          linear-gradient(110deg, #09204a 0%, #0a3470 49%, #0d4b88 100%);
        box-shadow: 0 12px 34px rgba(0,0,0,.18);
        margin-bottom: 17px;
    }
    .hero:before {
        content: ""; position: absolute; right: 4%; bottom: -68px;
        width: 42%; height: 150px; transform: skewX(-20deg) rotate(-7deg);
        border: 1px solid rgba(116, 204, 255, .58); border-radius: 8px;
        background:
          repeating-linear-gradient(90deg, transparent 0 39px, rgba(120,205,255,.33) 40px 42px),
          repeating-linear-gradient(0deg, transparent 0 27px, rgba(120,205,255,.28) 28px 30px),
          linear-gradient(145deg, rgba(16, 110, 202, .86), rgba(4, 29, 79, .94));
        box-shadow: 0 0 35px rgba(0, 164, 255, .22);
        opacity: .9;
    }
    .hero:after {
        content: ""; position: absolute; right: 28%; top: -80px;
        width: 190px; height: 190px; border-radius: 50%;
        background: radial-gradient(circle, rgba(255,229,148,.95) 0 14%, rgba(255,186,55,.30) 15% 27%, transparent 62%);
        filter: blur(1px);
    }
    .hero-content { position: relative; z-index: 2; max-width: 67%; }
    .hero-title { font-size: clamp(1.55rem, 2.5vw, 2.15rem); font-weight: 850; line-height: 1.15; color: #fff; }
    .hero-title span { color: #28b7ff; }
    .hero-subtitle { color: #e0efff; font-size: .98rem; margin-top: 10px; }
    .hero-rule { width: 82px; height: 4px; border-radius: 9px; background: #12a8ff; margin-top: 18px; box-shadow: 0 0 17px rgba(18,168,255,.55); }
    .hero-weather {
        position: absolute; z-index: 3; right: 20px; top: 20px;
        width: 230px; padding: 14px 16px; border-radius: 17px;
        border: 1px solid rgba(194,221,255,.20);
        background: rgba(4, 19, 44, .67); backdrop-filter: blur(8px);
        box-shadow: 0 8px 24px rgba(0,0,0,.18);
    }
    .hero-weather-main { display:flex; align-items:center; gap:10px; }
    .hero-weather-icon { font-size: 2rem; }
    .hero-weather-value { font-size: 1.55rem; font-weight: 800; color: #fff; }
    .hero-weather-caption { color: #c5d9f4; font-size: .78rem; }
    .hero-weather-line { display:flex; justify-content:space-between; gap:8px; color:#dceaff; font-size:.78rem; margin-top:7px; }

    .metric-card {
        min-height: 122px; border-radius: 17px; padding: 15px 16px;
        background: linear-gradient(145deg, rgba(12, 36, 76, .96), rgba(6, 22, 51, .94));
        border: 1px solid rgba(99, 157, 226, .22);
        box-shadow: inset 0 1px 0 rgba(255,255,255,.035), 0 9px 24px rgba(0,0,0,.10);
        position: relative; overflow: hidden;
    }
    .metric-card:after { content:""; position:absolute; width:100px; height:100px; right:-34px; bottom:-49px; border-radius:50%; background:var(--glow, rgba(18,168,255,.15)); filter:blur(19px); }
    .metric-top { display:flex; align-items:center; gap:11px; position:relative; z-index:1; }
    .metric-icon { display:flex; align-items:center; justify-content:center; width:47px; height:47px; border-radius:50%; font-size:1.55rem; background:var(--icon-bg,rgba(18,168,255,.18)); border:1px solid var(--accent, #12a8ff); box-shadow:0 0 18px var(--glow,rgba(18,168,255,.20)); flex-shrink:0; }
    .metric-label { color:#a9c8ef; font-weight:700; font-size:.86rem; }
    .metric-value { color:#fff; font-size:clamp(1.2rem, 1.7vw, 1.65rem); font-weight:850; line-height:1.2; margin-top:5px; white-space:nowrap; }
    .metric-foot { color:#91abcF; font-size:.73rem; margin-top:7px; position:relative; z-index:1; }

    .panel {
        border: 1px solid rgba(105, 157, 224, .20);
        border-radius: 18px;
        padding: 15px 16px 12px;
        background: linear-gradient(150deg, rgba(10, 29, 64, .94), rgba(6, 20, 47, .94));
        box-shadow: 0 9px 24px rgba(0,0,0,.11);
        height: 100%;
    }
    .panel-title { color:#f4f8ff; font-size:1.04rem; font-weight:800; margin:0 0 5px; display:flex; align-items:center; gap:8px; }
    .panel-subtitle { color:#91aace; font-size:.76rem; margin-bottom:7px; }
    .env-row { display:flex; align-items:center; gap:11px; margin:13px 0; }
    .env-icon { width:36px; text-align:center; font-size:1.45rem; }
    .env-label { color:#a9bfdf; font-size:.78rem; }
    .env-value { color:#f5f9ff; font-size:1rem; font-weight:800; }
    .status-pill { display:inline-block; border-radius:20px; padding:5px 10px; font-size:.75rem; font-weight:700; background:rgba(0,214,154,.12); color:#39e6b2; border:1px solid rgba(0,214,154,.22); }
    .warning-pill { background:rgba(255,168,62,.10); color:#ffc477; border-color:rgba(255,168,62,.25); }
    .big-deviation { color:#26e6a4; font-size:2rem; font-weight:900; line-height:1.2; }
    .negative-deviation { color:#ffb14c; }
    .section-gap { height: 8px; }
    .page-heading { margin: 4px 0 14px; }
    .page-heading h2 { margin-bottom: 3px; }
    .page-heading p { color:#9fb7d9; margin-top:0; }
    .stAlert { border-radius: 13px; }
    [data-testid="stDataFrame"] { border:1px solid rgba(111,161,224,.18); border-radius:12px; overflow:hidden; }
    [data-testid="stPlotlyChart"] { border-radius: 12px; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(150deg, rgba(10, 29, 64, .94), rgba(6, 20, 47, .94));
        border: 1px solid rgba(105, 157, 224, .20) !important;
        border-radius: 18px !important; padding: 15px 16px 12px !important;
        box-shadow: 0 9px 24px rgba(0,0,0,.11);
    }
    div[data-testid="stDownloadButton"] button { border-radius: 9px; }

    @media (max-width: 1050px) {
        .hero-content { max-width: 100%; padding-right: 0; }
        .hero-weather { position:relative; right:auto; top:auto; margin-top:18px; width:min(100%, 320px); }
        .hero:before { width:60%; opacity:.4; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# FUNÇÕES DE LEITURA E TRATAMENTO
# -----------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def parse_csv_bytes(file_bytes: bytes) -> pd.DataFrame:
    """Lê CSV com separador detectado e converte números com vírgula decimal."""
    raw = pd.read_csv(io.BytesIO(file_bytes), sep=None, engine="python", encoding="utf-8-sig")
    raw.columns = [str(c).strip() for c in raw.columns]

    if "Data e Hora" not in raw.columns:
        raise ValueError("A planilha precisa ter uma coluna chamada 'Data e Hora'.")

    raw["Data e Hora"] = pd.to_datetime(
        raw["Data e Hora"].astype(str).str.strip(),
        format="%d/%m/%Y %H:%M",
        errors="coerce",
    )
    if raw["Data e Hora"].isna().all():
        raw["Data e Hora"] = pd.to_datetime(raw["Data e Hora"], dayfirst=True, errors="coerce")
    raw = raw.dropna(subset=["Data e Hora"]).copy()

    for col in raw.columns:
        if col == "Data e Hora":
            continue
        if raw[col].dtype == "object":
            cleaned = (
                raw[col].astype(str)
                .str.strip()
                .replace({"": np.nan, "nan": np.nan, "None": np.nan, "-": np.nan})
                .str.replace(",", ".", regex=False)
            )
            raw[col] = pd.to_numeric(cleaned, errors="coerce")
        else:
            raw[col] = pd.to_numeric(raw[col], errors="coerce")

    raw = raw.sort_values("Data e Hora").reset_index(drop=True)

    # Os dados fornecidos estão organizados em intervalos de 15 minutos.
    if "PV Module Power (W)" in raw.columns:
        raw["Energia estimada (kWh)"] = raw["PV Module Power (W)"].clip(lower=0) * INTERVAL_HOURS / 1000
    else:
        raw["Energia estimada (kWh)"] = np.nan

    if "G" in raw.columns:
        raw["Irradiação estimada (kWh/m²)"] = raw["G"].clip(lower=0) * INTERVAL_HOURS / 1000
    else:
        raw["Irradiação estimada (kWh/m²)"] = np.nan

    raw["Data"] = raw["Data e Hora"].dt.normalize()
    raw["Hora"] = raw["Data e Hora"].dt.strftime("%H:%M")
    raw["Ano"] = raw["Data e Hora"].dt.year.astype(int)
    raw["MesNum"] = raw["Data e Hora"].dt.month.astype(int)
    raw["AnoMes"] = raw["Data e Hora"].dt.to_period("M").astype(str)
    raw["Dia"] = raw["Data e Hora"].dt.day.astype(int)
    return raw


def fmt_num(value: object, decimals: int = 1, suffix: str = "") -> str:
    """Formata número no padrão brasileiro."""
    try:
        if pd.isna(value) or not np.isfinite(float(value)):
            return "—"
        number = f"{float(value):,.{decimals}f}"
        number = number.replace(",", "X").replace(".", ",").replace("X", ".")
        return f"{number}{suffix}"
    except (TypeError, ValueError):
        return "—"


def variable_label(col: str) -> str:
    if col in VARIABLE_LABELS:
        return VARIABLE_LABELS[col]
    return col


def month_label(period_text: str, include_year: bool = True) -> str:
    try:
        period = pd.Period(period_text, freq="M")
        name = MONTHS_PT[period.month]
        return f"{name} de {period.year}" if include_year else name
    except Exception:
        return str(period_text)


def date_label(value: object) -> str:
    try:
        return pd.Timestamp(value).strftime("%d/%m/%Y")
    except Exception:
        return str(value)


def get_numeric_columns(df: pd.DataFrame) -> list[str]:
    excluded = {"Ano", "MesNum", "Dia"}
    return [
        c for c in df.select_dtypes(include=[np.number]).columns
        if c not in excluded
    ]


def valid_temperature(series: pd.Series) -> pd.Series:
    return series.where(series.between(TEMP_MIN_VALID, TEMP_MAX_VALID))


def dark_figure(fig: go.Figure, height: int = 330, show_legend: bool = True) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#dceaff", family="Arial, sans-serif", size=11),
        margin=dict(l=12, r=12, t=14, b=10),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02,
            xanchor="right", x=1, font=dict(size=10),
        ) if show_legend else dict(visible=False),
        hoverlabel=dict(
            bgcolor="#0b2148", bordercolor="#2a82ca",
            font=dict(color="#ffffff", size=12),
        ),
    )
    fig.update_xaxes(
        gridcolor=COLORS["grid"], zerolinecolor=COLORS["grid"],
        linecolor="rgba(135,170,220,.2)", tickfont=dict(color="#b8cbe6"),
    )
    fig.update_yaxes(
        gridcolor=COLORS["grid"], zerolinecolor=COLORS["grid"],
        linecolor="rgba(135,170,220,.2)", tickfont=dict(color="#b8cbe6"),
    )
    return fig


def render_metric_card(icon: str, title: str, value: str, foot: str, color: str) -> None:
    st.markdown(
        f"""
        <div class="metric-card" style="--accent:{color};--icon-bg:{color}22;--glow:{color}35">
          <div class="metric-top">
            <div class="metric-icon">{icon}</div>
            <div>
              <div class="metric-label">{html.escape(title)}</div>
              <div class="metric-value">{html.escape(value)}</div>
            </div>
          </div>
          <div class="metric-foot">{html.escape(foot)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_panel_title(icon: str, title: str, subtitle: Optional[str] = None) -> None:
    sub = f'<div class="panel-subtitle">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="panel-title">{icon} {html.escape(title)}</div>{sub}',
        unsafe_allow_html=True,
    )


def solar_condition(irradiance: float) -> tuple[str, str]:
    if not np.isfinite(irradiance):
        return "🌤️", "Sem leitura de irradiância"
    if irradiance < 250:
        return "☁️", "Baixa irradiância média"
    if irradiance < 650:
        return "⛅", "Sol entre nuvens"
    return "☀️", "Alta irradiância média"


def apply_period_filters(
    df: pd.DataFrame,
    selected_year: str,
    selected_month: str,
    selected_day: str,
) -> pd.DataFrame:
    filtered = df.copy()
    if selected_year != "Todos":
        filtered = filtered[filtered["Ano"] == int(selected_year)]
    if selected_month != "Todos":
        filtered = filtered[filtered["AnoMes"] == selected_month]
    if selected_day != "Todos":
        filtered = filtered[filtered["Data"].dt.strftime("%Y-%m-%d") == selected_day]
    return filtered.copy()


def daily_energy_table(data: pd.DataFrame) -> pd.DataFrame:
    if data.empty:
        return pd.DataFrame(columns=["Data", "Energia", "Irradiacao"])
    return (
        data.groupby("Data", as_index=False)
        .agg(
            Energia=("Energia estimada (kWh)", lambda s: s.sum(min_count=1)),
            Irradiacao=("Irradiação estimada (kWh/m²)", lambda s: s.sum(min_count=1)),
        )
        .sort_values("Data")
    )


def render_hero(data: pd.DataFrame) -> None:
    irradiance = data["G"].mean() if "G" in data.columns and not data.empty else np.nan
    ambient = valid_temperature(data["Temp_Ambiente"]).mean() if "Temp_Ambiente" in data.columns and not data.empty else np.nan
    module = valid_temperature(data["Temp_T_FVF"]).mean() if "Temp_T_FVF" in data.columns and not data.empty else np.nan
    icon, condition = solar_condition(float(irradiance) if pd.notna(irradiance) else np.nan)

    if data.empty:
        period_text = "Nenhum registro no período"
    else:
        start = data["Data e Hora"].min().strftime("%d/%m/%Y")
        end = data["Data e Hora"].max().strftime("%d/%m/%Y")
        period_text = start if start == end else f"{start} até {end}"

    st.markdown(
        f"""
        <div class="hero">
          <div class="hero-content">
            <div class="hero-title">Bem-vindo ao <span>Dashboard!</span></div>
            <div class="hero-subtitle">Acompanhe e explore o desempenho da sua usina fotovoltaica.</div>
            <div class="hero-rule"></div>
            <div style="color:#aec9eb;font-size:.77rem;margin-top:12px">PERÍODO ANALISADO · {html.escape(period_text)}</div>
          </div>
          <div class="hero-weather">
            <div class="hero-weather-main">
              <div class="hero-weather-icon">{icon}</div>
              <div>
                <div class="hero-weather-value">{fmt_num(irradiance, 0, ' W/m²')}</div>
                <div class="hero-weather-caption">{html.escape(condition)}</div>
              </div>
            </div>
            <div class="hero-weather-line"><span>🌡️ Temp. ambiente</span><strong>{fmt_num(ambient, 1, ' °C')}</strong></div>
            <div class="hero-weather-line"><span>🔆 Temp. T_FVF</span><strong>{fmt_num(module, 1, ' °C')}</strong></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_main_chart(data: pd.DataFrame, chart_mode: str, selected_day: str) -> None:
    if data.empty:
        st.info("Não há dados para os filtros selecionados.")
        return

    if chart_mode == "Automático":
        if selected_day != "Todos":
            mode = "Intradiário"
        elif data["AnoMes"].nunique() == 1:
            mode = "Diário"
        else:
            mode = "Mensal"
    else:
        mode = chart_mode

    fig = go.Figure()
    if mode == "Intradiário":
        plot_data = data.dropna(subset=["PV Module Power (W)"]).copy()
        if plot_data.empty:
            st.warning("Não há leituras de potência válidas nesse período.")
            return
        if selected_day == "Todos":
            # Quando vários dias estão selecionados, mostra a média de cada horário.
            plot_data = plot_data.groupby("Hora", as_index=False)["PV Module Power (W)"].mean()
            x_values = plot_data["Hora"]
            hover = "%{x}<br>Potência média: %{y:.3f} kW<extra></extra>"
            title = "Perfil médio de potência por horário"
        else:
            plot_data = plot_data.sort_values("Data e Hora")
            x_values = plot_data["Data e Hora"]
            hover = "%{x|%d/%m %H:%M}<br>Potência: %{y:.3f} kW<extra></extra>"
            title = "Potência ao longo do dia"
        fig.add_trace(go.Scatter(
            x=x_values, y=plot_data["PV Module Power (W)"] / 1000,
            mode="lines+markers", name="Potência",
            line=dict(color=COLORS["blue"], width=3, shape="spline"),
            marker=dict(size=5, color=COLORS["cyan"]),
            fill="tozeroy", fillcolor="rgba(18,168,255,.17)",
            hovertemplate=hover,
        ))
        x_title = "Horário"
        y_title = "Potência (kW)"
    elif mode == "Diário":
        daily = daily_energy_table(data)
        fig.add_trace(go.Scatter(
            x=daily["Data"], y=daily["Energia"], mode="lines+markers",
            name="Energia diária", line=dict(color=COLORS["blue"], width=3, shape="spline"),
            marker=dict(size=6, color=COLORS["cyan"]),
            fill="tozeroy", fillcolor="rgba(18,168,255,.16)",
            hovertemplate="%{x|%d/%m/%Y}<br>Energia estimada: %{y:.3f} kWh<extra></extra>",
        ))
        title = "Geração diária no período"
        x_title = "Data"
        y_title = "Energia estimada (kWh)"
    else:
        monthly = data.groupby("AnoMes", as_index=False).agg(
            Energia=("Energia estimada (kWh)", "sum")
        ).sort_values("AnoMes")
        monthly["Mês"] = monthly["AnoMes"].map(lambda x: month_label(x, include_year=True))
        fig.add_trace(go.Bar(
            x=monthly["Mês"], y=monthly["Energia"], name="Energia mensal",
            marker=dict(color=COLORS["blue"], line=dict(color=COLORS["cyan"], width=1)),
            hovertemplate="%{x}<br>Energia estimada: %{y:.2f} kWh<extra></extra>",
        ))
        title = "Energia acumulada por mês"
        x_title = "Mês"
        y_title = "Energia estimada (kWh)"

    fig.update_layout(title=dict(text=title, x=0.02, font=dict(size=15, color="#f1f6ff")))
    fig.update_xaxes(title=x_title)
    fig.update_yaxes(title=y_title, rangemode="tozero")
    dark_figure(fig, height=335, show_legend=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "responsive": True})


def render_period_comparison(df_all: pd.DataFrame, data_scope: pd.DataFrame, selected_month: str) -> None:
    fig = go.Figure()
    if selected_month != "Todos":
        current_period = pd.Period(selected_month, freq="M")
        previous_key = str(current_period - 1)
        current_data = df_all[df_all["AnoMes"] == selected_month]
        previous_data = df_all[df_all["AnoMes"] == previous_key]
        current_daily = daily_energy_table(current_data)
        previous_daily = daily_energy_table(previous_data)

        if not previous_daily.empty:
            previous_daily["Dia"] = previous_daily["Data"].dt.day
            fig.add_trace(go.Bar(
                x=previous_daily["Dia"], y=previous_daily["Energia"],
                name=month_label(previous_key, False),
                marker_color="rgba(124,145,179,.48)",
                hovertemplate="Dia %{x}<br>%{y:.2f} kWh<extra></extra>",
            ))
        if not current_daily.empty:
            current_daily["Dia"] = current_daily["Data"].dt.day
            fig.add_trace(go.Bar(
                x=current_daily["Dia"], y=current_daily["Energia"],
                name=month_label(selected_month, False),
                marker_color=COLORS["blue"],
                hovertemplate="Dia %{x}<br>%{y:.2f} kWh<extra></extra>",
            ))
        chart_title = f"Comparativo diário · {month_label(selected_month)}"
        fig.update_xaxes(title="Dia do mês", dtick=2)
    else:
        monthly = data_scope.groupby("AnoMes", as_index=False).agg(
            Energia=("Energia estimada (kWh)", "sum")
        ).sort_values("AnoMes")
        monthly["Mês"] = monthly["AnoMes"].map(lambda x: month_label(x, True))
        fig.add_trace(go.Bar(
            x=monthly["Mês"], y=monthly["Energia"], name="Energia estimada",
            marker=dict(color=COLORS["blue"], line=dict(color=COLORS["cyan"], width=1)),
            hovertemplate="%{x}<br>%{y:.2f} kWh<extra></extra>",
        ))
        chart_title = "Comparativo mensal do período"
        fig.update_xaxes(title="Mês", tickangle=-25)

    if not fig.data:
        st.info("Não há dados suficientes para montar o comparativo.")
        return
    fig.update_layout(
        title=dict(text=chart_title, x=0.02, font=dict(size=15, color="#f1f6ff")),
        barmode="group",
    )
    fig.update_yaxes(title="Energia estimada (kWh)", rangemode="tozero")
    dark_figure(fig, height=335, show_legend=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "responsive": True})


def render_gauge_panel(scope: pd.DataFrame) -> None:
    n_days = max(scope["Data"].nunique(), 1)
    expected = n_days * EXPECTED_SAMPLES_PER_DAY

    def coverage(col: str, clean_temp: bool = False) -> float:
        if col not in scope.columns:
            return 0.0
        series = scope[col]
        if clean_temp:
            series = valid_temperature(series)
        return float(np.clip(series.notna().sum() / expected * 100, 0, 100))

    values = [
        ("Potência", coverage("PV Module Power (W)"), COLORS["blue"]),
        ("Irradiância", coverage("G"), COLORS["green"]),
        ("Temperatura", coverage("Temp_Ambiente", clean_temp=True), COLORS["orange"]),
    ]
    cols = st.columns(3)
    for i, (label, value, color) in enumerate(values):
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=value,
            number={"suffix": "%", "font": {"size": 19, "color": "#f3f8ff"}},
            title={"text": label, "font": {"size": 11, "color": "#dbe9ff"}},
            gauge={
                "axis": {"range": [0, 100], "visible": False},
                "bar": {"color": color, "thickness": .24},
                "bgcolor": "rgba(70,98,143,.18)",
                "borderwidth": 0,
                "steps": [{"range": [0, 100], "color": "rgba(88,119,167,.16)"}],
            },
        ))
        dark_figure(fig, height=145, show_legend=False)
        fig.update_layout(margin=dict(l=5, r=5, t=19, b=0))
        with cols[i]:
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "responsive": True})


def render_environment_panel(scope: pd.DataFrame) -> None:
    irradiance = scope["G"].mean() if "G" in scope.columns else np.nan
    ambient = valid_temperature(scope["Temp_Ambiente"]).mean() if "Temp_Ambiente" in scope.columns else np.nan
    module = valid_temperature(scope["Temp_T_FVF"]).mean() if "Temp_T_FVF" in scope.columns else np.nan
    wind = scope["Anemometro (Vw)"].mean() if "Anemometro (Vw)" in scope.columns else np.nan
    icon, condition = solar_condition(float(irradiance) if pd.notna(irradiance) else np.nan)

    st.markdown(
        f"""
        <div class="env-row"><div class="env-icon">{icon}</div><div><div class="env-label">Irradiância média · {html.escape(condition)}</div><div class="env-value">{fmt_num(irradiance, 1, ' W/m²')}</div></div></div>
        <div class="env-row"><div class="env-icon">🌡️</div><div><div class="env-label">Temperatura ambiente*</div><div class="env-value">{fmt_num(ambient, 1, ' °C')}</div></div></div>
        <div class="env-row"><div class="env-icon">🔆</div><div><div class="env-label">Temperatura T_FVF*</div><div class="env-value">{fmt_num(module, 1, ' °C')}</div></div></div>
        <div class="env-row"><div class="env-icon">💨</div><div><div class="env-label">Anemômetro (Vw)</div><div class="env-value">{fmt_num(wind, 2)}</div></div></div>
        <div class="small-note">*Média sem leituras fora da faixa de -10 a 85 °C.</div>
        """,
        unsafe_allow_html=True,
    )


def render_generation_deviation(df_all: pd.DataFrame, scope: pd.DataFrame, selected_day: str) -> None:
    daily_scope = daily_energy_table(scope).dropna(subset=["Energia"])
    if daily_scope.empty:
        st.markdown('<div class="big-deviation">—</div><div class="small-note">Sem dados para calcular a referência.</div>', unsafe_allow_html=True)
        return

    if selected_day != "Todos":
        target_date = pd.Timestamp(selected_day)
        target_rows = daily_scope[daily_scope["Data"] == target_date]
        target_energy = float(target_rows["Energia"].iloc[0]) if not target_rows.empty else np.nan
        same_month = df_all[df_all["Data"].dt.to_period("M") == target_date.to_period("M")]
        reference = daily_energy_table(same_month)["Energia"].median()
        description = f"Comparação do dia com a mediana diária de {MONTHS_PT[target_date.month]}"
    else:
        target_energy = float(daily_scope["Energia"].mean())
        reference = float(daily_scope["Energia"].median())
        description = "Média diária do período em relação à mediana diária do próprio período"

    if pd.isna(reference) or reference <= 0 or pd.isna(target_energy):
        st.markdown('<div class="big-deviation">—</div><div class="small-note">Referência indisponível ou igual a zero.</div>', unsafe_allow_html=True)
        return

    deviation = (target_energy / reference - 1) * 100
    class_name = "big-deviation" if deviation >= 0 else "big-deviation negative-deviation"
    arrow = "↑" if deviation >= 0 else "↓"
    status = "Acima da referência" if deviation >= 0 else "Abaixo da referência"
    st.markdown(
        f"""
        <div class="{class_name}">{deviation:+.1f}% {arrow}</div>
        <div style="color:#b9cce8;font-size:.78rem;margin-top:5px">{html.escape(description)}</div>
        <div style="color:#e9f3ff;font-size:.90rem;font-weight:700;margin-top:12px">{status}</div>
        <div class="small-note" style="margin-top:4px">Valor analisado: {fmt_num(target_energy, 2, ' kWh/dia')} · Referência: {fmt_num(reference, 2, ' kWh/dia')}</div>
        """,
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------------
# PÁGINAS DO DASHBOARD
# -----------------------------------------------------------------------------

def overview_page(
    df_all: pd.DataFrame,
    scope: pd.DataFrame,
    selected_year: str,
    selected_month: str,
    selected_day: str,
) -> None:
    render_hero(scope)

    energy = scope["Energia estimada (kWh)"].sum(min_count=1)
    irradiance = scope["G"].mean() if "G" in scope.columns else np.nan
    avg_power = scope["PV Module Power (W)"].mean() / 1000 if "PV Module Power (W)" in scope.columns else np.nan
    total_energy = df_all["Energia estimada (kWh)"].sum(min_count=1)
    n_days = scope["Data"].nunique()

    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        render_metric_card("⚡", "Energia no período", fmt_num(energy, 2, " kWh"), f"Estimativa para {n_days} dia(s)", COLORS["blue"])
    with c2:
        render_metric_card("☀️", "Irradiância média", fmt_num(irradiance, 1, " W/m²"), "Média das leituras válidas de G", COLORS["orange"])
    with c3:
        render_metric_card("◉", "Potência média", fmt_num(avg_power, 3, " kW"), "Média da potência medida no módulo", COLORS["green"])
    with c4:
        render_metric_card("▥", "Energia total da base", fmt_num(total_energy, 2, " kWh"), "Soma estimada de todos os registros", COLORS["purple"])

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)
    chart_col, compare_col = st.columns([1.55, 1], gap="medium")
    with chart_col:
        with st.container(border=True):
            render_panel_title("📈", "Geração ao longo do período", "Escolha a granularidade para visualizar a evolução")
            chart_mode = st.radio(
                "Granularidade do gráfico",
                ["Automático", "Intradiário", "Diário", "Mensal"],
                horizontal=True,
                label_visibility="collapsed",
                key="overview_chart_mode",
            )
            render_main_chart(scope, chart_mode, selected_day)
    with compare_col:
        with st.container(border=True):
            render_panel_title("📊", "Comparativo de geração", "Energia estimada por dia ou por mês")
            render_period_comparison(df_all, scope, selected_month)

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)
    g1, g2, g3 = st.columns([1.22, 1.05, 0.92], gap="medium")
    with g1:
        with st.container(border=True):
            render_panel_title("📊", "Qualidade dos registros", "Percentual de amostras válidas em relação às 37 esperadas por dia")
            render_gauge_panel(scope)
    with g2:
        with st.container(border=True):
            render_panel_title("🌤️", "Condições ambientais", "Resumo das medições no período")
            render_environment_panel(scope)
    with g3:
        with st.container(border=True):
            render_panel_title("📉", "Variação da geração", "Comparação com uma referência mediana")
            render_generation_deviation(df_all, scope, selected_day)

    st.caption(
        "A energia e a irradiação são estimativas calculadas para intervalos de 15 minutos. "
        "Leituras ausentes não são substituídas por zero; por isso, períodos com falhas de medição "
        "podem apresentar totais inferiores ao valor real."
    )


def analysis_page(scope: pd.DataFrame, numeric_columns: list[str]) -> None:
    st.markdown(
        '<div class="page-heading"><h2>🔬 Análises detalhadas</h2><p>Explore qualquer variável numérica da planilha, observe sua evolução e consulte as estatísticas.</p></div>',
        unsafe_allow_html=True,
    )
    if not numeric_columns:
        st.warning("Não foram encontradas colunas numéricas para analisar.")
        return

    defaults = "PV Module Power (W)" if "PV Module Power (W)" in numeric_columns else numeric_columns[0]
    top1, top2, top3 = st.columns([1.5, 1, 1])
    with top1:
        variable = st.selectbox(
            "Variável para analisar",
            numeric_columns,
            index=numeric_columns.index(defaults),
            format_func=variable_label,
        )
    with top2:
        resolution = st.selectbox("Resolução", ["Dados de 15 min", "Média horária", "Média diária", "Média mensal"])
    with top3:
        show_raw_extremes = st.checkbox("Manter valores extremos", value=True, help="Desmarque para ocultar valores de temperatura acima de 80 °C nesta análise.")

    data = scope[["Data e Hora", "Data", "Hora", "AnoMes", variable]].copy()
    data[variable] = pd.to_numeric(data[variable], errors="coerce")
    is_temperature = variable in TEMP_COLUMNS
    removed_count = 0
    if is_temperature and not show_raw_extremes:
        before = data[variable].notna().sum()
        data[variable] = data[variable].where(data[variable].between(TEMP_MIN_VALID, TEMP_MAX_VALID))
        removed_count = int(before - data[variable].notna().sum())

    data = data.dropna(subset=[variable]).copy()
    if data.empty:
        st.warning("A variável não possui valores válidos no período selecionado.")
        return

    if resolution == "Dados de 15 min":
        plot_data = data
        x = "Data e Hora"
        y = variable
        agg_label = "Leitura"
    elif resolution == "Média horária":
        plot_data = data.set_index("Data e Hora").resample("h")[variable].mean().dropna().reset_index()
        x = "Data e Hora"
        y = variable
        agg_label = "Média horária"
    elif resolution == "Média diária":
        plot_data = data.groupby("Data", as_index=False)[variable].mean()
        x = "Data"
        y = variable
        agg_label = "Média diária"
    else:
        plot_data = data.groupby("AnoMes", as_index=False)[variable].mean().sort_values("AnoMes")
        plot_data["Mês"] = plot_data["AnoMes"].map(lambda v: month_label(v, True))
        x = "Mês"
        y = variable
        agg_label = "Média mensal"

    mean_value = data[variable].mean()
    min_value = data[variable].min()
    max_value = data[variable].max()
    std_value = data[variable].std()
    valid_count = int(data[variable].notna().sum())
    missing_count = int(scope[variable].isna().sum()) if variable in scope.columns else 0

    stat_cols = st.columns(5)
    stat_items = [
        ("Média", fmt_num(mean_value, 2)),
        ("Mínimo", fmt_num(min_value, 2)),
        ("Máximo", fmt_num(max_value, 2)),
        ("Desvio padrão", fmt_num(std_value, 2)),
        ("Leituras válidas", f"{valid_count:,}".replace(",", ".")),
    ]
    for col, (label, value) in zip(stat_cols, stat_items):
        with col:
            st.markdown(
                f'<div class="metric-card" style="min-height:90px"><div class="metric-label">{html.escape(label)}</div><div class="metric-value">{html.escape(value)}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)
    chart_col, info_col = st.columns([1.8, 1], gap="medium")
    with chart_col:
        with st.container(border=True):
            render_panel_title("📈", f"{variable_label(variable)}", f"{agg_label} · {len(plot_data):,} pontos exibidos".replace(",", "."))
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=plot_data[x], y=plot_data[y], mode="lines",
                name=variable_label(variable),
                line=dict(color=COLORS["blue"], width=2, shape="linear"),
                fill="tozeroy" if resolution != "Dados de 15 min" else None,
                fillcolor="rgba(18,168,255,.12)",
                connectgaps=False,
                hovertemplate="%{x}<br>Valor: %{y:.3f}<extra></extra>",
            ))
            fig.update_layout(title=dict(text="Evolução da variável", x=.02, font=dict(size=15, color="#f1f6ff")))
            fig.update_yaxes(title=variable_label(variable))
            dark_figure(fig, height=420, show_legend=False)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "responsive": True})
    with info_col:
        with st.container(border=True):
            render_panel_title("🧾", "Informações da análise")
            st.markdown(
            f"""
            <div class="env-row"><div class="env-icon">📍</div><div><div class="env-label">Variável</div><div class="env-value" style="font-size:.9rem">{html.escape(variable_label(variable))}</div></div></div>
            <div class="env-row"><div class="env-icon">✅</div><div><div class="env-label">Leituras válidas</div><div class="env-value">{valid_count:,}</div></div></div>
            <div class="env-row"><div class="env-icon">⚠️</div><div><div class="env-label">Valores ausentes no período</div><div class="env-value">{missing_count:,}</div></div></div>
            <div class="env-row"><div class="env-icon">📐</div><div><div class="env-label">Resolução escolhida</div><div class="env-value" style="font-size:.9rem">{html.escape(resolution)}</div></div></div>
            """.replace(",", "."),
            unsafe_allow_html=True,
        )
            if is_temperature:
                st.markdown(
                    '<div class="small-note">A planilha apresenta algumas leituras de temperatura acima de 80 °C. Elas podem ser mantidas como valores brutos ou ocultadas nesta análise.</div>',
                    unsafe_allow_html=True,
                )
            if variable == "Piranometro (G)" and data[variable].abs().max() == 0:
                st.warning("Esta coluna está zerada em todos os registros válidos do arquivo fornecido.")
            if is_temperature and not show_raw_extremes:
                st.markdown(f'<div class="small-note">Leituras removidas do gráfico pelo filtro: {removed_count}.</div>', unsafe_allow_html=True)

    with st.expander("Visualizar tabela de dados da variável"):
        table = data[["Data e Hora", variable]].copy()
        table["Data e Hora"] = table["Data e Hora"].dt.strftime("%d/%m/%Y %H:%M")
        st.dataframe(table, use_container_width=True, height=340, hide_index=True)
        st.download_button(
            "⬇️ Baixar dados desta análise (CSV)",
            data=table.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
            file_name="analise_variavel.csv",
            mime="text/csv",
        )


def comparison_page(df_all: pd.DataFrame, numeric_columns: list[str]) -> None:
    st.markdown(
        '<div class="page-heading"><h2>⚖️ Comparações</h2><p>Compare dois dias, meses ou anos e veja como uma variável se comportou em cada período.</p></div>',
        unsafe_allow_html=True,
    )
    compare_kind = st.radio("Comparar", ["Dias", "Meses", "Anos"], horizontal=True)

    if compare_kind == "Dias":
        period_values = sorted(df_all["Data"].dropna().dt.strftime("%Y-%m-%d").unique().tolist())
        format_period = date_label
    elif compare_kind == "Meses":
        period_values = sorted(df_all["AnoMes"].dropna().unique().tolist())
        format_period = lambda x: month_label(x, True)
    else:
        period_values = sorted(df_all["Ano"].dropna().astype(int).unique().tolist())
        period_values = [str(x) for x in period_values]
        format_period = lambda x: x

    if len(period_values) < 2:
        st.info("A base precisa conter pelo menos dois períodos para realizar uma comparação.")
        return

    defaults = [period_values[-2], period_values[-1]]
    opts1, opts2 = st.columns(2)
    with opts1:
        a = st.selectbox("Período A", period_values, index=period_values.index(defaults[0]), format_func=format_period)
    with opts2:
        b = st.selectbox("Período B", period_values, index=period_values.index(defaults[1]), format_func=format_period)

    special_variables = ["Energia estimada (kWh)", "Irradiação estimada (kWh/m²)"]
    choices = list(dict.fromkeys(special_variables + numeric_columns))
    var = st.selectbox("Variável", choices, index=0, format_func=variable_label)

    if a == b:
        st.warning("Escolha dois períodos diferentes para comparar.")
        return

    def subset_for_period(value: str) -> pd.DataFrame:
        if compare_kind == "Dias":
            return df_all[df_all["Data"].dt.strftime("%Y-%m-%d") == value].copy()
        if compare_kind == "Meses":
            return df_all[df_all["AnoMes"] == value].copy()
        return df_all[df_all["Ano"].astype(str) == value].copy()

    data_a, data_b = subset_for_period(a), subset_for_period(b)
    if data_a.empty or data_b.empty:
        st.warning("Um dos períodos escolhidos não possui registros.")
        return

    is_energy = var == "Energia estimada (kWh)"
    is_irradiation = var == "Irradiação estimada (kWh/m²)"
    is_accumulated = is_energy or is_irradiation

    def aggregate_for_comparison(period_data: pd.DataFrame, label: str) -> pd.DataFrame:
        if compare_kind == "Dias":
            x_values = period_data["Data e Hora"].dt.strftime("%H:%M")
            temp = pd.DataFrame({"x": x_values, "y": period_data[var]})
            if is_accumulated:
                result = temp.groupby("x", as_index=False)["y"].sum(min_count=1)
            else:
                result = temp.groupby("x", as_index=False)["y"].mean()
            result["x"] = pd.to_datetime(result["x"], format="%H:%M", errors="coerce")
            result = result.sort_values("x")
            result["x"] = result["x"].dt.strftime("%H:%M")
            return result
        if compare_kind == "Meses":
            if is_accumulated:
                result = period_data.groupby("Dia", as_index=False)[var].sum(min_count=1)
            else:
                result = period_data.groupby("Dia", as_index=False)[var].mean()
            result = result.rename(columns={"Dia": "x", var: "y"})
            return result.sort_values("x")
        # Comparação por ano: total ou média de cada mês do ano.
        if is_accumulated:
            result = period_data.groupby("MesNum", as_index=False)[var].sum(min_count=1)
        else:
            result = period_data.groupby("MesNum", as_index=False)[var].mean()
        result = result.rename(columns={"MesNum": "x", var: "y"})
        result["x"] = result["x"].map(lambda m: MONTHS_SHORT[int(m)])
        return result

    series_a = aggregate_for_comparison(data_a, str(a))
    series_b = aggregate_for_comparison(data_b, str(b))

    label_a = format_period(a)
    label_b = format_period(b)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=series_a["x"], y=series_a["y"], mode="lines+markers", name=label_a,
        line=dict(color=COLORS["blue"], width=3), marker=dict(size=6),
        hovertemplate="%{x}<br>%{y:.3f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=series_b["x"], y=series_b["y"], mode="lines+markers", name=label_b,
        line=dict(color=COLORS["orange"], width=3), marker=dict(size=6),
        hovertemplate="%{x}<br>%{y:.3f}<extra></extra>",
    ))
    unit = "kWh" if is_energy else ("kWh/m²" if is_irradiation else "")
    aggregation_label = "Total" if is_accumulated else "Média"
    fig.update_layout(
        title=dict(text=f"{variable_label(var)} · {aggregation_label.lower()} por intervalo", x=.02, font=dict(size=15, color="#f1f6ff")),
        xaxis_title={"Dias": "Horário", "Meses": "Dia do mês", "Anos": "Mês"}[compare_kind],
        yaxis_title=f"{aggregation_label} {unit}".strip(),
    )
    dark_figure(fig, height=445, show_legend=True)
    with st.container(border=True):
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": True, "responsive": True})

    def one_summary(data: pd.DataFrame) -> float:
        series = data[var].dropna()
        if series.empty:
            return np.nan
        return float(series.sum() if is_accumulated else series.mean())

    val_a, val_b = one_summary(data_a), one_summary(data_b)
    k1, k2, k3 = st.columns(3)
    with k1:
        render_metric_card("🔵", label_a, fmt_num(val_a, 2, f" {unit}"), aggregation_label + " no período", COLORS["blue"])
    with k2:
        render_metric_card("🟠", label_b, fmt_num(val_b, 2, f" {unit}"), aggregation_label + " no período", COLORS["orange"])
    with k3:
        if pd.notna(val_a) and val_a != 0 and pd.notna(val_b):
            variation = (val_b / val_a - 1) * 100
            value_text = fmt_num(variation, 1, "%")
        else:
            value_text = "—"
        render_metric_card("↕️", "Variação de B em relação a A", value_text, "Cálculo baseado no total ou média do período", COLORS["green"])


def about_page(df: pd.DataFrame, raw_columns: list[str]) -> None:
    st.markdown(
        '<div class="page-heading"><h2>ℹ️ Sobre o dashboard</h2><p>Origem dos dados, critérios de cálculo e observações sobre a qualidade das medições.</p></div>',
        unsafe_allow_html=True,
    )
    start = df["Data e Hora"].min()
    end = df["Data e Hora"].max()
    date_days = df["Data"].nunique()
    expected = date_days * EXPECTED_SAMPLES_PER_DAY
    duplicates = int(df["Data e Hora"].duplicated().sum())
    g_missing = int(df["G"].isna().sum()) if "G" in df.columns else 0
    piranometer_nonzero = int((df["Piranometro (G)"].fillna(0) != 0).sum()) if "Piranometro (G)" in df.columns else 0

    with st.container(border=True):
        st.markdown("### 📁 Dados carregados")
        info_cols = st.columns(4)
        infos = [
            ("Registros", f"{len(df):,}".replace(",", ".")),
            ("Dias", str(date_days)),
            ("Variáveis da planilha", str(len(raw_columns))),
            ("Amostras esperadas", f"{expected:,}".replace(",", ".")),
        ]
        for col, (label, value) in zip(info_cols, infos):
            with col:
                st.markdown(f'<div class="metric-card" style="min-height:85px"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>', unsafe_allow_html=True)
        st.markdown(
            f"**Intervalo dos dados:** {start.strftime('%d/%m/%Y %H:%M')} até {end.strftime('%d/%m/%Y %H:%M')}  \n"
            f"**Registros com horário duplicado:** {duplicates}  \n"
            f"**Valores ausentes em G:** {g_missing} ({fmt_num(g_missing / max(len(df), 1) * 100, 1, '%')})  \n"
            f"**Leituras não nulas em Piranometro (G):** {piranometer_nonzero}",
        )

    st.markdown('<div class="section-gap"></div>', unsafe_allow_html=True)
    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            render_panel_title("🧮", "Como os indicadores são calculados")
            st.markdown(
            r"""
            **Energia estimada**  
            A potência do módulo é integrada em cada intervalo de 15 minutos:

            \(E = P \times 0,25 / 1000\)

            **Irradiação estimada**  
            A coluna `G` é integrada no mesmo intervalo, considerando W/m²:

            \(H = G \times 0,25 / 1000\)

            **Comparação de geração**  
            Para um dia selecionado, a referência é a mediana da energia diária dos dias do mesmo mês. Sem um dia selecionado, compara-se a média diária do período com a mediana diária do próprio período.
            """
            )
    with right:
        with st.container(border=True):
            render_panel_title("⚠️", "Cuidados com a interpretação")
            st.markdown(
            """
            - O arquivo contém medições históricas; os valores não representam dados em tempo real.
            - A energia é uma estimativa baseada na potência medida e em intervalos de 15 minutos.
            - Lacunas de medição não são preenchidas automaticamente. A energia calculada pode ficar subestimada em períodos incompletos.
            - A coluna `Piranometro (G)` está zerada na base fornecida e não é utilizada nos indicadores.
            - A coluna `G` é utilizada como irradiância. Essa interpretação deve ser confirmada com a identificação/calibração do sensor original.
            - Leituras de temperatura fora de -10 a 85 °C são excluídas apenas dos cartões ambientais e dos indicadores de cobertura; a página Análises permite inspecionar os valores brutos.
            - Não são calculados fator de potência, disponibilidade elétrica ou eficiência de conversão, pois a planilha não fornece todos os dados necessários para isso.
            """
            )

    with st.expander("Ver colunas disponíveis no arquivo"):
        st.write(raw_columns)
        st.dataframe(df[raw_columns].head(100), use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# APLICAÇÃO PRINCIPAL
# -----------------------------------------------------------------------------

def main() -> None:
    # Cabeçalho e navegação lateral.
    st.sidebar.markdown(
        """
        <div class="brand-block">
          <div class="brand-icon">☀️🔋</div>
          <div class="brand-title">Usina<br>Fotovoltaica</div>
          <div class="brand-sub">Dashboard de Geração</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.sidebar.radio(
        "Navegação",
        ["Visão Geral", "Análises", "Comparações", "Sobre"],
        label_visibility="collapsed",
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔎 Filtros")
    uploaded = st.sidebar.file_uploader(
        "Carregar outra planilha CSV",
        type=["csv"],
        help="Por padrão, o dashboard procura o CSV original na mesma pasta deste arquivo.",
    )

    if uploaded is not None:
        file_bytes = uploaded.getvalue()
        data_source_name = uploaded.name
    else:
        default_path = Path(__file__).resolve().with_name(DATA_FILE)
        if not default_path.exists():
            st.title("Dashboard da Usina Fotovoltaica")
            st.error(
                f"Não encontrei o arquivo `{DATA_FILE}` na pasta do dashboard. "
                "Carregue a planilha CSV pelo campo no menu lateral."
            )
            st.stop()
        file_bytes = default_path.read_bytes()
        data_source_name = default_path.name

    try:
        df = parse_csv_bytes(file_bytes)
    except Exception as exc:
        st.error(f"Não foi possível ler a planilha: {exc}")
        st.stop()

    if df.empty:
        st.error("A planilha não possui registros com data e hora válidas.")
        st.stop()

    # Filtros encadeados: ano -> mês -> dia.
    available_years = sorted(df["Ano"].dropna().astype(int).unique().tolist())
    year_options = ["Todos"] + [str(y) for y in reversed(available_years)]
    default_year = str(available_years[-1]) if available_years else "Todos"
    selected_year = st.sidebar.selectbox("Ano", year_options, index=year_options.index(default_year))

    year_scope = df if selected_year == "Todos" else df[df["Ano"] == int(selected_year)]
    months_available = sorted(year_scope["AnoMes"].dropna().unique().tolist(), reverse=True)
    month_options = ["Todos"] + months_available
    default_month = months_available[0] if months_available else "Todos"
    selected_month = st.sidebar.selectbox(
        "Mês",
        month_options,
        index=month_options.index(default_month),
        format_func=lambda x: "Todos" if x == "Todos" else (month_label(x, include_year=(selected_year == "Todos"))),
    )

    month_scope = year_scope if selected_month == "Todos" else year_scope[year_scope["AnoMes"] == selected_month]
    dates_available = sorted(month_scope["Data"].dropna().dt.strftime("%Y-%m-%d").unique().tolist(), reverse=True)
    day_options = ["Todos"] + dates_available
    selected_day = st.sidebar.selectbox(
        "Dia",
        day_options,
        index=0,
        format_func=lambda x: "Todos" if x == "Todos" else date_label(x),
    )

    scope = apply_period_filters(df, selected_year, selected_month, selected_day)

    st.sidebar.markdown("---")
    st.sidebar.markdown(
        f"<div class='small-note'>Arquivo: {html.escape(data_source_name)}<br>"
        f"{len(df):,} registros · {df['Data'].nunique()} dias<br>"
        f"{df['Data e Hora'].min():%d/%m/%Y} a {df['Data e Hora'].max():%d/%m/%Y}</div>".replace(",", "."),
        unsafe_allow_html=True,
    )
    st.sidebar.markdown(
        '<div class="side-foot"><strong>⚡ UFC · Energia Sustentável</strong><br><span style="color:#a9bfdf;font-size:.78rem">Análise de dados da usina fotovoltaica</span></div>',
        unsafe_allow_html=True,
    )

    numeric_columns = get_numeric_columns(df)
    raw_columns = [c for c in df.columns if c not in {"Data", "Hora", "Ano", "MesNum", "AnoMes", "Dia", "Energia estimada (kWh)", "Irradiação estimada (kWh/m²)"}]

    if scope.empty:
        st.warning("Nenhum registro encontrado para os filtros selecionados.")
        st.stop()

    if page == "Visão Geral":
        overview_page(df, scope, selected_year, selected_month, selected_day)
    elif page == "Análises":
        analysis_page(scope, numeric_columns)
    elif page == "Comparações":
        comparison_page(df, numeric_columns)
    else:
        about_page(df, raw_columns)


if __name__ == "__main__":
    main()
