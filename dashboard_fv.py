import io
import base64
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Configuração da página
st.set_page_config(page_title="Usina Fotovoltaica | Dashboard", page_icon="☀️", layout="wide")

def obter_imagem_hero_css():
    """Lê a imagem solar opcional que deve ficar ao lado do arquivo dashboard_fv.py."""
    caminho = Path(__file__).resolve().parent / "solar_hero.jpg"
    try:
        if caminho.exists():
            conteudo = base64.b64encode(caminho.read_bytes()).decode("ascii")
            return f"url('data:image/jpeg;base64,{conteudo}')"
    except OSError:
        pass
    return ""


def aplicar_estilo_interface(tema_visual: str):
    """Aplica uma identidade visual solar em tons suaves, sem depender do tema do navegador."""
    imagem_hero = obter_imagem_hero_css()
    if tema_visual == "Claro suave":
        paleta = {
            "app_bg": "#E8EFE8",
            "sidebar_bg": "linear-gradient(180deg, #DDE9DF 0%, #E9F0E8 100%)",
            "panel": "#F5F8F2",
            "panel_alt": "#EDF3EB",
            "panel_hover": "#E4EEE5",
            "text": "#263B30",
            "muted": "#66786C",
            "border": "#D2DFD3",
            "accent": "#94B82F",
            "accent_2": "#23966B",
            "blue": "#4B9FC0",
            "shadow": "rgba(43, 75, 54, 0.10)",
            "grid": "#DCE6DC",
            "chart_paper": "#F5F8F2",
            "chart_plot": "#F0F5EE",
            "chart_text": "#30483A",
            "chart_hover": "#FFFFFF",
            "hero_bg": "linear-gradient(120deg, #DCEBDD 0%, #D6EAE3 54%, #F1EBCF 100%)",
            "hero_text": "#243B30",
            "hero_sub": "rgba(36, 59, 48, 0.82)",
            "hero_kicker_text": "#3D702F",
            "hero_kicker_bg": "rgba(255, 255, 255, 0.48)",
            "hero_orb": "rgba(80, 145, 70, 0.34)",
            "hero_sun": "#88A92B",
            "color_scheme": "light",
        }
    else:
        paleta = {
            "app_bg": "#071426",
            "sidebar_bg": "linear-gradient(180deg, #0A1930 0%, #0D203B 100%)",
            "panel": "#101F38",
            "panel_alt": "#172B49",
            "panel_hover": "#203858",
            "text": "#EBF3FF",
            "muted": "#A5B8D0",
            "border": "#284362",
            "accent": "#F7C948",
            "accent_2": "#159CF0",
            "blue": "#57C7F5",
            "shadow": "rgba(0, 0, 0, 0.28)",
            "grid": "#263F60",
            "chart_paper": "#101F38",
            "chart_plot": "#0B1A30",
            "chart_text": "#EBF3FF",
            "chart_hover": "#203858",
            "hero_bg": "radial-gradient(circle at 84% 18%, rgba(247, 201, 72, 0.22), transparent 23%), radial-gradient(circle at 70% 115%, rgba(21, 156, 240, 0.25), transparent 36%), linear-gradient(115deg, #0A1D3A 0%, #123B68 52%, #14506D 100%)",
            "hero_text": "#FFFFFF",
            "hero_sub": "rgba(235, 243, 255, 0.84)",
            "hero_kicker_text": "#FFE18A",
            "hero_kicker_bg": "rgba(4, 20, 42, 0.34)",
            "hero_orb": "rgba(247, 201, 72, 0.48)",
            "hero_sun": "#FFD45E",
            "color_scheme": "dark",
        }

    fundo_hero = (
        f"linear-gradient(90deg, rgba(3, 15, 37, .93) 0%, rgba(3, 20, 48, .78) 45%, rgba(5, 25, 55, .18) 100%), {imagem_hero} center/cover no-repeat"
        if imagem_hero else paleta["hero_bg"]
    )
    st.markdown(f"""
    <style>
    :root {{
        color-scheme: {paleta['color_scheme']};
        /* Sincroniza também as variáveis nativas do Streamlit com a paleta escolhida. */
        --background-color: {paleta['app_bg']};
        --secondary-background-color: {paleta['panel']};
        --text-color: {paleta['text']};
        --primary-color: {paleta['accent_2']};
        --fv-app-bg: {paleta['app_bg']};
        --fv-sidebar-bg: {paleta['sidebar_bg']};
        --fv-panel: {paleta['panel']};
        --fv-panel-alt: {paleta['panel_alt']};
        --fv-panel-hover: {paleta['panel_hover']};
        --fv-text: {paleta['text']};
        --fv-muted: {paleta['muted']};
        --fv-border: {paleta['border']};
        --fv-accent: {paleta['accent']};
        --fv-accent-2: {paleta['accent_2']};
        --fv-blue: {paleta['blue']};
        --fv-shadow: {paleta['shadow']};
        --fv-hero-bg: {paleta['hero_bg']};
        --fv-hero-text: {paleta['hero_text']};
        --fv-hero-sub: {paleta['hero_sub']};
        --fv-hero-kicker-text: {paleta['hero_kicker_text']};
        --fv-hero-kicker-bg: {paleta['hero_kicker_bg']};
        --fv-hero-orb: {paleta['hero_orb']};
        --fv-hero-sun: {paleta['hero_sun']};
    }}

    html, body, .stApp, [data-testid="stApp"],
    [data-testid="stAppViewContainer"], [data-testid="stMain"],
    [data-testid="stMainBlockContainer"], section.main {{
        background: var(--fv-app-bg) !important;
        color: var(--fv-text) !important;
        /* Mantém os componentes nativos sincronizados com o seletor do painel. */
        --background-color: var(--fv-app-bg) !important;
        --secondary-background-color: var(--fv-panel) !important;
        --text-color: var(--fv-text) !important;
        --primary-color: var(--fv-accent-2) !important;
    }}
    /* Evita que áreas auxiliares mantenham o fundo escuro do tema nativo. */
    [data-testid="stBottom"], [data-testid="stBottomBlockContainer"],
    [data-testid="stStatusWidget"], footer {{
        background: var(--fv-app-bg) !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stHeader"], [data-testid="stToolbar"],
    [data-testid="stDecoration"] {{ background: transparent !important; }}

    /* O tema é controlado exclusivamente pelo seletor da barra lateral.
       Esconde o menu nativo (⋮) do Streamlit, que também oferece a troca
       de tema e poderia competir com as paletas personalizadas do dashboard.
       Os demais controles da barra superior, como compartilhar, permanecem. */
    [data-testid="stMainMenu"],
    #MainMenu {{
        display: none !important;
        visibility: hidden !important;
    }}
    .block-container {{
        max-width: 1660px;
        padding-top: 1.35rem;
        padding-bottom: 3rem;
    }}
    [data-testid="stSidebar"] {{
        background: {paleta['sidebar_bg']} !important;
        border-right: 1px solid var(--fv-border);
    }}
    [data-testid="stSidebar"] > div:first-child {{ background: transparent !important; }}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] p {{ color: var(--fv-text) !important; }}

    h1, h2, h3, h4, p {{
        text-wrap: pretty;
    }}
    /* Keep compact controls and numeric badges on one line. */
    label, span, div {{
        overflow-wrap: normal;
        word-break: normal;
    }}
    h1, h2, h3, h4 {{ color: var(--fv-text) !important; }}
    h2 {{
        padding: 0.35rem 0 0.45rem 0.75rem;
        border-left: 4px solid var(--fv-accent-2);
        margin-top: 1rem;
    }}
    h3 {{ color: var(--fv-accent-2) !important; }}
    [data-testid="stCaptionContainer"], [data-testid="stWidgetLabel"] p {{ color: var(--fv-muted) !important; }}
    [data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {{ color: var(--fv-text); }}
    hr {{ border-color: var(--fv-border) !important; }}

    /* Cartões e indicadores */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: var(--fv-panel) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 18px !important;
        box-shadow: 0 8px 24px var(--fv-shadow);
        overflow: hidden;
    }}
    [data-testid="stMetric"] {{
        min-height: 112px;
        padding: 15px 16px;
        border: 1px solid var(--fv-border);
        border-radius: 16px;
        background: linear-gradient(135deg, var(--fv-panel-alt), var(--fv-panel));
        box-shadow: 0 6px 18px var(--fv-shadow);
    }}
    [data-testid="stMetricLabel"] {{
        color: var(--fv-muted) !important;
        font-weight: 650 !important;
    }}
    [data-testid="stMetricValue"] {{
        color: var(--fv-accent-2) !important;
        font-size: 1.85rem !important;
        font-weight: 780 !important;
    }}
    [data-testid="stMetricDelta"] {{ font-weight: 600 !important; }}

    /* Campos de seleção, filtros e botões */
    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div,
    [data-testid="stDateInput"] input,
    [data-testid="stTextInput"] input,
    input, textarea {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border-color: var(--fv-border) !important;
        border-radius: 10px !important;
    }}
    [data-baseweb="select"] span, [data-baseweb="select"] input,
    [data-baseweb="select"] svg {{ color: var(--fv-text) !important; fill: var(--fv-text) !important; }}
    [data-baseweb="popover"], [data-baseweb="popover"] > div,
    [data-baseweb="menu"], [data-baseweb="menu"] ul,
    [data-baseweb="popover"] ul {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border-color: var(--fv-border) !important;
    }}
    [role="option"] {{ background: var(--fv-panel) !important; color: var(--fv-text) !important; }}
    [role="option"]:hover {{ background: var(--fv-panel-hover) !important; }}
    [data-testid="stRadio"] label, [data-testid="stCheckbox"] label,
    [data-testid="stToggle"] label {{ color: var(--fv-text) !important; }}
    [data-testid="stRadio"] input, [data-testid="stCheckbox"] input {{ accent-color: var(--fv-accent-2) !important; }}
    [data-baseweb="tag"] {{
        background: var(--fv-accent-2) !important;
        color: #FFFFFF !important;
        border-radius: 8px !important;
    }}
    button[kind="secondary"], button[kind="primary"] {{
        border-radius: 10px !important;
        border: 1px solid var(--fv-border) !important;
        transition: all 0.18s ease-in-out;
    }}
    button[kind="primary"] {{
        background: var(--fv-accent-2) !important;
        color: #FFFFFF !important;
    }}
    button[kind="secondary"] {{
        background: var(--fv-panel-alt) !important;
        color: var(--fv-text) !important;
    }}
    button:hover {{ filter: brightness(1.06); border-color: var(--fv-accent-2) !important; }}

    /* Abas, tabelas, alertas e gráficos */
    [data-baseweb="tab-list"] {{ gap: 8px; }}
    button[data-baseweb="tab"] {{
        background: var(--fv-panel-alt) !important;
        border-radius: 10px 10px 0 0 !important;
        color: var(--fv-muted) !important;
    }}
    button[data-baseweb="tab"][aria-selected="true"] {{
        color: var(--fv-accent-2) !important;
        border-bottom: 3px solid var(--fv-accent-2) !important;
    }}
    [data-testid="stDataFrame"], [data-testid="stTable"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border);
        border-radius: 12px;
        overflow: hidden;
    }}
    /* st.dataframe usa Glide Data Grid; estas variáveis corrigem o tema da grade
       mesmo quando o navegador ou o Streamlit estão configurados no modo escuro. */
    [data-testid="stDataFrame"] {{
        --gdg-bg-cell: var(--fv-panel);
        --gdg-bg-cell-medium: var(--fv-panel-alt);
        --gdg-bg-header: var(--fv-panel-alt);
        --gdg-bg-header-has: var(--fv-panel-hover);
        --gdg-bg-header-hovered: var(--fv-panel-hover);
        --gdg-bg-bubble: var(--fv-panel-alt);
        --gdg-bg-bubble-selected: var(--fv-panel-hover);
        --gdg-text-dark: var(--fv-text);
        --gdg-text-medium: var(--fv-muted);
        --gdg-text-light: var(--fv-muted);
        --gdg-text-header: var(--fv-text);
        --gdg-text-group-header: var(--fv-text);
        --gdg-text-bubble: var(--fv-text);
        --gdg-border-color: var(--fv-border);
        --gdg-horizontal-border-color: var(--fv-border);
        --gdg-accent-color: var(--fv-accent-2);
        --gdg-accent-fg: #FFFFFF;
    }}
    [data-testid="stDataFrame"] > div,
    [data-testid="stTable"] table {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stExpander"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border);
        border-radius: 14px;
    }}
    [data-testid="stAlert"] {{
        background: var(--fv-panel-alt) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 12px !important;
    }}
    [data-testid="stAlert"] p {{ color: var(--fv-text) !important; }}
    .stAlert {{ border-radius: 12px !important; }}
    [data-testid="stPlotlyChart"] {{
        background: var(--fv-panel);
        border: 1px solid var(--fv-border);
        border-radius: 16px;
        padding: 9px 10px 4px 10px;
        box-shadow: 0 7px 20px var(--fv-shadow);
    }}
    /* Plotly toolbar remains visible even when the pointer is away from the chart. */
    [data-testid="stPlotlyChart"] .modebar-container {{
        display: block !important;
        opacity: 1 !important;
        visibility: visible !important;
        /* Mantém a barra abaixo do título, sem cobrir o nome do gráfico. */
        top: 38px !important;
        right: 9px !important;
        z-index: 20 !important;
    }}
    [data-testid="stPlotlyChart"] .modebar {{
        opacity: 1 !important;
        visibility: visible !important;
        background: var(--fv-panel-alt) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 10px !important;
        padding: 4px 6px !important;
        box-shadow: 0 3px 10px var(--fv-shadow) !important;
    }}
    [data-testid="stPlotlyChart"] .modebar-btn {{ opacity: 1 !important; color: var(--fv-text) !important; }}
    [data-testid="stPlotlyChart"] .modebar-btn svg,
    [data-testid="stPlotlyChart"] .modebar-btn path {{ fill: var(--fv-text) !important; }}
    [data-testid="stPlotlyChart"] .modebar-btn:hover {{ background: var(--fv-panel-hover) !important; }}

    /* Cabeçalho principal */
    .fv-hero {{
        position: relative;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
        min-height: 190px;
        overflow: hidden;
        padding: 28px 32px;
        margin: 0 0 22px 0;
        border: 1px solid var(--fv-border);
        border-radius: 20px;
        background: {fundo_hero};
        background-size: cover;
        background-position: center 53%;
        box-shadow: 0 12px 30px var(--fv-shadow);
        color: #F4FAF2;
    }}
    .fv-hero-content {{ position: relative; z-index: 2; max-width: 760px; }}
    .fv-hero h1 span {{ color: #1DA8FF !important; }}
    .fv-hero-line {{ width: 88px; height: 4px; border-radius: 5px; margin-top: 18px; background: #159CF0; }}
    .fv-hero-chip {{ position: relative; z-index: 2; display: flex; align-items: center; gap: 12px; padding: 15px 18px; border: 1px solid rgba(255,255,255,.24); border-radius: 16px; background: rgba(5,20,45,.58); backdrop-filter: blur(8px); min-width: 220px; }}
    .fv-hero-chip-icon {{ font-size: 2.1rem; }}
    .fv-hero-chip strong {{ display: block; color: #fff; font-size: 1rem; }}
    .fv-hero-chip small {{ display: block; color: rgba(255,255,255,.76); margin-top: 3px; }}
    .fv-brand {{ text-align: center; padding: 16px 9px 18px; margin: 0 0 10px; border-bottom: 1px solid var(--fv-border); }}
    .fv-brand-icon {{ font-size: 3.1rem; line-height: 1.1; filter: drop-shadow(0 0 10px rgba(255,190,55,.3)); }}
    .fv-brand-title {{ color: var(--fv-text); font-weight: 800; font-size: 1.35rem; line-height: 1.15; margin-top: 9px; }}
    .fv-brand-subtitle {{ color: var(--fv-muted); font-size: .88rem; margin-top: 8px; }}
    [data-testid="stSidebar"] [data-testid="stRadio"] > label {{ font-weight: 750 !important; }}
    [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] {{ gap: 8px; }}
    [data-testid="stSidebar"] [data-testid="stRadio"] label {{ padding: 7px 9px; border-radius: 9px; }}
    .fv-hero-kicker {{
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 6px 11px;
        margin-bottom: 9px;
        border: 1px solid rgba(231, 248, 187, 0.32);
        border-radius: 30px;
        background: var(--fv-hero-kicker-bg);
        color: var(--fv-hero-kicker-text);
        font-size: 0.76rem;
        font-weight: 750;
        letter-spacing: 0.08em;
    }}
    .fv-hero h1 {{
        margin: 0 !important;
        color: var(--fv-hero-text) !important;
        font-size: clamp(1.7rem, 3vw, 2.45rem) !important;
        line-height: 1.12;
        letter-spacing: -0.035em;
    }}
    .fv-hero p {{
        max-width: 780px;
        margin: 9px 0 0 0;
        color: var(--fv-hero-sub) !important;
        font-size: 1rem;
    }}
    .fv-hero-orb {{
        position: absolute;
        right: 5%;
        top: 13%;
        width: 118px;
        height: 118px;
        border: 1px solid var(--fv-hero-orb);
        border-radius: 50%;
        box-shadow: 0 0 0 13px rgba(229, 247, 124, 0.055), 0 0 0 27px rgba(229, 247, 124, 0.035);
    }}
    .fv-hero-orb:after {{
        content: "☀";
        position: absolute;
        inset: 0;
        display: grid;
        place-items: center;
        color: var(--fv-hero-sun);
        font-size: 3.8rem;
        opacity: 0.9;
    }}
    .section-intro {{
        padding: 14px 17px;
        border-radius: 13px;
        background: linear-gradient(100deg, rgba(57, 197, 138, 0.13), rgba(120, 199, 232, 0.10));
        border: 1px solid var(--fv-border);
        border-left: 4px solid var(--fv-accent-2);
        color: var(--fv-text);
        margin: 5px 0 14px 0;
    }}
    .explanation-box {{
        background: linear-gradient(135deg, var(--fv-panel-alt), var(--fv-panel));
        border: 1px solid var(--fv-border);
        border-left: 4px solid var(--fv-blue);
        color: var(--fv-text);
        padding: 14px 17px;
        border-radius: 12px;
        margin-bottom: 15px;
        font-size: 0.95rem;
    }}
    .explanation-box h4 {{ color: var(--fv-accent-2) !important; }}
    .temperature-panel {{
        min-height: 172px;
        padding: 18px 19px;
        border-radius: 17px;
        background:
            radial-gradient(circle at 90% 15%, rgba(255, 211, 92, 0.22), transparent 28%),
            linear-gradient(120deg, rgba(50, 151, 185, 0.22), rgba(44, 170, 119, 0.17), rgba(231, 178, 64, 0.12)),
            var(--fv-panel);
        border: 1px solid var(--fv-border);
        box-shadow: 0 8px 21px var(--fv-shadow);
        margin: 8px 0 15px 0;
        color: var(--fv-text);
    }}
    .temperature-icon {{ font-size: 2.05rem; line-height: 1.2; }}
    .temperature-main {{ color: var(--fv-text); font-size: 1.28rem; font-weight: 780; margin-top: 3px; line-height: 1.35; }}
    .temperature-sub {{ color: var(--fv-muted); font-size: 0.86rem; }}
    .weather-card {{
        min-height: 230px; padding: 22px; border-radius: 18px; overflow: hidden;
        background: radial-gradient(circle at 82% 16%, rgba(247,201,72,0.20), transparent 28%),
                    linear-gradient(135deg, var(--fv-panel-alt), var(--fv-panel));
        border: 1px solid var(--fv-border); box-shadow: 0 8px 21px var(--fv-shadow);
    }}
    .weather-icon {{ display: inline-block; font-size: 3.6rem; line-height: 1.1; margin: 2px 0 12px 0; }}
    .weather-icon.sunny {{ animation: sunPulse 3.2s ease-in-out infinite; }}
    .weather-icon.partly {{ animation: cloudFloat 4.2s ease-in-out infinite; }}
    .weather-icon.cloudy {{ animation: cloudFloat 3.5s ease-in-out infinite; }}
    .weather-title {{ color: var(--fv-text); font-size: 1.25rem; font-weight: 800; margin-bottom: 5px; }}
    .weather-detail {{ color: var(--fv-muted); font-size: 0.9rem; }}
    .overview-section {{ margin: 6px 0 12px 0; }}
    @keyframes sunPulse {{ 0%,100% {{ transform: scale(1) rotate(0deg); filter: drop-shadow(0 0 5px rgba(255,205,75,.25)); }} 50% {{ transform: scale(1.08) rotate(12deg); filter: drop-shadow(0 0 17px rgba(255,205,75,.65)); }} }}
    @keyframes cloudFloat {{ 0%,100% {{ transform: translateX(0) translateY(0); }} 50% {{ transform: translateX(8px) translateY(-5px); }} }}
    .thermal-context {{
        padding: 13px 15px;
        margin-top: 9px;
        border-radius: 15px;
        background: linear-gradient(105deg, rgba(72, 157, 191, 0.15), rgba(61, 177, 126, 0.12), rgba(228, 183, 75, 0.14));
        border: 1px solid var(--fv-border);
    }}
    .sensitivity-badge {{
        margin-top: 26px;
        padding: 10px 12px;
        border-radius: 12px;
        background: linear-gradient(120deg, var(--fv-panel-alt), var(--fv-panel-hover));
        border: 1px solid var(--fv-border);
        color: var(--fv-accent-2);
        text-align: center;
        font-size: 1.05rem;
        font-weight: 800;
        white-space: nowrap;
        box-shadow: 0 4px 12px var(--fv-shadow);
    }}
    [data-testid="stSlider"] [role="slider"] {{
        border-color: var(--fv-accent-2) !important;
    }}
    [data-testid="stThumbValue"],
    [data-testid="stSlider"] [data-baseweb="slider"] [aria-hidden="true"],
    [data-testid="stSlider"] [data-baseweb="slider"] span {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        white-space: nowrap !important;
        word-break: keep-all !important;
        overflow-wrap: normal !important;
        min-width: 3.2rem !important;
        width: max-content !important;
        max-width: none !important;
        padding-left: 0.25rem !important;
        padding-right: 0.25rem !important;
        line-height: 1.2 !important;
        box-sizing: border-box !important;
    }}

    @media (max-width: 760px) {{
        .block-container {{ padding-left: 1rem; padding-right: 1rem; }}
        .fv-hero {{ padding: 21px 19px; min-height: 170px; }}
        .fv-hero-chip {{ display: none; }}
    }}
    </style>
    """, unsafe_allow_html=True)


def exibir_grafico(fig):
    """Padroniza somente a aparência dos gráficos; não altera dados ou séries."""
    tema_visual = st.session_state.get("tema_dashboard", "Escuro suave")
    if tema_visual == "Claro suave":
        papel, area, texto = "#F5F8F2", "#F0F5EE", "#30483A"
        grade, hover, template = "#DCE6DC", "#FFFFFF", "plotly_white"
    else:
        papel, area, texto = "#22372D", "#1D3027", "#EAF3EB"
        grade, hover, template = "#3A5144", "#30473A", "plotly_dark"

    fig.update_layout(
        template=template,
        paper_bgcolor=papel,
        plot_bgcolor=area,
        font=dict(family="Inter, Arial, sans-serif", color=texto, size=12),
        title_font=dict(color=texto, size=16),
        legend=dict(font=dict(color=texto), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=hover, font=dict(color=texto)),
        # Reserva uma faixa superior para o título e outra para a barra de ferramentas.
        margin=dict(l=18, r=18, t=104, b=24),
        title=dict(x=0.02, y=0.99, xanchor="left", yanchor="top"),
    )
    fig.update_xaxes(
        gridcolor=grade,
        linecolor=grade,
        zerolinecolor=grade,
        tickfont=dict(color=texto),
        title_font=dict(color=texto),
    )
    fig.update_yaxes(
        gridcolor=grade,
        linecolor=grade,
        zerolinecolor=grade,
        tickfont=dict(color=texto),
        title_font=dict(color=texto),
    )
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": True,
            "displaylogo": False,
            "responsive": True,
            "modeBarButtonsToRemove": ["select2d", "lasso2d"],
        },
    )

@st.cache_data(show_spinner=False)
def load_and_clean_data(file_bytes: bytes, file_name: str):
    """Lê, normaliza e prepara os dados da planilha enviada."""
    try:
        buffer = io.BytesIO(file_bytes)
        nome = file_name.lower()

        if nome.endswith('.csv'):
            # Primeiro tenta o padrão mais comum em planilhas brasileiras.
            df = pd.read_csv(
                buffer,
                sep=';',
                decimal=',',
                encoding='utf-8-sig'
            )

            # Se tudo veio em uma coluna, tenta CSV separado por vírgula.
            if len(df.columns) == 1:
                buffer.seek(0)
                df = pd.read_csv(
                    buffer,
                    sep=',',
                    decimal='.',
                    encoding='utf-8-sig'
                )
        else:
            df = pd.read_excel(buffer)

        if df.empty:
            st.error("A planilha foi lida, mas não contém linhas de dados.")
            return None, None

        # Localiza a primeira coluna que aparenta conter data/hora.
        col_data = [
            col for col in df.columns
            if any(termo in str(col).lower() for termo in ('data', 'hora', 'date', 'time'))
        ]
        if not col_data:
            st.error("Não foi possível identificar a coluna de Data e Hora.")
            return None, None

        data_col = col_data[0]
        try:
            df[data_col] = pd.to_datetime(
                df[data_col], dayfirst=True, format='mixed', errors='coerce'
            )
        except (TypeError, ValueError):
            # Compatibilidade com versões de pandas que não aceitam format='mixed'.
            df[data_col] = pd.to_datetime(
                df[data_col], dayfirst=True, errors='coerce'
            )

        df = (
            df.dropna(subset=[data_col])
              .sort_values(by=data_col)
              .reset_index(drop=True)
        )
        if df.empty:
            st.error("Nenhuma data/hora válida foi encontrada na planilha.")
            return None, None

        # Componentes de data usados nos filtros e agrupamentos.
        df['Ano_Num'] = df[data_col].dt.year
        df['Mes_Num'] = df[data_col].dt.month
        df['Dia_Data'] = df[data_col].dt.date
        df['Hora_Tempo'] = df[data_col].dt.time
        df['Dia_Do_Mes'] = df[data_col].dt.day
        df['Ano_Mes_Sort'] = df[data_col].dt.to_period('M').dt.to_timestamp()

        df['Semestre_Num'] = df['Mes_Num'].apply(lambda mes: 1 if mes <= 6 else 2)
        df['Semestre_Nome'] = df['Semestre_Num'].astype(str) + 'º Semestre'

        meses_pt = {
            1: 'Jan', 2: 'Fev', 3: 'Mar', 4: 'Abr', 5: 'Mai', 6: 'Jun',
            7: 'Jul', 8: 'Ago', 9: 'Set', 10: 'Out', 11: 'Nov', 12: 'Dez'
        }
        df['Nome_Mes_Formatado'] = df['Mes_Num'].map(meses_pt).fillna('Indefinido')
        df['Ano_Mes_Texto'] = df['Nome_Mes_Formatado'] + '/' + df['Ano_Num'].astype(str)

        cols_reservadas = {
            data_col, 'Ano_Num', 'Mes_Num', 'Dia_Data', 'Hora_Tempo',
            'Dia_Do_Mes', 'Nome_Mes_Formatado', 'Semestre_Num',
            'Semestre_Nome', 'Ano_Mes_Sort', 'Ano_Mes_Texto'
        }

        # Converte as grandezas para números sem trocar espaços por pontos.
        for col in df.columns:
            if col in cols_reservadas or pd.api.types.is_numeric_dtype(df[col]):
                continue

            valores = df[col].astype('string').str.strip()
            valores = valores.str.replace('\u00a0', '', regex=False)
            valores = valores.str.replace(' ', '', regex=False)

            # Trata números no padrão brasileiro, por exemplo: 1.234,56.
            tem_virgula = valores.str.contains(',', na=False)
            valores.loc[tem_virgula] = (
                valores.loc[tem_virgula]
                .str.replace('.', '', regex=False)
                .str.replace(',', '.', regex=False)
            )
            df[col] = pd.to_numeric(valores, errors='coerce')

        var_cols = [col for col in df.columns if col not in cols_reservadas]
        if not var_cols:
            st.error("Não encontrei colunas numéricas para gerar os indicadores e gráficos.")
            return None, None

        return df, data_col

    except Exception as e:
        st.error(f"Erro ao processar o arquivo: {e}")
        return None, None

def criar_grafico_base(df, x_col, y_col, titulo, tipo_grafico, cor='#2980B9'):
    if tipo_grafico == "Linhas":
        fig = px.line(df, x=x_col, y=y_col, title=titulo, color_discrete_sequence=[cor])
    elif tipo_grafico == "Colunas":
        fig = px.bar(df, x=x_col, y=y_col, title=titulo, color_discrete_sequence=[cor])
    elif tipo_grafico == "Pontos":
        fig = px.scatter(df, x=x_col, y=y_col, title=titulo, color_discrete_sequence=[cor])
    else:
        fig = px.line(df, x=x_col, y=y_col, markers=True, title=titulo, color_discrete_sequence=[cor])
    
    fig.update_layout(hovermode="x unified", margin=dict(l=15, r=15, t=35, b=15))
    return fig


def exibir_condicoes_termicas(df, variavel_y, irrad_col):
    """Exibe métricas térmicas em visão diária ou mensal."""
    st.markdown(f"### 🌡️ Condições térmicas — {variavel_y}")
    st.caption(
        "Os símbolos de sol e nuvens representam as condições de irradiância medidas pela própria planta; "
        "não são uma previsão meteorológica."
    )

    periodo_termico = st.radio(
        "Visualização das métricas térmicas:",
        options=["Diária", "Mensal"],
        horizontal=True,
        key="periodo_condicoes_termicas_topo"
    )

    if periodo_termico == "Diária":
        dias_temperatura = sorted(df['Dia_Data'].dropna().unique())
        if not dias_temperatura:
            st.info("Não há datas disponíveis para contextualizar a temperatura.")
            return

        dia_temperatura = st.selectbox(
            "Dia para contextualizar a temperatura:",
            options=dias_temperatura,
            index=len(dias_temperatura) - 1,
            format_func=lambda d: d.strftime('%d/%m/%Y'),
            key="dia_contexto_temperatura_topo"
        )
        df_temp_contexto = df[df['Dia_Data'] == dia_temperatura]
        periodo_label = dia_temperatura.strftime('%d/%m/%Y')
        periodo_irrad_label = "Irradiância média com luz no dia"

    else:
        meses_temperatura = (
            df[['Ano_Mes_Sort', 'Ano_Mes_Texto']]
            .dropna()
            .drop_duplicates()
            .sort_values('Ano_Mes_Sort')
        )
        if meses_temperatura.empty:
            st.info("Não há meses disponíveis para contextualizar a temperatura.")
            return

        mapa_meses = dict(zip(meses_temperatura['Ano_Mes_Sort'], meses_temperatura['Ano_Mes_Texto']))
        meses_opcoes = meses_temperatura['Ano_Mes_Sort'].tolist()
        mes_temperatura = st.selectbox(
            "Mês para contextualizar a temperatura:",
            options=meses_opcoes,
            index=len(meses_opcoes) - 1,
            format_func=lambda mes: mapa_meses[mes],
            key="mes_contexto_temperatura_topo"
        )
        df_temp_contexto = df[df['Ano_Mes_Sort'] == mes_temperatura]
        periodo_label = mapa_meses[mes_temperatura]
        periodo_irrad_label = "Irradiância média com luz no mês"

    serie_temp = pd.to_numeric(df_temp_contexto[variavel_y], errors='coerce').dropna()
    media_temp = serie_temp.mean() if not serie_temp.empty else None
    maxima_temp = serie_temp.max() if not serie_temp.empty else None

    irradiancia_media_periodo = None
    if irrad_col:
        serie_irrad = pd.to_numeric(df_temp_contexto[irrad_col], errors='coerce')
        serie_irrad_luz = serie_irrad[serie_irrad >= 100].dropna()
        if not serie_irrad_luz.empty:
            irradiancia_media_periodo = serie_irrad_luz.mean()

    if irradiancia_media_periodo is not None:
        if irradiancia_media_periodo >= 600:
            icone_ceu = "☀️"
            texto_ceu = "Irradiância elevada durante os períodos de luz"
        elif irradiancia_media_periodo >= 250:
            icone_ceu = "⛅"
            texto_ceu = "Irradiância intermediária durante os períodos de luz"
        else:
            icone_ceu = "☁️"
            texto_ceu = "Irradiância reduzida durante os períodos de luz"
        texto_irrad = f"{periodo_irrad_label}: {irradiancia_media_periodo:.1f} W/m²"
    else:
        icone_ceu = "🌤️"
        texto_ceu = "Sem irradiância suficiente para caracterizar visualmente o céu"
        texto_irrad = "Irradiância não disponível neste período"

    with st.container(border=True):
        t1, t2 = st.columns(2)
        with t1:
            valor_media = f"{media_temp:.1f} °C" if media_temp is not None else "N/D"
            st.markdown(
                f'<div class="temperature-panel"><div class="temperature-icon">🌡️</div>'
                f'<div class="temperature-sub">Temperatura média do período</div>'
                f'<div class="temperature-main">{valor_media}</div>'
                f'<div class="temperature-sub">{variavel_y}</div></div>',
                unsafe_allow_html=True
            )
        with t2:
            valor_max = f"{maxima_temp:.1f} °C" if maxima_temp is not None else "N/D"
            st.markdown(
                f'<div class="temperature-panel"><div class="temperature-icon">🔥</div>'
                f'<div class="temperature-sub">Temperatura máxima do período</div>'
                f'<div class="temperature-main">{valor_max}</div>'
                f'<div class="temperature-sub">{periodo_label}</div></div>',
                unsafe_allow_html=True
            )

        st.markdown(
            f'<div class="thermal-context"><div class="temperature-icon">{icone_ceu}</div>'
            f'<div class="temperature-sub">Contexto de irradiância</div>'
            f'<div class="temperature-main">{texto_ceu}</div>'
            f'<div class="temperature-sub">{texto_irrad}</div></div>',
            unsafe_allow_html=True
        )


def exibir_visao_geral(df, col_data, potencia_col, irrad_col, temp_mod_col, temp_cel_col, temp_amb_col):
    """Painel executivo com variáveis fixas e filtro de período independente da página Análises."""
    st.markdown("## Visão geral da usina")
    st.caption("Resumo das principais grandezas da planta. Os indicadores desta página são fixos; para explorar outras variáveis, utilize a página Análises.")

    st.sidebar.divider()
    st.sidebar.markdown("### 🔎 Filtros")
    tipo_periodo = st.sidebar.selectbox(
        "Período de análise",
        ["Todos os dados", "Ano", "Mês", "Dia"],
        index=0,
        key="overview_tipo_periodo"
    )
    df_periodo = df.copy()
    periodo_label = "Todo o histórico disponível"

    anos = sorted(df['Ano_Num'].dropna().unique().tolist())
    if tipo_periodo == "Ano":
        if not anos:
            st.warning("Não há anos válidos para selecionar.")
            return
        ano_sel = st.sidebar.selectbox("Ano", anos, index=len(anos) - 1, key="overview_ano")
        df_periodo = df_periodo[df_periodo['Ano_Num'] == ano_sel]
        periodo_label = f"Ano de {int(ano_sel)}"
    elif tipo_periodo == "Mês":
        meses = (
            df[['Ano_Mes_Sort', 'Ano_Mes_Texto']]
            .dropna().drop_duplicates().sort_values('Ano_Mes_Sort')
        )
        if meses.empty:
            st.warning("Não há meses válidos para selecionar.")
            return
        mapa_meses = dict(zip(meses['Ano_Mes_Sort'], meses['Ano_Mes_Texto']))
        opcoes_meses = meses['Ano_Mes_Sort'].tolist()
        mes_sel = st.sidebar.selectbox(
            "Mês",
            opcoes_meses,
            index=len(opcoes_meses) - 1,
            format_func=lambda valor: mapa_meses[valor],
            key="overview_mes"
        )
        df_periodo = df_periodo[df_periodo['Ano_Mes_Sort'] == mes_sel]
        periodo_label = mapa_meses[mes_sel]
    elif tipo_periodo == "Dia":
        dias = sorted(df['Dia_Data'].dropna().unique().tolist())
        if not dias:
            st.warning("Não há dias válidos para selecionar.")
            return
        dia_sel = st.sidebar.selectbox(
            "Dia",
            dias,
            index=len(dias) - 1,
            format_func=lambda valor: valor.strftime('%d/%m/%Y'),
            key="overview_dia"
        )
        df_periodo = df_periodo[df_periodo['Dia_Data'] == dia_sel]
        periodo_label = dia_sel.strftime('%d/%m/%Y')

    if df_periodo.empty:
        st.info("Não existem registros para o período selecionado.")
        return

    st.markdown(f'<div class="section-intro">Período exibido: <b>{periodo_label}</b></div>', unsafe_allow_html=True)

    def serie_numerica(coluna):
        if coluna and coluna in df_periodo.columns:
            return pd.to_numeric(df_periodo[coluna], errors='coerce').dropna()
        return pd.Series(dtype=float)

    potencia = serie_numerica(potencia_col)
    irradiancia = serie_numerica(irrad_col)
    temp_mod = serie_numerica(temp_mod_col)
    temp_cel = serie_numerica(temp_cel_col)
    temp_amb = serie_numerica(temp_amb_col)

    energia_kwh = (potencia.sum() * 0.25 / 1000) if not potencia.empty else None
    cards = [
        ("Energia estimada", f"{energia_kwh:,.2f} kWh".replace(',', 'X').replace('.', ',').replace('X', '.') if energia_kwh is not None else "N/D"),
        ("Potência máxima", f"{potencia.max():,.1f} W".replace(',', 'X').replace('.', ',').replace('X', '.') if not potencia.empty else "N/D"),
        ("Irradiância média", f"{irradiancia.mean():,.1f} W/m²".replace(',', 'X').replace('.', ',').replace('X', '.') if not irradiancia.empty else "N/D"),
        ("Temperatura do módulo", f"{temp_mod.mean():.1f} °C" if not temp_mod.empty else "N/D"),
    ]
    colunas = st.columns(4)
    for coluna_ui, (rotulo, valor) in zip(colunas, cards):
        with coluna_ui:
            with st.container(border=True):
                st.metric(rotulo, valor)

    st.divider()
    col_grafico, col_comparativo = st.columns([1.7, 1], gap="large")

    # Gráfico principal de energia estimada.
    with col_grafico:
        st.markdown("### ⚡ Geração de energia")
        if potencia_col:
            dados_geracao = df_periodo[[col_data, 'Dia_Data', 'Ano_Mes_Sort', 'Ano_Mes_Texto', potencia_col]].copy()
            dados_geracao['_Energia_kWh'] = pd.to_numeric(dados_geracao[potencia_col], errors='coerce') * 0.25 / 1000
            if tipo_periodo == "Dia":
                dados_grafico = dados_geracao.dropna(subset=['_Energia_kWh']).sort_values(col_data)
                eixo_x = col_data
                titulo_x = "Horário"
                titulo = "Energia estimada por intervalo de 15 minutos"
            elif tipo_periodo in ("Ano", "Mês"):
                dados_grafico = (
                    dados_geracao.groupby('Dia_Data', as_index=False)['_Energia_kWh']
                    .sum(min_count=1).sort_values('Dia_Data')
                )
                eixo_x = 'Dia_Data'
                titulo_x = "Dia"
                titulo = "Energia estimada por dia"
            else:
                dados_grafico = (
                    dados_geracao.groupby(['Ano_Mes_Sort', 'Ano_Mes_Texto'], as_index=False)['_Energia_kWh']
                    .sum(min_count=1).sort_values('Ano_Mes_Sort')
                )
                eixo_x = 'Ano_Mes_Texto'
                titulo_x = "Mês/Ano"
                titulo = "Energia estimada ao longo do histórico"

            if not dados_grafico.empty:
                fig_geracao = px.area(
                    dados_grafico,
                    x=eixo_x,
                    y='_Energia_kWh',
                    title=titulo,
                    color_discrete_sequence=['#159CF0']
                )
                fig_geracao.update_layout(xaxis_title=titulo_x, yaxis_title="Energia estimada (kWh)", hovermode="x unified")
                if tipo_periodo == "Dia":
                    fig_geracao.update_xaxes(tickformat="%H:%M")
                exibir_grafico(fig_geracao)
            else:
                st.info("Não há valores de potência suficientes para montar o gráfico de geração neste período.")
        else:
            st.info("Não foi identificada uma coluna de potência. O gráfico de geração não pode ser calculado.")

    # Gráfico secundário: detalha o período escolhido sem permitir trocar a variável.
    with col_comparativo:
        st.markdown("### 📊 Comparativo do período")
        if potencia_col:
            dados_comp = df_periodo[[col_data, 'Dia_Data', 'Dia_Do_Mes', 'Mes_Num', 'Nome_Mes_Formatado', 'Ano_Mes_Sort', 'Ano_Mes_Texto', potencia_col]].copy()
            dados_comp['_Energia_kWh'] = pd.to_numeric(dados_comp[potencia_col], errors='coerce') * 0.25 / 1000
            if tipo_periodo == "Todos os dados":
                dados_comp = dados_comp.groupby(['Ano_Mes_Sort', 'Ano_Mes_Texto'], as_index=False)['_Energia_kWh'].sum(min_count=1).sort_values('Ano_Mes_Sort')
                eixo_comp, titulo_comp, rotulo_comp = 'Ano_Mes_Texto', 'Energia por mês', 'Mês/Ano'
            elif tipo_periodo == "Ano":
                dados_comp = dados_comp.groupby(['Mes_Num', 'Nome_Mes_Formatado'], as_index=False)['_Energia_kWh'].sum(min_count=1).sort_values('Mes_Num')
                eixo_comp, titulo_comp, rotulo_comp = 'Nome_Mes_Formatado', 'Energia em cada mês do ano', 'Mês'
            elif tipo_periodo == "Mês":
                dados_comp = dados_comp.groupby('Dia_Do_Mes', as_index=False)['_Energia_kWh'].sum(min_count=1).sort_values('Dia_Do_Mes')
                eixo_comp, titulo_comp, rotulo_comp = 'Dia_Do_Mes', 'Energia por dia do mês', 'Dia do mês'
            else:
                dados_comp['_Hora'] = pd.to_datetime(dados_comp[col_data]).dt.hour
                dados_comp = dados_comp.groupby('_Hora', as_index=False)['_Energia_kWh'].sum(min_count=1).sort_values('_Hora')
                dados_comp['_Hora_Label'] = dados_comp['_Hora'].map(lambda hora: f"{int(hora):02d}:00")
                eixo_comp, titulo_comp, rotulo_comp = '_Hora_Label', 'Energia por hora', 'Horário'

            if not dados_comp.empty:
                fig_comp_overview = px.bar(
                    dados_comp, x=eixo_comp, y='_Energia_kWh', title=titulo_comp,
                    color_discrete_sequence=['#159CF0']
                )
                fig_comp_overview.update_layout(
                    xaxis_title=rotulo_comp,
                    yaxis_title="Energia (kWh)",
                    hovermode="x unified"
                )
                exibir_grafico(fig_comp_overview)
            else:
                st.info("Não há dados suficientes para comparar esse período.")
        else:
            st.info("O comparativo precisa de uma coluna de potência identificada.")

    st.divider()
    col_clima, col_ambiental = st.columns([0.85, 1.65], gap="large")

    # Cartão climático animado, calculado somente a partir dos sensores da planta.
    with col_clima:
        st.markdown("### 🌤️ Condições ambientais")
        irrad_luz = irradiancia[irradiancia >= 100]
        irrad_media_luz = irrad_luz.mean() if not irrad_luz.empty else None
        temp_referencia = temp_amb.mean() if not temp_amb.empty else (temp_mod.mean() if not temp_mod.empty else None)
        if irrad_media_luz is None:
            icone, classe, condicao = "🌤️", "partly", "Irradiância indisponível"
            detalhe = "Sem dados suficientes de irradiância."
        elif irrad_media_luz >= 600:
            icone, classe, condicao = "☀️", "sunny", "Sol predominante"
            detalhe = "Irradiância elevada nos períodos com luz."
        elif irrad_media_luz >= 250:
            icone, classe, condicao = "⛅", "partly", "Sol entre nuvens"
            detalhe = "Irradiância intermediária nos períodos com luz."
        else:
            icone, classe, condicao = "☁️", "cloudy", "Baixa incidência solar"
            detalhe = "Irradiância reduzida nos períodos com luz."

        temp_txt = f"{temp_referencia:.1f} °C" if temp_referencia is not None else "N/D"
        irrad_txt = f"{irrad_media_luz:.1f} W/m²" if irrad_media_luz is not None else "N/D"
        temp_mod_txt = f"{temp_mod.mean():.1f} °C" if not temp_mod.empty else "N/D"
        temp_cel_txt = f"{temp_cel.mean():.1f} °C" if not temp_cel.empty else "N/D"
        temp_amb_txt = f"{temp_amb.mean():.1f} °C" if not temp_amb.empty else "N/D"
        st.markdown(
            f'<div class="weather-card">'
            f'<div class="weather-icon {classe}">{icone}</div>'
            f'<div class="weather-title">{condicao}</div>'
            f'<div class="weather-detail">{detalhe}</div>'
            f'<hr style="border-color:var(--fv-border); margin:16px 0;">'
            f'<div class="weather-detail">Irradiância média com luz</div>'
            f'<div class="weather-title">{irrad_txt}</div>'
            f'<div class="weather-detail">T. módulo: <b>{temp_mod_txt}</b></div>'
            f'<div class="weather-detail">T. célula: <b>{temp_cel_txt}</b></div>'
            f'<div class="weather-detail">T. ambiente: <b>{temp_amb_txt}</b></div>'
            f'<div class="weather-detail" style="margin-top:12px;">Temperatura de referência: <b>{temp_txt}</b></div>'
            f'<div class="weather-detail" style="margin-top:12px;">Condição estimada pelos sensores da planta; não representa previsão meteorológica.</div>'
            f'</div>',
            unsafe_allow_html=True
        )

    # Curvas ambientais fixas, sem seletor de variável na Visão geral.
    with col_ambiental:
        colunas_ambientais = [c for c in [irrad_col, temp_mod_col, temp_cel_col, temp_amb_col] if c]
        if colunas_ambientais:
            st.markdown("### 🌡️ Irradiância e temperaturas")
            base_amb = df_periodo[[col_data, 'Dia_Data', 'Ano_Mes_Sort'] + list(dict.fromkeys(colunas_ambientais))].copy()
            if tipo_periodo == "Dia":
                dados_amb = base_amb.sort_values(col_data)
                eixo_amb = col_data
            elif tipo_periodo in ("Ano", "Mês"):
                dados_amb = base_amb.groupby('Dia_Data', as_index=False)[colunas_ambientais].mean().sort_values('Dia_Data')
                eixo_amb = 'Dia_Data'
            else:
                dados_amb = base_amb.groupby('Ano_Mes_Sort', as_index=False)[colunas_ambientais].mean().sort_values('Ano_Mes_Sort')
                eixo_amb = 'Ano_Mes_Sort'

            fig_amb = make_subplots(specs=[[{"secondary_y": True}]])
            if irrad_col and irrad_col in dados_amb.columns:
                fig_amb.add_trace(
                    go.Scatter(x=dados_amb[eixo_amb], y=dados_amb[irrad_col], name="Irradiância", mode="lines+markers", line=dict(color="#F5B942", width=2.5)),
                    secondary_y=False
                )
            for coluna_temp, nome in [
                (temp_mod_col, "Temperatura do módulo"),
                (temp_cel_col, "Temperatura da célula"),
                (temp_amb_col, "Temperatura ambiente")
            ]:
                if coluna_temp and coluna_temp in dados_amb.columns:
                    fig_amb.add_trace(
                        go.Scatter(x=dados_amb[eixo_amb], y=dados_amb[coluna_temp], name=nome, mode="lines", line=dict(width=2)),
                        secondary_y=True
                    )
            fig_amb.update_layout(title="Comportamento ambiental do período", hovermode="x unified", xaxis_title="Data e horário" if tipo_periodo == "Dia" else "Data / período")
            fig_amb.update_yaxes(title_text="Irradiância (W/m²)", secondary_y=False)
            fig_amb.update_yaxes(title_text="Temperatura (°C)", secondary_y=True)
            if tipo_periodo == "Dia":
                fig_amb.update_xaxes(tickformat="%H:%M")
            exibir_grafico(fig_amb)
        else:
            st.info("Não foram identificadas colunas de irradiância ou temperatura para montar o painel ambiental.")

    st.caption("A energia estimada mantém o critério adotado no código original: potência em W integrada em intervalos de 15 minutos (0,25 h).")

def exibir_pagina_comparacoes(df, col_data, var_cols, variavel_y, potencia_col, irrad_col):
    """Reúne os gráficos comparativos e a avaliação estatística de possíveis anomalias."""
    st.markdown("## Comparações da planta")
    st.caption("Compare períodos e grandezas físicas. A variável analisada é escolhida na barra lateral.")

    # --- COMPARAÇÃO MULTI-MESES NO MESMO GRÁFICO ---
    st.markdown("### ⚔️ Comparação entre Diferentes Meses")
    st.caption("Selecione dois ou mais meses para sobrepor as curvas de média diária no mesmo gráfico.")

    df['Ano_Mes_Label'] = df['Nome_Mes_Formatado'] + '/' + df['Ano_Num'].astype(str)
    meses_opcoes = sorted(df['Ano_Mes_Label'].unique())

    default_meses = meses_opcoes[:2] if len(meses_opcoes) >= 2 else meses_opcoes
    meses_selecionados = st.multiselect(
        "Escolha os meses para comparar:", 
        options=meses_opcoes, 
        default=default_meses
    )

    if meses_selecionados:
        df_comp_meses = df[df['Ano_Mes_Label'].isin(meses_selecionados)]
        df_comp_grp = df_comp_meses.groupby(['Ano_Mes_Label', 'Dia_Do_Mes'])[variavel_y].mean().reset_index()

        fig_multi_mes = px.line(
            df_comp_grp, x='Dia_Do_Mes', y=variavel_y, color='Ano_Mes_Label',
            title=f"Curvas Comparativas de `{variavel_y}` entre Meses (Dia 1 ao 31)",
            markers=True
        )
        fig_multi_mes.update_layout(xaxis=dict(title="Dia do Mês", tickmode='linear', dtick=1), hovermode="x unified")
        exibir_grafico(fig_multi_mes)

    st.divider()

    # --- COMPARAÇÃO MULTI-GRANDEZAS / VARIÁVEIS (ATÉ 3) ---
    st.markdown("### 🔄 Comparação entre Diferentes Grandezas Físicas")
    st.caption(
        "Escolha se deseja analisar as grandezas em um dia específico ou acompanhar "
        "a relação entre elas durante um mês inteiro."
    )

    periodo_comp_var = st.radio(
        "Período da comparação:",
        options=["Diária", "Mensal"],
        horizontal=True,
        key="periodo_comparacao_grandezas"
    )

    if periodo_comp_var == "Diária":
        dias_disp = sorted(df['Dia_Data'].dropna().unique())
        dia_comp_var = st.selectbox(
            "Data para análise das grandezas:",
            dias_disp,
            format_func=lambda d: d.strftime('%d/%m/%Y'),
            key='dia_comp_var'
        )
        df_comp_var = df[df['Dia_Data'] == dia_comp_var].sort_values(by=col_data)
        periodo_comp_label = dia_comp_var.strftime('%d/%m/%Y')
        eixo_x_comp = "Horário"
    else:
        meses_comp_var = (
            df[['Ano_Mes_Sort', 'Ano_Mes_Texto']]
            .dropna()
            .drop_duplicates()
            .sort_values('Ano_Mes_Sort')
        )
        mapa_meses_comp_var = dict(zip(
            meses_comp_var['Ano_Mes_Sort'],
            meses_comp_var['Ano_Mes_Texto']
        ))
        meses_opcoes_comp_var = meses_comp_var['Ano_Mes_Sort'].tolist()
        mes_comp_var = st.selectbox(
            "Mês para análise das grandezas:",
            options=meses_opcoes_comp_var,
            format_func=lambda mes: mapa_meses_comp_var[mes],
            key="mes_comp_var"
        )
        df_comp_var = df[df['Ano_Mes_Sort'] == mes_comp_var].sort_values(by=col_data)
        periodo_comp_label = mapa_meses_comp_var[mes_comp_var]
        eixo_x_comp = "Data e horário"

    var_opcoes = [c for c in var_cols if c != variavel_y]
    vars_comparacao = st.multiselect(
        "Selecione até 3 grandezas secundárias para comparar:",
        options=var_opcoes,
        max_selections=3,
        key="grandezas_secundarias_comparacao"
    )

    if vars_comparacao:
        fig_comp = make_subplots(specs=[[{"secondary_y": True}]])
        fig_comp.add_trace(
            go.Scatter(
                x=df_comp_var[col_data],
                y=df_comp_var[variavel_y],
                name=f"Principal: {variavel_y}",
                line=dict(color='#27AE60', width=3)
            ),
            secondary_y=False
        )

        cores_sec = ['#E74C3C', '#8E44AD', '#F39C12']
        for idx, v_sec in enumerate(vars_comparacao):
            fig_comp.add_trace(
                go.Scatter(
                    x=df_comp_var[col_data],
                    y=df_comp_var[v_sec],
                    name=v_sec,
                    line=dict(
                        color=cores_sec[idx % len(cores_sec)],
                        width=2,
                        dash='dot'
                    )
                ),
                secondary_y=True
            )

        fig_comp.update_layout(
            title=f"Comparação de grandezas — {periodo_comp_label}",
            hovermode='x unified',
            xaxis_title=eixo_x_comp
        )
        fig_comp.update_yaxes(title_text=f"<b>{variavel_y}</b>", secondary_y=False)
        fig_comp.update_yaxes(title_text="<b>Grandezas secundárias</b>", secondary_y=True)
        if periodo_comp_var == "Diária":
            fig_comp.update_xaxes(tickformat="%H:%M")
        else:
            fig_comp.update_xaxes(tickformat="%d/%m %H:%M")
        exibir_grafico(fig_comp)
    else:
        st.info("Selecione ao menos uma grandeza secundária para gerar a comparação.")

    # --- NOVAS ANÁLISES: COMPARAÇÃO ENTRE DIAS, MESES E ANOS ---
    # Esta seção é adicional. Os gráficos de sobreposição já existentes
    # (comparação entre meses e comparação entre grandezas) foram mantidos.
    st.divider()
    st.markdown("## 📅 Comparações adicionais de períodos")
    st.markdown(
        '<div class="section-intro">Compare dias pela curva intradiária, meses pelo comportamento '
        'diário dentro de cada mês e anos pela evolução mensal. Estas análises são independentes '
        'dos gráficos de sobreposição que já existiam no painel.</div>',
        unsafe_allow_html=True
    )

    tab_dias, tab_meses, tab_anos = st.tabs([
        "🗓️ Comparar dias",
        "📆 Comparar meses",
        "📊 Comparar anos"
    ])

    with tab_dias:
        st.caption(
            "Selecione dois ou mais dias para comparar o comportamento intradiário "
            "da variável escolhida na barra lateral."
        )
        dias_comparacao = sorted(df['Dia_Data'].dropna().unique())
        padrao_dias = dias_comparacao[-2:] if len(dias_comparacao) >= 2 else dias_comparacao
        dias_selecionados = st.multiselect(
            "Dias para comparar:",
            options=dias_comparacao,
            default=padrao_dias,
            format_func=lambda d: d.strftime('%d/%m/%Y'),
            key="novos_dias_comparacao"
        )

        if len(dias_selecionados) >= 2:
            df_dias_novo = df[df['Dia_Data'].isin(dias_selecionados)].copy()
            df_dias_novo['Horario_Comparacao'] = df_dias_novo[col_data].dt.strftime('%H:%M')
            df_dias_novo['Dia_Comparacao'] = df_dias_novo['Dia_Data'].apply(
                lambda d: d.strftime('%d/%m/%Y')
            )
            df_dias_novo_grp = (
                df_dias_novo.groupby(['Dia_Comparacao', 'Horario_Comparacao'], as_index=False)[variavel_y]
                .mean()
            )
            fig_dias_novo = px.line(
                df_dias_novo_grp,
                x='Horario_Comparacao',
                y=variavel_y,
                color='Dia_Comparacao',
                markers=True,
                title=f"Comparação intradiária de {variavel_y}"
            )
            fig_dias_novo.update_layout(
                xaxis_title="Horário",
                yaxis_title=variavel_y,
                hovermode="x unified",
                legend_title="Dia",
                margin=dict(l=15, r=15, t=45, b=15)
            )
            exibir_grafico(fig_dias_novo)
        elif len(dias_selecionados) == 1:
            st.info("Selecione pelo menos dois dias para realizar a comparação.")
        else:
            st.info("Selecione os dias que deseja comparar.")

    with tab_meses:
        st.caption(
            "Selecione dois ou mais meses. Cada curva representa a média diária da variável "
            "escolhida, permitindo comparar como ela se comportou do primeiro ao último dia de cada mês."
        )
        meses_disponiveis = (
            df[['Ano_Mes_Sort', 'Ano_Mes_Texto']]
            .dropna()
            .drop_duplicates()
            .sort_values('Ano_Mes_Sort')
        )
        mapa_meses_adicionais = dict(zip(
            meses_disponiveis['Ano_Mes_Sort'],
            meses_disponiveis['Ano_Mes_Texto']
        ))
        opcoes_meses_adicionais = meses_disponiveis['Ano_Mes_Sort'].tolist()
        padrao_meses_adicionais = (
            opcoes_meses_adicionais[-2:]
            if len(opcoes_meses_adicionais) >= 2
            else opcoes_meses_adicionais
        )
        meses_adicionais_selecionados = st.multiselect(
            "Meses para comparar:",
            options=opcoes_meses_adicionais,
            default=padrao_meses_adicionais,
            format_func=lambda mes: mapa_meses_adicionais[mes],
            key="novos_meses_comparacao"
        )

        if len(meses_adicionais_selecionados) >= 2:
            df_meses_adicionais = df[
                df['Ano_Mes_Sort'].isin(meses_adicionais_selecionados)
            ].copy()
            df_meses_adicionais['Mes_Comparacao'] = df_meses_adicionais['Ano_Mes_Sort'].map(
                mapa_meses_adicionais
            )
            df_meses_adicionais_grp = (
                df_meses_adicionais
                .groupby(['Mes_Comparacao', 'Dia_Do_Mes'], as_index=False)[variavel_y]
                .mean()
            )
            fig_meses_adicionais = px.line(
                df_meses_adicionais_grp,
                x='Dia_Do_Mes',
                y=variavel_y,
                color='Mes_Comparacao',
                markers=True,
                title=f"Comparação mensal de {variavel_y} — média por dia do mês"
            )
            fig_meses_adicionais.update_layout(
                xaxis=dict(title="Dia do mês", tickmode="linear", dtick=1),
                yaxis_title=variavel_y,
                hovermode="x unified",
                legend_title="Mês",
                margin=dict(l=15, r=15, t=45, b=15)
            )
            exibir_grafico(fig_meses_adicionais)
        elif len(meses_adicionais_selecionados) == 1:
            st.info("Selecione pelo menos dois meses para realizar a comparação.")
        else:
            st.info("Selecione os meses que deseja comparar.")

    with tab_anos:
        st.caption(
            "Compare a evolução dos meses entre anos diferentes. Quando existe uma coluna "
            "de potência, o gráfico utiliza energia mensal estimada em kWh, considerando "
            "o intervalo de amostragem de 15 minutos já adotado no cálculo original."
        )
        anos_para_comparar = sorted(df['Ano_Num'].dropna().unique())
        padrao_anos = anos_para_comparar[-2:] if len(anos_para_comparar) >= 2 else anos_para_comparar
        anos_selecionados = st.multiselect(
            "Anos para comparar:",
            options=anos_para_comparar,
            default=padrao_anos,
            key="novos_anos_comparacao"
        )

        if len(anos_selecionados) >= 2:
            df_anos_novo = df[df['Ano_Num'].isin(anos_selecionados)].copy()
            if potencia_col:
                df_anos_novo['_Energia_Intervalo_kWh'] = df_anos_novo[potencia_col] * 0.25 / 1000
                df_anos_grp = (
                    df_anos_novo.groupby(['Ano_Num', 'Mes_Num'], as_index=False)['_Energia_Intervalo_kWh']
                    .sum(min_count=1)
                )
                df_anos_grp = df_anos_grp.rename(columns={'_Energia_Intervalo_kWh': 'Energia mensal estimada (kWh)'})
                coluna_ano_y = 'Energia mensal estimada (kWh)'
                titulo_ano = "Energia mensal estimada por ano"
                eixo_y_ano = "Energia (kWh)"
            else:
                df_anos_grp = (
                    df_anos_novo.groupby(['Ano_Num', 'Mes_Num'], as_index=False)[variavel_y]
                    .mean()
                )
                coluna_ano_y = variavel_y
                titulo_ano = f"Média mensal de {variavel_y} por ano"
                eixo_y_ano = variavel_y

            meses_nomes = {
                1: 'Jan', 2: 'Fev', 3: 'Mar', 4: 'Abr', 5: 'Mai', 6: 'Jun',
                7: 'Jul', 8: 'Ago', 9: 'Set', 10: 'Out', 11: 'Nov', 12: 'Dez'
            }
            df_anos_grp['Mês'] = df_anos_grp['Mes_Num'].map(meses_nomes)
            df_anos_grp['Ano'] = df_anos_grp['Ano_Num'].astype(int).astype(str)
            fig_anos_novo = px.line(
                df_anos_grp,
                x='Mes_Num',
                y=coluna_ano_y,
                color='Ano',
                markers=True,
                title=titulo_ano
            )
            fig_anos_novo.update_layout(
                xaxis=dict(
                    title="Mês",
                    tickmode="array",
                    tickvals=list(range(1, 13)),
                    ticktext=[meses_nomes[m] for m in range(1, 13)]
                ),
                yaxis_title=eixo_y_ano,
                hovermode="x unified",
                legend_title="Ano",
                margin=dict(l=15, r=15, t=45, b=15)
            )
            exibir_grafico(fig_anos_novo)
        elif len(anos_selecionados) == 1:
            st.info("Selecione pelo menos dois anos para realizar a comparação.")
        else:
            st.info("Selecione os anos que deseja comparar.")

    # --- DETECÇÃO DE DIAS COM BAIXA GERAÇÃO / POSSÍVEIS ANOMALIAS ---
    st.divider()
    st.markdown("## 🚨 Análise de geração e possíveis anomalias")
    st.caption(
        "Compara o desempenho diário da planta com uma referência estatística escolhida pelo usuário. "
        "A referência é calculada a partir dos próprios dados históricos válidos da planilha, quando disponível."
    )

    with st.expander("ℹ️ O que é a referência e como o dashboard decide sinalizar um dia?", expanded=True):
        st.markdown(
            """
            **O que significa referência?** É um valor de desempenho considerado típico para a própria planta. O dashboard calcula primeiro o índice diário:

            **Índice energia/irradiação = energia diária (kWh) ÷ irradiação diária (kWh/m²).**

            Depois compara o índice de cada dia com a referência selecionada. Por exemplo, com sensibilidade de **25%**, um dia é sinalizado quando seu índice fica **mais de 25% abaixo da referência** (isto é, abaixo de 75% do valor de referência).

            Para fazer a comparação, são considerados dias com pelo menos **0,50 kWh/m² de irradiação diária** e quantidade de amostras considerada completa. Dias com menos de 75% da quantidade típica de amostras são marcados como **Dados incompletos** e não entram no cálculo da referência.

            **Minha recomendação:** começar com a **mediana do mesmo mês do ano**. Ela compara, por exemplo, janeiros com outros janeiros disponíveis na planilha, reduzindo parte do efeito da sazonalidade. A mediana também é menos influenciada por dias extremos do que a média. Se houver menos de 5 dias válidos daquele mês, o dashboard usa automaticamente a mediana do histórico completo e informa isso na tabela.

            **Importante:** este índice é um indicador estatístico relativo, útil para triagem de dias suspeitos. Ele **não é o Performance Ratio (PR) oficial nem uma medição direta de eficiência**. O PR conforme as métricas usuais de monitoramento fotovoltaico também considera a potência nominal instalada e a irradiação no plano dos módulos. Esses dados e critérios precisam estar definidos para calcular o PR formalmente.

            Referências técnicas: [Sandia PV Performance Modeling Collaborative](https://pvpmc.sandia.gov/modeling-guide/5-ac-system-output/pv-performance-metrics/performance-ratio/) e [NREL — Performance of Photovoltaic Systems](https://www.nrel.gov/docs/fy20osti/75162.pdf).
            """
        )
        st.caption(
            "Fórmula do alerta: índice diário < referência aplicada × (1 − sensibilidade/100). "
            "A classificação é um alerta estatístico, não um diagnóstico automático de defeito."
        )

    if potencia_col:
        df_anomalia_base = df.dropna(subset=[potencia_col]).copy()
        df_anomalia_base['_Energia_Intervalo_kWh'] = df_anomalia_base[potencia_col] * 0.25 / 1000
        agregacoes_diarias = {
            'Energia_kWh': ('_Energia_Intervalo_kWh', lambda s: s.sum(min_count=1)),
            'Amostras': (potencia_col, 'count'),
            'Potencia_Media': (potencia_col, 'mean'),
            'Potencia_Maxima': (potencia_col, 'max')
        }
        df_diario_energia = (
            df_anomalia_base.groupby('Dia_Data')
            .agg(**agregacoes_diarias)
            .reset_index()
        )
        df_diario_energia['Mes_Num'] = pd.to_datetime(df_diario_energia['Dia_Data']).dt.month

        if irrad_col:
            df_irrad_diaria = df.dropna(subset=[irrad_col]).copy()
            # Irradiância (W/m²) integrada em intervalos de 15 min -> kWh/m².
            df_irrad_diaria['_Irradiacao_Intervalo_kWh_m2'] = df_irrad_diaria[irrad_col] * 0.25 / 1000
            df_irrad_diaria = (
                df_irrad_diaria.groupby('Dia_Data')['_Irradiacao_Intervalo_kWh_m2']
                .sum(min_count=1)
                .reset_index(name='Irradiacao_kWh_m2')
            )
            df_diario_energia = df_diario_energia.merge(df_irrad_diaria, on='Dia_Data', how='left')
            denominador_irrad = df_diario_energia['Irradiacao_kWh_m2'].where(
                df_diario_energia['Irradiacao_kWh_m2'] > 0
            )
            df_diario_energia['Energia_por_Irradiacao'] = (
                df_diario_energia['Energia_kWh'] / denominador_irrad
            )

        # Dias com menos de 75% da quantidade típica de amostras não entram
        # na referência nem na classificação de anomalia, pois podem estar incompletos.
        amostras_tipicas = df_diario_energia['Amostras'].median()
        if pd.notna(amostras_tipicas) and amostras_tipicas > 0:
            df_diario_energia['Dados_Completos'] = df_diario_energia['Amostras'] >= (0.75 * amostras_tipicas)
        else:
            df_diario_energia['Dados_Completos'] = False

        if irrad_col:
            IRRADIACAO_MINIMA_REFERENCIA = 0.5
            condicao_referencia = (
                df_diario_energia['Irradiacao_kWh_m2'].notna()
                & (df_diario_energia['Irradiacao_kWh_m2'] >= IRRADIACAO_MINIMA_REFERENCIA)
                & df_diario_energia['Dados_Completos']
                & df_diario_energia['Energia_por_Irradiacao'].notna()
                & (df_diario_energia['Energia_por_Irradiacao'] > 0)
            )
            dias_com_irradiacao = df_diario_energia.loc[condicao_referencia].copy()
            referencia_mediana_global = (
                float(dias_com_irradiacao['Energia_por_Irradiacao'].median())
                if not dias_com_irradiacao.empty else None
            )
            referencia_media_global = (
                float(dias_com_irradiacao['Energia_por_Irradiacao'].mean())
                if not dias_com_irradiacao.empty else None
            )

            metodos_referencia = [
                "Mediana do mesmo mês do ano (recomendada)",
                "Mediana do histórico completo",
                "Média do histórico completo",
                "Valor manual"
            ]
            col_ref, col_sens, col_badge = st.columns([3, 5, 1])
            with col_ref:
                metodo_referencia = st.selectbox(
                    "Como definir a referência?",
                    options=metodos_referencia,
                    index=0,
                    key="metodo_referencia_anomalia",
                    help=(
                        "A mediana do mesmo mês compara cada mês do calendário com o mesmo mês dos outros anos. "
                        "Se houver menos de 5 dias válidos naquele mês, usa a mediana global."
                    )
                )
            with col_sens:
                limite_amostras = st.slider(
                    "Sensibilidade para sinalizar desempenho abaixo da referência:",
                    min_value=10,
                    max_value=50,
                    value=20,
                    step=5,
                    format="%d",
                    help=(
                        "Exemplo: 25% sinaliza quando o índice diário fica abaixo de 75% da referência. "
                        "Isso não representa uma tolerância oficial do fabricante."
                    )
                )
            with col_badge:
                st.markdown(
                    f'<div class="sensitivity-badge">{limite_amostras}%</div>',
                    unsafe_allow_html=True
                )

            referencia_manual = None
            if metodo_referencia == "Valor manual":
                valor_padrao_manual = referencia_mediana_global if referencia_mediana_global and referencia_mediana_global > 0 else 0.5
                referencia_manual = st.number_input(
                    "Índice de referência manual (kWh ÷ kWh/m²)",
                    min_value=0.0001,
                    max_value=100000.0,
                    value=float(valor_padrao_manual),
                    step=0.01,
                    format="%.4f",
                    help=(
                        "Informe o índice energia/irradiação que deseja adotar como meta de comparação. "
                        "Use um valor obtido de um período comprovadamente saudável ou definido em um estudo técnico."
                    )
                )

            # A referência é materializada por dia para que cada linha da tabela
            # mostre exatamente o valor usado em sua classificação.
            df_diario_energia['Referencia_Indice'] = float('nan')
            df_diario_energia['Dias_Referencia'] = 0
            df_diario_energia['Metodo_Referencia_Usado'] = 'Sem referência suficiente'

            if metodo_referencia == "Mediana do mesmo mês do ano (recomendada)":
                estatisticas_mensais = (
                    dias_com_irradiacao.groupby('Mes_Num')['Energia_por_Irradiacao']
                    .agg(['median', 'count'])
                )
                for mes_num, estatistica in estatisticas_mensais.iterrows():
                    mascara_mes = df_diario_energia['Mes_Num'] == int(mes_num)
                    quantidade_mes = int(estatistica['count'])
                    if quantidade_mes >= 5:
                        df_diario_energia.loc[mascara_mes, 'Referencia_Indice'] = float(estatistica['median'])
                        df_diario_energia.loc[mascara_mes, 'Dias_Referencia'] = quantidade_mes
                        df_diario_energia.loc[mascara_mes, 'Metodo_Referencia_Usado'] = f'Mediana de {quantidade_mes} dias do mesmo mês'
                    elif referencia_mediana_global is not None:
                        df_diario_energia.loc[mascara_mes, 'Referencia_Indice'] = referencia_mediana_global
                        df_diario_energia.loc[mascara_mes, 'Dias_Referencia'] = len(dias_com_irradiacao)
                        df_diario_energia.loc[mascara_mes, 'Metodo_Referencia_Usado'] = f'Mediana global (fallback: {quantidade_mes} dias no mês)'
                # Meses sem nenhuma observação válida também recebem a mediana global, se existir.
                meses_sem_linha = ~df_diario_energia['Mes_Num'].isin(estatisticas_mensais.index)
                if referencia_mediana_global is not None:
                    df_diario_energia.loc[meses_sem_linha, 'Referencia_Indice'] = referencia_mediana_global
                    df_diario_energia.loc[meses_sem_linha, 'Dias_Referencia'] = len(dias_com_irradiacao)
                    df_diario_energia.loc[meses_sem_linha, 'Metodo_Referencia_Usado'] = 'Mediana global (sem amostra mensal)'

            elif metodo_referencia == "Mediana do histórico completo":
                if referencia_mediana_global is not None:
                    df_diario_energia['Referencia_Indice'] = referencia_mediana_global
                    df_diario_energia['Dias_Referencia'] = len(dias_com_irradiacao)
                    df_diario_energia['Metodo_Referencia_Usado'] = 'Mediana do histórico completo'

            elif metodo_referencia == "Média do histórico completo":
                if referencia_media_global is not None:
                    df_diario_energia['Referencia_Indice'] = referencia_media_global
                    df_diario_energia['Dias_Referencia'] = len(dias_com_irradiacao)
                    df_diario_energia['Metodo_Referencia_Usado'] = 'Média do histórico completo'

            elif metodo_referencia == "Valor manual":
                df_diario_energia['Referencia_Indice'] = float(referencia_manual)
                df_diario_energia['Dias_Referencia'] = 0
                df_diario_energia['Metodo_Referencia_Usado'] = 'Referência manual definida pelo usuário'

            df_diario_energia['Limite_Alerta'] = (
                df_diario_energia['Referencia_Indice'] * (1 - limite_amostras / 100)
            )
            df_diario_energia['Desvio_Referencia_pct'] = (
                (df_diario_energia['Energia_por_Irradiacao'] / df_diario_energia['Referencia_Indice'] - 1) * 100
            )

            condicao_comparavel = (
                df_diario_energia['Irradiacao_kWh_m2'].notna()
                & (df_diario_energia['Irradiacao_kWh_m2'] >= IRRADIACAO_MINIMA_REFERENCIA)
                & df_diario_energia['Dados_Completos']
                & df_diario_energia['Energia_por_Irradiacao'].notna()
            )
            condicao_com_referencia = (
                condicao_comparavel
                & df_diario_energia['Referencia_Indice'].notna()
                & (df_diario_energia['Referencia_Indice'] > 0)
            )
            df_diario_energia['Classificacao'] = 'Sem irradiância suficiente'
            df_diario_energia.loc[
                condicao_comparavel & ~condicao_com_referencia,
                'Classificacao'
            ] = 'Sem referência suficiente'
            df_diario_energia.loc[condicao_com_referencia, 'Classificacao'] = 'Dentro da referência'
            condicao_anomalia = (
                condicao_com_referencia
                & (df_diario_energia['Energia_por_Irradiacao'] < df_diario_energia['Limite_Alerta'])
            )
            df_diario_energia.loc[condicao_anomalia, 'Classificacao'] = 'Possível anomalia'
        else:
            limite_amostras = 20
            df_diario_energia['Classificacao'] = 'Menor geração (sem ajuste por irradiância)'

        df_diario_energia.loc[~df_diario_energia['Dados_Completos'], 'Classificacao'] = 'Dados incompletos'

        if not df_diario_energia.empty:
            menor_dia = df_diario_energia.loc[df_diario_energia['Energia_kWh'].idxmin()]
            maior_dia = df_diario_energia.loc[df_diario_energia['Energia_kWh'].idxmax()]
            ka, kb, kc = st.columns(3)
            with ka:
                st.metric("Menor geração diária", f"{menor_dia['Energia_kWh']:.2f} kWh", delta=menor_dia['Dia_Data'].strftime('%d/%m/%Y'), delta_color="off")
            with kb:
                st.metric("Maior geração diária", f"{maior_dia['Energia_kWh']:.2f} kWh", delta=maior_dia['Dia_Data'].strftime('%d/%m/%Y'), delta_color="off")
            with kc:
                qtd_anomalias = int((df_diario_energia['Classificacao'] == 'Possível anomalia').sum())
                st.metric("Possíveis anomalias", str(qtd_anomalias))

            if irrad_col:
                met_ref_col, met_ref_dias_col, met_irrad_col = st.columns(3)
                with met_ref_col:
                    if metodo_referencia == "Mediana do mesmo mês do ano (recomendada)":
                        valor_ref_card = f"{referencia_mediana_global:.4f}" if referencia_mediana_global is not None else "N/A"
                        st.metric("Mediana global de apoio", valor_ref_card)
                    elif metodo_referencia == "Mediana do histórico completo":
                        valor_ref_card = f"{referencia_mediana_global:.4f}" if referencia_mediana_global is not None else "N/A"
                        st.metric("Referência global", valor_ref_card)
                    elif metodo_referencia == "Média do histórico completo":
                        valor_ref_card = f"{referencia_media_global:.4f}" if referencia_media_global is not None else "N/A"
                        st.metric("Referência global", valor_ref_card)
                    else:
                        st.metric("Referência manual", f"{referencia_manual:.4f}")
                with met_ref_dias_col:
                    st.metric("Dias válidos para referência", str(len(dias_com_irradiacao)))
                with met_irrad_col:
                    st.metric("Irradiação mínima comparável", "0,50 kWh/m²/dia")

                st.caption(
                    f"Método selecionado: **{metodo_referencia}**. Sensibilidade: **{limite_amostras}%**. "
                    "A referência é um índice relativo da própria série histórica; ela não representa uma meta de fabricante."
                )

            df_energia_plot = df_diario_energia.sort_values('Dia_Data')
            fig_energia_dias = px.bar(
                df_energia_plot,
                x='Dia_Data',
                y='Energia_kWh',
                color='Classificacao',
                title="Energia estimada por dia e classificação",
                color_discrete_map={
                    'Dentro da referência': '#25A56A',
                    'Possível anomalia': '#E74C3C',
                    'Menor geração (sem ajuste por irradiância)': '#E67E22',
                    'Sem referência suficiente': '#7F8C8D',
                    'Sem irradiância suficiente': '#3498DB',
                    'Dados incompletos': '#8E44AD'
                }
            )
            fig_energia_dias.update_layout(
                xaxis_title="Dia",
                yaxis_title="Energia estimada (kWh)",
                hovermode="x unified",
                margin=dict(l=15, r=15, t=65, b=15)
            )
            exibir_grafico(fig_energia_dias)

            if irrad_col:
                # Gráfico específico para tornar visível a referência usada na classificação.
                df_indice_plot = df_diario_energia.loc[condicao_com_referencia].sort_values('Dia_Data').copy()
                if not df_indice_plot.empty:
                    fig_indice_ref = go.Figure()
                    fig_indice_ref.add_trace(go.Scatter(
                        x=df_indice_plot['Dia_Data'],
                        y=df_indice_plot['Energia_por_Irradiacao'],
                        mode='lines+markers',
                        name='Índice diário observado',
                        line=dict(color='#2D9CDB', width=2),
                        marker=dict(size=6),
                        customdata=df_indice_plot[['Referencia_Indice', 'Limite_Alerta', 'Desvio_Referencia_pct']],
                        hovertemplate=(
                            'Dia: %{x|%d/%m/%Y}<br>Índice observado: %{y:.4f}'
                            '<br>Referência: %{customdata[0]:.4f}'
                            '<br>Limite de alerta: %{customdata[1]:.4f}'
                            '<br>Desvio: %{customdata[2]:.1f}%<extra></extra>'
                        )
                    ))
                    fig_indice_ref.add_trace(go.Scatter(
                        x=df_indice_plot['Dia_Data'],
                        y=df_indice_plot['Referencia_Indice'],
                        mode='lines',
                        name='Referência aplicada',
                        line=dict(color='#25A56A', width=2, dash='solid')
                    ))
                    fig_indice_ref.add_trace(go.Scatter(
                        x=df_indice_plot['Dia_Data'],
                        y=df_indice_plot['Limite_Alerta'],
                        mode='lines',
                        name=f'Limite de alerta (-{limite_amostras}%)',
                        line=dict(color='#E74C3C', width=2, dash='dash')
                    ))
                    fig_indice_ref.update_layout(
                        title="Índice energia/irradiação: dias observados × referência",
                        xaxis_title="Dia",
                        yaxis_title="Índice energia/irradiação (kWh ÷ kWh/m²)",
                        hovermode="x unified",
                        margin=dict(l=15, r=15, t=65, b=15),
                        legend_title="Séries"
                    )
                    exibir_grafico(fig_indice_ref)

                st.markdown("#### Dias com possível desempenho abaixo da referência")
                st.caption(
                    "A tabela mostra o índice medido, a referência realmente aplicada àquela data e o limite "
                    "abaixo do qual o dia é sinalizado. Em referências sazonais, o valor pode variar conforme o mês."
                )
                df_suspeitos = df_diario_energia[
                    df_diario_energia['Classificacao'].isin(['Possível anomalia', 'Dados incompletos'])
                ].copy()
                if not df_suspeitos.empty:
                    colunas_tabela = [
                        'Dia_Data', 'Energia_kWh', 'Irradiacao_kWh_m2',
                        'Energia_por_Irradiacao', 'Referencia_Indice', 'Limite_Alerta',
                        'Desvio_Referencia_pct', 'Dias_Referencia',
                        'Metodo_Referencia_Usado', 'Amostras', 'Classificacao'
                    ]
                    tabela_suspeitos = df_suspeitos[colunas_tabela].sort_values(
                        ['Classificacao', 'Desvio_Referencia_pct'],
                        ascending=[True, True],
                        na_position='last'
                    ).rename(columns={
                        'Dia_Data': 'Dia',
                        'Energia_kWh': 'Energia (kWh)',
                        'Irradiacao_kWh_m2': 'Irradiação (kWh/m²)',
                        'Energia_por_Irradiacao': 'Índice observado',
                        'Referencia_Indice': 'Referência usada',
                        'Limite_Alerta': 'Limite de alerta',
                        'Desvio_Referencia_pct': 'Desvio da referência (%)',
                        'Dias_Referencia': 'Dias na referência',
                        'Metodo_Referencia_Usado': 'Método aplicado',
                        'Amostras': 'Amostras',
                        'Classificacao': 'Classificação'
                    })
                    st.dataframe(
                        tabela_suspeitos,
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            'Energia (kWh)': st.column_config.NumberColumn(format='%.4f'),
                            'Irradiação (kWh/m²)': st.column_config.NumberColumn(format='%.4f'),
                            'Índice observado': st.column_config.NumberColumn(format='%.4f'),
                            'Referência usada': st.column_config.NumberColumn(format='%.4f'),
                            'Limite de alerta': st.column_config.NumberColumn(format='%.4f'),
                            'Desvio da referência (%)': st.column_config.NumberColumn(format='%.1f%%')
                        }
                    )
                else:
                    st.success("Nenhum dia foi sinalizado pelo critério selecionado.")
                st.info(
                    "A classificação é um alerta estatístico, não um diagnóstico de falha. Sombreamento, sujeira, "
                    "indisponibilidade, temperatura, diferenças de amostragem e falhas de sensores também podem "
                    "influenciar o resultado. Investigue os dias sinalizados antes de concluir que existe defeito."
                )
            else:
                st.warning(
                    "Não foi identificada uma coluna de irradiância. O painel mostra os dias de menor geração, "
                    "mas não classifica esses dias como anomalias de desempenho, pois não é possível separar "
                    "baixa radiação de possível falha usando apenas potência."
                )
                st.dataframe(
                    df_diario_energia.nsmallest(10, 'Energia_kWh')[['Dia_Data', 'Energia_kWh', 'Amostras', 'Classificacao']],
                    use_container_width=True,
                    hide_index=True
                )
        else:
            st.info("Não há registros suficientes de potência para calcular a geração diária.")
    else:
        st.info(
            "Não encontrei uma coluna identificável como potência. Para calcular energia diária "
            "e procurar dias com baixa geração, inclua uma coluna cujo nome contenha 'Power' ou 'Potência'."
        )




def main():
    # --- IDENTIDADE VISUAL E IMPORTAÇÃO ---
    st.sidebar.markdown(
        '<div class="fv-brand"><div class="fv-brand-icon">☀️</div>'
        '<div class="fv-brand-title">Usina<br>Fotovoltaica</div>'
        '<div class="fv-brand-subtitle">Dashboard de Geração</div></div>',
        unsafe_allow_html=True
    )
    st.sidebar.caption(f"Aplicação: Streamlit {st.__version__}")
    tema_visual = st.sidebar.selectbox(
        "Aparência da interface",
        ["Escuro suave", "Claro suave"],
        index=0,
        key="tema_dashboard",
        help="Escolha uma paleta equilibrada. O tema altera também o fundo dos gráficos."
    )
    aplicar_estilo_interface(tema_visual)

    st.markdown(
        """
        <div class="fv-hero">
            <div class="fv-hero-content">
                <div class="fv-hero-kicker">☀ MONITORAMENTO • ENERGIA FOTOVOLTAICA</div>
                <h1>Bem-vindo ao <span>Dashboard!</span></h1>
                <p>Acompanhe a geração, a irradiância e as condições térmicas da sua usina fotovoltaica.</p>
                <div class="fv-hero-line"></div>
            </div>
            <div class="fv-hero-chip">
                <div class="fv-hero-chip-icon">☀️</div>
                <div><strong>Energia solar</strong><small>Monitoramento da planta</small></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.sidebar.divider()
    st.sidebar.header("📁 Importação de Dados")
    uploaded_file = st.sidebar.file_uploader(
        "Carregue sua planilha (.csv, .xls, .xlsx)",
        type=['csv', 'xlsx', 'xls']
    )

    if uploaded_file is not None:
        with st.spinner("Carregando dados..."):
            df, col_data = load_and_clean_data(uploaded_file.getvalue(), uploaded_file.name)

        if df is not None:
            cols_reservadas = [
                col_data, 'Ano_Num', 'Mes_Num', 'Dia_Data', 'Hora_Tempo', 'Dia_Do_Mes',
                'Nome_Mes_Formatado', 'Semestre_Num', 'Semestre_Nome', 'Ano_Mes_Sort', 'Ano_Mes_Texto'
            ]
            var_cols = [c for c in df.columns if c not in cols_reservadas]
            if not var_cols:
                st.error("A planilha não possui variáveis numéricas para análise.")
                return

            # A navegação separa a página executiva das análises detalhadas.
            st.sidebar.divider()
            pagina_nav = st.sidebar.radio(
                "Navegação",
                ["🏠 Visão geral", "📈 Análises", "⚖️ Comparações", "ⓘ Sobre"],
                index=0,
                key="pagina_dashboard"
            )
            pagina = {
                "🏠 Visão geral": "Visão geral",
                "📈 Análises": "Análises",
                "⚖️ Comparações": "Comparações",
                "ⓘ Sobre": "Sobre"
            }[pagina_nav]

            # Identificação automática das principais grandezas, sem seletor na Visão geral.
            def localizar_col(condicao):
                """Localiza uma coluna pelo nome normalizado, retornando None se não existir."""
                return next((col for col in var_cols if condicao(str(col).lower())), None)

            # Alias para compatibilidade com versões anteriores do dashboard.
            localizar_coluna = localizar_col

            potencia_col = localizar_col(lambda nome: any(t in nome for t in ['power', 'potência', 'potencia']))
            irrad_col = localizar_col(lambda nome: any(t in nome for t in ['piranometro', 'irradi', 'irradiação', 'irradiacao']) or nome.strip() == 'g' or 'w/m²' in nome or 'w/m2' in nome)
            temperaturas = [
                col for col in var_cols
                if any(t in str(col).lower() for t in ['temp', 'temperatura', 'tmod', 'tcel', 'tamb'])
            ]
            temp_mod_col = next((col for col in temperaturas if any(t in str(col).lower() for t in ['mod', 'fv', 'panel', 'module', 'módulo', 'modulo'])), None)
            temp_cel_col = next((col for col in temperaturas if any(t in str(col).lower() for t in ['cel', 'cell'])), None)
            temp_amb_col = next((col for col in temperaturas if any(t in str(col).lower() for t in ['amb', 'ambiente', 'ambient'])), None)
            # Fallbacks para planilhas que têm uma única coluna de temperatura sem nome padronizado.
            if temp_mod_col is None and temperaturas:
                temp_mod_col = temperaturas[0]
            if temp_cel_col == temp_mod_col:
                temp_cel_col = None
            if temp_amb_col in (temp_mod_col, temp_cel_col):
                temp_amb_col = None

            # Saúde dos dados é comum às duas páginas.
            total_celulas = df[var_cols].size
            celulas_vazias = df[var_cols].isnull().sum().sum()
            pct_saude = ((total_celulas - celulas_vazias) / total_celulas) * 100 if total_celulas > 0 else 100
            if celulas_vazias > 0:
                st.warning(
                    f"⚠️ **Aviso de integridade:** foram identificadas **{celulas_vazias} células vazias/nulas** "
                    f"na planilha ({pct_saude:.1f}% de preenchimento). Os gráficos tratam essas lacunas sem interromper o painel."
                )
            else:
                st.success("✅ **Qualidade dos dados:** planilha 100% preenchida, sem células vazias.")

            if pagina == "Visão geral":
                exibir_visao_geral(
                    df, col_data, potencia_col, irrad_col,
                    temp_mod_col, temp_cel_col, temp_amb_col
                )

            elif pagina == "Sobre":
                st.markdown("## Sobre o painel")
                st.markdown(
                    """
                    <div class="section-intro">
                        Este painel organiza os dados históricos da planta fotovoltaica para acompanhar
                        a geração de energia, a irradiância e as temperaturas medidas pelos sensores.
                        Os resultados dependem das colunas disponíveis e da qualidade da planilha carregada.
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                info1, info2, info3 = st.columns(3)
                with info1:
                    with st.container(border=True):
                        st.metric("Registros carregados", f"{len(df):,}".replace(',', '.'))
                with info2:
                    with st.container(border=True):
                        st.metric("Variáveis numéricas", str(len(var_cols)))
                with info3:
                    with st.container(border=True):
                        st.metric("Período coberto", f"{df[col_data].min():%d/%m/%Y} – {df[col_data].max():%d/%m/%Y}")
                st.markdown("### Como utilizar")
                st.markdown(
                    "- **Visão geral:** resumo das principais variáveis, com seleção de dia, mês, ano ou histórico completo.\n"
                    "- **Análises:** escolha qualquer variável numérica e explore seus gráficos históricos.\n"
                    "- **Comparações:** compare dias, meses, anos e grandezas, além de consultar a análise de possíveis anomalias.\n"
                    "- **Importação:** carregue um arquivo CSV ou Excel no menu lateral."
                )

            else:
                st.sidebar.divider()
                st.sidebar.header("⚙️ Configurações da página")
                variavel_y = st.sidebar.selectbox(
                    "Variável para analisar (Eixo Y):",
                    var_cols,
                    key="variavel_analise"
                )

                if pagina == "Análises":
                    modo_exibicao = st.sidebar.radio(
                        "Layout dos gráficos:",
                        ["📊 Modo Grid (3 Simultâneos)", "🔍 Modo Foco (Ampliado)"],
                        key="modo_exibicao_analises"
                    )
                    tipo_grafico = st.sidebar.selectbox(
                        "Estilo dos gráficos:",
                        ["Pontos e Linhas", "Linhas", "Colunas", "Pontos"],
                        key="tipo_grafico_analises"
                    )

                    variavel_temperatura = ('temp' in str(variavel_y).lower() or 'temperatura' in str(variavel_y).lower())

                    # Busca a data exata em que ocorreu o valor máximo.
                    def obter_data_maxima(col_nome):
                        if col_nome and not df[col_nome].dropna().empty:
                            idx_max = df[col_nome].idxmax()
                            return df.loc[idx_max, col_data].strftime('%d/%m/%Y')
                        return "N/A"

                    data_pot_max = obter_data_maxima(potencia_col)
                    data_temp_max = obter_data_maxima(temp_mod_col)
                    data_irrad_max = obter_data_maxima(irrad_col)

                    if variavel_temperatura:
                        indicadores_col, termico_col = st.columns([1.05, 0.95], gap="large")
                        with indicadores_col:
                            st.markdown("### 📊 Indicadores gerais da planta")
                            k1, k2 = st.columns(2)
                            with k1:
                                with st.container(border=True):
                                    val_p = f"{df[potencia_col].max():.2f} W" if potencia_col else "N/A"
                                    st.metric("Potência Máxima", val_p, delta=f"📅 {data_pot_max}", delta_color="off")
                            with k2:
                                with st.container(border=True):
                                    val_e = f"{(df[potencia_col].sum() * 0.25) / 1000:.2f} kWh" if potencia_col else "N/A"
                                    st.metric("Energia Estimada Total", val_e)
                            k3, k4 = st.columns(2)
                            with k3:
                                with st.container(border=True):
                                    val_t = f"{df[temp_mod_col].max():.1f} °C" if temp_mod_col else "N/A"
                                    st.metric("Temp. Máxima Módulo", val_t, delta=f"📅 {data_temp_max}", delta_color="off")
                            with k4:
                                with st.container(border=True):
                                    val_i = f"{df[irrad_col].max():.1f} W/m²" if irrad_col else "N/A"
                                    st.metric("Irradiância Máxima", val_i, delta=f"📅 {data_irrad_max}", delta_color="off")
                        with termico_col:
                            exibir_condicoes_termicas(df, variavel_y, irrad_col)
                    else:
                        st.markdown("### 📊 Indicadores gerais do período")
                        c1, c2, c3, c4 = st.columns(4)
                        with c1:
                            with st.container(border=True):
                                val_p = f"{df[potencia_col].max():.2f} W" if potencia_col else "N/A"
                                st.metric("Potência Máxima", val_p, delta=f"📅 {data_pot_max}", delta_color="off")
                        with c2:
                            with st.container(border=True):
                                val_e = f"{(df[potencia_col].sum() * 0.25) / 1000:.2f} kWh" if potencia_col else "N/A"
                                st.metric("Energia Estimada Total", val_e)
                        with c3:
                            with st.container(border=True):
                                val_t = f"{df[temp_mod_col].max():.1f} °C" if temp_mod_col else "N/A"
                                st.metric("Temp. Máxima Módulo", val_t, delta=f"📅 {data_temp_max}", delta_color="off")
                        with c4:
                            with st.container(border=True):
                                val_i = f"{df[irrad_col].max():.1f} W/m²" if irrad_col else "N/A"
                                st.metric("Irradiância Máxima", val_i, delta=f"📅 {data_irrad_max}", delta_color="off")

                    # --- DESTAQUES DE PERFORMANCE ---
                    st.markdown(f"### 🏆 Destaques de Maior Valor para: `{variavel_y}`")
            
                    df_dia_grp = df.groupby('Dia_Data')[variavel_y].mean().reset_index()
                    top_dia_row = (df_dia_grp.loc[df_dia_grp[variavel_y].idxmax()]
                                   if not df_dia_grp.empty and df_dia_grp[variavel_y].notna().any()
                                   else None)

                    df_mes_grp_total = df.groupby(['Ano_Num', 'Mes_Num', 'Nome_Mes_Formatado'])[variavel_y].mean().reset_index()
                    top_mes_row = (df_mes_grp_total.loc[df_mes_grp_total[variavel_y].idxmax()]
                                   if not df_mes_grp_total.empty and df_mes_grp_total[variavel_y].notna().any()
                                   else None)

                    ct1, ct2 = st.columns(2)
                    with ct1:
                        with st.container(border=True):
                            if top_dia_row is not None:
                                st.metric("🥇 Dia de Maior Média", f"{top_dia_row['Dia_Data'].strftime('%d/%m/%Y')}", f"Média: {top_dia_row[variavel_y]:.2f}")
                            else:
                                st.metric("🥇 Dia de Maior Média", "N/A")
                    with ct2:
                        with st.container(border=True):
                            if top_mes_row is not None:
                                label_mes = f"{top_mes_row['Nome_Mes_Formatado']}/{int(top_mes_row['Ano_Num'])}"
                                st.metric("🏆 Mês de Maior Média", label_mes, f"Média: {top_mes_row[variavel_y]:.2f}")
                            else:
                                st.metric("🏆 Mês de Maior Média", "N/A")

                    st.divider()

                    # --- GRÁFICO HISTÓRICO COMPLETO (TODOS OS MESES DO ARQUIVO) ---
                    st.markdown(f"### 🌐 Visão Histórica Completa do Arquivo (`{variavel_y}`)")
                    st.caption("Visão contínua de todos os meses contidos na planilha importada, organizados cronologicamente.")

                    df_hist_grp = df.groupby(['Ano_Mes_Sort', 'Ano_Mes_Texto'])[variavel_y].mean().reset_index().sort_values('Ano_Mes_Sort')
            
                    fig_hist = criar_grafico_base(
                        df_hist_grp, 
                        x_col='Ano_Mes_Texto', 
                        y_col=variavel_y, 
                        titulo=f"Evolução Média Mensal de {variavel_y} (Todos os Meses do Arquivo)", 
                        tipo_grafico=tipo_grafico, 
                        cor='#8E44AD'
                    )
                    fig_hist.update_layout(xaxis=dict(title="Mês/Ano"), yaxis=dict(title=variavel_y))
                    exibir_grafico(fig_hist)

                    st.divider()

                    # --- GRÁFICOS INTEGRADOS (SEMESTRAL, MENSAL, DIÁRIO) ---
                    st.markdown("## 📈 Painel Integrado de Gráficos")
                    anos_disponiveis = sorted(df['Ano_Num'].dropna().unique())

                    if modo_exibicao == "📊 Modo Grid (3 Simultâneos)":
                        g1, g2, g3 = st.columns(3)
                
                        # CARD 1: SEMESTRAL
                        with g1:
                            with st.container(border=True):
                                st.markdown("#### 🗓️ Visão Semestral")
                                cs1, cs2 = st.columns(2)
                                with cs1:
                                    ano_semestral = st.selectbox("Ano:", anos_disponiveis, key='k_ano_semestral')
                                semestres_disp = sorted(df[df['Ano_Num'] == ano_semestral]['Semestre_Nome'].dropna().unique())
                                with cs2:
                                    semestre_sel = st.selectbox("Semestre:", semestres_disp, key='k_semestre_semestral')
                        
                                df_sem = df[(df['Ano_Num'] == ano_semestral) & (df['Semestre_Nome'] == semestre_sel)]
                                df_sem_grp = df_sem.groupby(['Mes_Num', 'Nome_Mes_Formatado'])[variavel_y].mean().reset_index().sort_values('Mes_Num')
                                fig_sem = criar_grafico_base(df_sem_grp, 'Nome_Mes_Formatado', variavel_y, f"Média Mensal ({semestre_sel}/{ano_semestral})", tipo_grafico, '#E67E22')
                                exibir_grafico(fig_sem)

                        # CARD 2: MENSAL
                        with g2:
                            with st.container(border=True):
                                st.markdown("#### 📆 Visão Mensal")
                                cm1, cm2 = st.columns(2)
                                with cm1:
                                    ano_mensal = st.selectbox("Ano:", anos_disponiveis, key='k_ano_mensal')
                                meses_disp = sorted(df[df['Ano_Num'] == ano_mensal]['Mes_Num'].dropna().unique())
                                with cm2:
                                    mes_mensal = st.selectbox("Mês:", meses_disp, key='k_mes_mensal')
                        
                                df_mes = df[(df['Ano_Num'] == ano_mensal) & (df['Mes_Num'] == mes_mensal)]
                                df_mes_grp = df_mes.groupby('Dia_Do_Mes')[variavel_y].mean().reset_index()
                                fig_mes = criar_grafico_base(df_mes_grp, 'Dia_Do_Mes', variavel_y, f"Média Diária ({mes_mensal}/{ano_mensal})", tipo_grafico, '#2980B9')
                                fig_mes.update_layout(xaxis=dict(tickmode='linear', dtick=1))
                                exibir_grafico(fig_mes)

                        # CARD 3: DIÁRIO
                        with g3:
                            with st.container(border=True):
                                st.markdown("#### 🕐 Visão Diária")
                                dias_disp = sorted(df['Dia_Data'].dropna().unique())
                                dia_diario = st.selectbox("Data:", dias_disp, key='k_dia_diario')
                        
                                df_dia = df[df['Dia_Data'] == dia_diario].sort_values(by=col_data)
                                fig_dia = criar_grafico_base(df_dia, col_data, variavel_y, f"Intradiário ({dia_diario.strftime('%d/%m/%Y')})", tipo_grafico, '#27AE60')
                                exibir_grafico(fig_dia)

                    else:
                        # MODO FOCO (AMPLIADO)
                        with st.container(border=True):
                            st.markdown("#### 🔍 Selecione o Gráfico para Ampliar")
                            opcao_foco = st.radio("Gráfico em Destaque:", ["🗓️ Semestral", "📆 Mensal", "🕐 Diário"], horizontal=True)
                    
                            if "Semestral" in opcao_foco:
                                cf1, cf2 = st.columns(2)
                                with cf1:
                                    ano_semestral = st.selectbox("Ano:", anos_disponiveis, key='foco_ano_s')
                                semestres_disp = sorted(df[df['Ano_Num'] == ano_semestral]['Semestre_Nome'].dropna().unique())
                                with cf2:
                                    semestre_sel = st.selectbox("Semestre:", semestres_disp, key='foco_semestre')
                                df_sem = df[(df['Ano_Num'] == ano_semestral) & (df['Semestre_Nome'] == semestre_sel)]
                                df_sem_grp = df_sem.groupby(['Mes_Num', 'Nome_Mes_Formatado'])[variavel_y].mean().reset_index().sort_values('Mes_Num')
                                fig_sem = criar_grafico_base(df_sem_grp, 'Nome_Mes_Formatado', variavel_y, f"Evolução Semestral ({semestre_sel}/{ano_semestral})", tipo_grafico, '#E67E22')
                                exibir_grafico(fig_sem)
                            elif "Mensal" in opcao_foco:
                                cf1, cf2 = st.columns(2)
                                with cf1:
                                    ano_mensal = st.selectbox("Ano:", anos_disponiveis, key='foco_ano_m')
                                meses_disp = sorted(df[df['Ano_Num'] == ano_mensal]['Mes_Num'].dropna().unique())
                                with cf2:
                                    mes_mensal = st.selectbox("Mês:", meses_disp, key='foco_mes')
                                df_mes = df[(df['Ano_Num'] == ano_mensal) & (df['Mes_Num'] == mes_mensal)]
                                df_mes_grp = df_mes.groupby('Dia_Do_Mes')[variavel_y].mean().reset_index()
                                fig_mes = criar_grafico_base(df_mes_grp, 'Dia_Do_Mes', variavel_y, f"Evolução Mensal ({mes_mensal}/{ano_mensal})", tipo_grafico, '#2980B9')
                                exibir_grafico(fig_mes)
                            else:
                                dias_disp = sorted(df['Dia_Data'].dropna().unique())
                                dia_diario = st.selectbox("Data:", dias_disp, key='foco_dia')
                                df_dia = df[df['Dia_Data'] == dia_diario].sort_values(by=col_data)
                                fig_dia = criar_grafico_base(df_dia, col_data, variavel_y, f"Evolução Diária ({dia_diario.strftime('%d/%m/%Y')})", tipo_grafico, '#27AE60')
                                exibir_grafico(fig_dia)

                    st.divider()

                    # --- SEÇÃO DO GRÁFICO DE PIZZA / ROSCA E EXPLICAÇÃO ---
                    st.markdown(f"### 🍕 Distribuição Média Mensal de `{variavel_y}`")
            
                    exp_col, pie_col = st.columns([1, 1.2])
            
                    with exp_col:
                        st.markdown("""
                        <div class="explanation-box">
                            <h4>💡 Como interpretar este gráfico?</h4>
                            <p>Este gráfico de rosca representa a <b>proporção percentual</b> que cada mês representa no valor médio acumulado da variável selecionada.</p>
                            <ul>
                                <li><b>Fatias Maiores:</b> Indicam os meses em que a variável analisada (ex: geração, irradiância ou tensão) operou com médias mais elevadas.</li>
                                <li><b>Fatias Menores:</b> Apontam meses de baixa produção ou períodos com maior incidência de nebulosidade e manutenções.</li>
                                <li><b>Interatividade:</b> Passe o ponteiro do mouse sobre qualquer fatia para consultar o nome do mês e o valor médio exato.</li>
                            </ul>
                        </div>
                        """, unsafe_allow_html=True)
            
                    with pie_col:
                        with st.container(border=True):
                            df_pie_grp = df.groupby('Nome_Mes_Formatado')[variavel_y].mean().reset_index()
                            df_pie_grp = df_pie_grp.dropna(subset=[variavel_y])
                            fig_pie = px.pie(
                                df_pie_grp, 
                                values=variavel_y, 
                                names='Nome_Mes_Formatado', 
                                hole=0.4,
                                title=f"Participação Percentual por Mês (`{variavel_y}`)",
                                color_discrete_sequence=px.colors.qualitative.Set3
                            )
                            fig_pie.update_traces(textinfo='percent+label')
                            fig_pie.update_layout(margin=dict(l=10, r=10, t=35, b=10))
                            exibir_grafico(fig_pie)

                    st.divider()

                    # --- EXPANDER PARA INSPEÇÃO DA PLANILHA ---
                    with st.expander("🔍 Inspecionar Tabela Completa e Dados Brutos"):
                        st.dataframe(df, use_container_width=True)

                elif pagina == "Comparações":
                    exibir_pagina_comparacoes(
                        df, col_data, var_cols, variavel_y, potencia_col, irrad_col
                    )


    else:
        st.info("Por favor, carregue a planilha de dados no menu lateral para iniciar o sistema.")


if __name__ == "__main__":
    main()
