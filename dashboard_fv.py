import html
import io
import re
import unicodedata
import urllib.parse
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Configuração da página
st.set_page_config(page_title="Monitoramento Fotovoltaico", page_icon="☀️", layout="wide")


# Faixas de referência configuráveis para classificação das condições térmicas.
# Os limites (baixa_max, intermediaria_max, elevada_max) são em °C.
# São parâmetros iniciais do dashboard, não limites normativos universais: devem ser
# conferidos com a ficha técnica do sensor, o fabricante e as condições de instalação.
# - Abaixo de baixa_max: Temperatura amena / baixa
# - Entre baixa_max e intermediaria_max: Temperatura intermediária / moderada
# - Entre intermediaria_max e elevada_max: Temperatura elevada
# - Acima ou igual a elevada_max: Temperatura muito elevada / alerta térmico
FAIXAS_TERMICAS_CONFIG = {
    "modulo": {
        "rotulo": "Módulo fotovoltaico",
        "palavras_chave": ("mod", "modulo", "fv", "pv", "painel", "placa", "celula", "célula", "module"),
        "limites": (30.0, 45.0, 60.0),
        "referencia_texto": "Faixa de referência para módulo FV (<30 °C | 30–45 °C | 45–60 °C | ≥60 °C)",
    },
    "ambiente": {
        "rotulo": "Temperatura ambiente",
        "palavras_chave": ("amb", "ambiente", "ar", "air", "extern", "ext", "meteo", "estacao", "estação"),
        "limites": (20.0, 28.0, 35.0),
        "referencia_texto": "Faixa de referência ambiente (<20 °C | 20–28 °C | 28–35 °C | ≥35 °C)",
    },
    "agua": {
        "rotulo": "Água / reservatório",
        "palavras_chave": ("agua", "água", "water", "reserv", "lago", "flut", "superf"),
        "limites": (22.0, 28.0, 33.0),
        "referencia_texto": "Faixa de referência de reservatório (<22 °C | 22–28 °C | 28–33 °C | ≥33 °C)",
    },
    "inversor": {
        "rotulo": "Inversor / equipamento",
        "palavras_chave": ("inv", "inversor", "inverter", "equip", "cab", "transf", "elet", "gabinete"),
        "limites": (40.0, 55.0, 70.0),
        "referencia_texto": "Faixa de referência para equipamento (<40 °C | 40–55 °C | 55–70 °C | ≥70 °C)",
    },
}


def obter_paleta_tema(tema_visual: str) -> dict:
    """Centraliza todas as cores dos modos Claro suave e Escuro suave."""
    if tema_visual == "Claro suave":
        return {
            "app_bg": "#E9F0EA",
            "sidebar_bg": "linear-gradient(180deg, #DCE8DF 0%, #E7F0E8 100%)",
            "panel": "#F6FAF5",
            "panel_alt": "#EDF4EC",
            "panel_hover": "#E1ECE2",
            "input_bg": "#FAFDF9",
            "text": "#1F362B",
            "muted": "#526A5D",
            "border": "#C8DACB",
            "border_strong": "#AFC9B5",
            "accent": "#7EA320",
            "accent_2": "#1E8E63",
            "accent_glow": "rgba(30, 142, 99, 0.18)",
            "blue": "#2E82A8",
            "shadow": "rgba(31, 54, 43, 0.09)",
            "grid": "#D5E2D7",
            "chart_paper": "#F6FAF5",
            "chart_plot": "#EFF5EE",
            "chart_text": "#233C30",
            "chart_hover": "#FFFFFF",
            "chart_template": "plotly_white",
            "code_bg": "#E2EEE4",
            "code_text": "#175E42",
            "hero_bg": (
                "radial-gradient(circle at 86% 20%, rgba(236, 198, 72, 0.24), transparent 28%),"
                "radial-gradient(circle at 70% 108%, rgba(46, 130, 168, 0.16), transparent 38%),"
                "linear-gradient(118deg, #D9EBDC 0%, #D4EAE4 52%, #ECEBD2 100%)"
            ),
            "hero_text": "#1D3429",
            "hero_sub": "rgba(29, 52, 41, 0.84)",
            "hero_kicker_text": "#1D6848",
            "hero_kicker_bg": "rgba(255, 255, 255, 0.62)",
            "hero_kicker_border": "rgba(30, 142, 99, 0.28)",
            "badge_var_bg": "rgba(30, 142, 99, 0.12)",
            "badge_var_text": "#146B49",
            "badge_var_border": "rgba(30, 142, 99, 0.34)",
            "badge_gen_bg": "rgba(186, 126, 15, 0.13)",
            "badge_gen_text": "#855506",
            "badge_gen_border": "rgba(186, 126, 15, 0.36)",
            "alert_info_bg": "#E8F3F5",
            "alert_success_bg": "#E5F3EA",
            "alert_warning_bg": "#F7F1DE",
            "alert_error_bg": "#F8E8E8",
            "color_scheme": "light",
        }

    return {
        "app_bg": "#182820",
        "sidebar_bg": "linear-gradient(180deg, #1B3027 0%, #20352B 100%)",
        "panel": "#22372D",
        "panel_alt": "#293F34",
        "panel_hover": "#304B3D",
        "input_bg": "#1D3128",
        "text": "#ECF4EC",
        "muted": "#B0C2B4",
        "border": "#3C5948",
        "border_strong": "#4C705B",
        "accent": "#D7EC55",
        "accent_2": "#39C58A",
        "accent_glow": "rgba(57, 197, 138, 0.22)",
        "blue": "#78C7E8",
        "shadow": "rgba(0, 0, 0, 0.24)",
        "grid": "#3A5144",
        "chart_paper": "#22372D",
        "chart_plot": "#1D3027",
        "chart_text": "#EAF3EB",
        "chart_hover": "#30473A",
        "chart_template": "plotly_dark",
        "code_bg": "#1A2D24",
        "code_text": "#D7EC55",
        "hero_bg": (
            "radial-gradient(circle at 86% 18%, rgba(215, 236, 85, 0.24), transparent 25%),"
            "radial-gradient(circle at 72% 110%, rgba(57, 197, 138, 0.24), transparent 36%),"
            "linear-gradient(115deg, #173D30 0%, #1D5642 48%, #264B3A 100%)"
        ),
        "hero_text": "#FFFFFF",
        "hero_sub": "rgba(244, 250, 242, 0.84)",
        "hero_kicker_text": "#E4F58C",
        "hero_kicker_bg": "rgba(8, 25, 18, 0.26)",
        "hero_kicker_border": "rgba(231, 248, 187, 0.34)",
        "badge_var_bg": "rgba(57, 197, 138, 0.16)",
        "badge_var_text": "#82ECC0",
        "badge_var_border": "rgba(57, 197, 138, 0.42)",
        "badge_gen_bg": "rgba(215, 236, 85, 0.15)",
        "badge_gen_text": "#E8F68D",
        "badge_gen_border": "rgba(215, 236, 85, 0.42)",
        "alert_info_bg": "#213B3B",
        "alert_success_bg": "#1F3B2F",
        "alert_warning_bg": "#3A3925",
        "alert_error_bg": "#3D2729",
        "color_scheme": "dark",
    }


def gerar_fundo_solar_svg_uri(tema_visual: str) -> str:
    """Gera um plano de fundo SVG discreto de usina fotovoltaica flutuante sobre reservatório."""
    if tema_visual == "Claro suave":
        sun_core = "#D9B338"
        sun_ray = "#8EB236"
        water_fill = "#7DB7C9"
        water_line = "#4A90A8"
        panel_fill = "#2B6A7A"
        panel_stroke = "#1E8E63"
        panel_grid = "#A8DCE3"
        float_base = "#6C9A8B"
        opacity_scene = "0.14"
    else:
        sun_core = "#E5F57A"
        sun_ray = "#39C58A"
        water_fill = "#2B6D7D"
        water_line = "#62C2D8"
        panel_fill = "#19434F"
        panel_stroke = "#5BE0A8"
        panel_grid = "#8AE8CF"
        float_base = "#3A6D60"
        opacity_scene = "0.18"

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">
      <defs>
        <radialGradient id="sunHalo" cx="88%" cy="10%" r="34%">
          <stop offset="0%" stop-color="{sun_core}" stop-opacity="0.55"/>
          <stop offset="45%" stop-color="{sun_ray}" stop-opacity="0.16"/>
          <stop offset="100%" stop-color="{sun_ray}" stop-opacity="0"/>
        </radialGradient>
        <linearGradient id="waterGrad" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stop-color="{water_fill}" stop-opacity="0"/>
          <stop offset="52%" stop-color="{water_fill}" stop-opacity="0.18"/>
          <stop offset="100%" stop-color="{water_fill}" stop-opacity="0.42"/>
        </linearGradient>
        <linearGradient id="panelSurf" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="{panel_stroke}" stop-opacity="0.55"/>
          <stop offset="100%" stop-color="{panel_fill}" stop-opacity="0.88"/>
        </linearGradient>
      </defs>

      <rect width="1600" height="900" fill="url(#sunHalo)"/>

      <g opacity="{opacity_scene}">
        <!-- Raios solares sutis no quadrante superior direito -->
        <g stroke="{sun_core}" stroke-width="1.6" stroke-linecap="round" opacity="0.55">
          <line x1="1410" y1="88" x2="1220" y2="165"/>
          <line x1="1410" y1="88" x2="1285" y2="255"/>
          <line x1="1410" y1="88" x2="1370" y2="300"/>
          <line x1="1410" y1="88" x2="1475" y2="290"/>
          <line x1="1410" y1="88" x2="1170" y2="95"/>
        </g>
        <circle cx="1410" cy="88" r="52" fill="{sun_core}" opacity="0.32"/>
        <circle cx="1410" cy="88" r="88" fill="none" stroke="{sun_core}" stroke-width="1.4" stroke-dasharray="6 8" opacity="0.45"/>

        <!-- Superfície de reservatório na parte inferior -->
        <path d="M0 645 Q400 618 800 645 T1600 636 L1600 900 L0 900 Z" fill="url(#waterGrad)"/>
        <g fill="none" stroke="{water_line}" stroke-width="1.5" opacity="0.55">
          <path d="M40 705 Q160 694 280 705 T520 705"/>
          <path d="M1020 725 Q1160 714 1300 725 T1560 725"/>
          <path d="M180 790 Q340 778 500 790 T820 790"/>
          <path d="M880 835 Q1040 822 1200 835 T1520 835"/>
          <path d="M70 860 Q210 848 350 860 T630 860"/>
        </g>

        <!-- Bloco flutuante esquerdo (perspectiva isométrica suave) -->
        <g transform="translate(55, 675)">
          <polygon points="10,74 235,34 318,74 93,116" fill="{float_base}" opacity="0.55"/>
          <polygon points="18,64 115,46 150,64 53,82" fill="url(#panelSurf)" stroke="{panel_stroke}" stroke-width="1.4"/>
          <polygon points="124,44 221,26 256,44 159,62" fill="url(#panelSurf)" stroke="{panel_stroke}" stroke-width="1.4"/>
          <polygon points="62,86 159,68 194,86 97,104" fill="url(#panelSurf)" stroke="{panel_stroke}" stroke-width="1.4"/>
          <polygon points="168,66 265,48 300,66 203,84" fill="url(#panelSurf)" stroke="{panel_stroke}" stroke-width="1.4"/>
          <g stroke="{panel_grid}" stroke-width="0.8" opacity="0.55">
            <line x1="66" y1="55" x2="101" y2="73"/>
            <line x1="172" y1="35" x2="207" y2="53"/>
            <line x1="110" y1="77" x2="145" y2="95"/>
            <line x1="216" y1="57" x2="251" y2="75"/>
          </g>
        </g>

        <!-- Bloco flutuante direito (perspectiva 3D com reflexo no reservatório) -->
        <g transform="translate(1135, 650)">
          <polygon points="28,118 295,62 395,112 128,168" fill="{water_line}" opacity="0.22"/>
          <polygon points="22,96 290,40 390,90 122,146" fill="{float_base}" opacity="0.58"/>
          <polygon points="34,84 146,60 190,82 78,106" fill="url(#panelSurf)" stroke="{panel_stroke}" stroke-width="1.5"/>
          <polygon points="158,58 270,34 314,56 202,80" fill="url(#panelSurf)" stroke="{panel_stroke}" stroke-width="1.5"/>
          <polygon points="88,112 200,88 244,110 132,134" fill="url(#panelSurf)" stroke="{panel_stroke}" stroke-width="1.5"/>
          <polygon points="212,86 324,62 368,84 256,108" fill="url(#panelSurf)" stroke="{panel_stroke}" stroke-width="1.5"/>
          <g stroke="{panel_grid}" stroke-width="0.9" opacity="0.55">
            <line x1="90" y1="72" x2="134" y2="94"/>
            <line x1="214" y1="46" x2="258" y2="68"/>
            <line x1="144" y1="100" x2="188" y2="122"/>
            <line x1="268" y1="74" x2="312" y2="96"/>
          </g>
        </g>
      </g>
    </svg>
    """
    return "data:image/svg+xml," + urllib.parse.quote(svg.strip())


def gerar_hero_html(tema_visual: str) -> str:
    """Gera o cabeçalho principal com cena ilustrativa discreta de usina fotovoltaica flutuante."""
    if tema_visual == "Claro suave":
        sun_fill = "#E5B93A"
        sun_ring = "#7EA320"
        panel_fill = "#21747A"
        panel_hi = "#38A88C"
        water_col = "#3C8CA8"
        pontoon = "#7AA496"
    else:
        sun_fill = "#EBF87D"
        sun_ring = "#39C58A"
        panel_fill = "#18464E"
        panel_hi = "#43D19B"
        water_col = "#69C9DF"
        pontoon = "#2B5B4E"

    return f"""
    <div class="fv-hero">
        <div class="fv-hero-scene" aria-hidden="true">
            <svg viewBox="0 0 380 175" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <radialGradient id="heroSunGlow" cx="50%" cy="50%" r="50%">
                        <stop offset="0%" stop-color="{sun_fill}" stop-opacity="0.95"/>
                        <stop offset="55%" stop-color="{sun_fill}" stop-opacity="0.26"/>
                        <stop offset="100%" stop-color="{sun_fill}" stop-opacity="0"/>
                    </radialGradient>
                    <linearGradient id="heroPanelGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stop-color="{panel_hi}" stop-opacity="0.88"/>
                        <stop offset="100%" stop-color="{panel_fill}" stop-opacity="0.95"/>
                    </linearGradient>
                </defs>
                <!-- Sol e raios suaves -->
                <circle cx="305" cy="46" r="46" fill="url(#heroSunGlow)" class="fv-anim-pulse"/>
                <g class="fv-anim-spin" style="transform-origin: 305px 46px;" stroke="{sun_fill}" stroke-width="2" stroke-linecap="round" opacity="0.72">
                    <line x1="305" y1="8" x2="305" y2="19"/>
                    <line x1="305" y1="73" x2="305" y2="84"/>
                    <line x1="267" y1="46" x2="278" y2="46"/>
                    <line x1="332" y1="46" x2="343" y2="46"/>
                    <line x1="278" y1="19" x2="286" y2="27"/>
                    <line x1="324" y1="65" x2="332" y2="73"/>
                    <line x1="332" y1="19" x2="324" y2="27"/>
                    <line x1="286" y1="65" x2="278" y2="73"/>
                </g>
                <circle cx="305" cy="46" r="20" fill="{sun_fill}" opacity="0.95"/>
                <circle cx="305" cy="46" r="30" fill="none" stroke="{sun_ring}" stroke-width="1.2" opacity="0.55"/>

                <!-- Superfície de água do reservatório -->
                <path d="M18 136 Q105 124 195 136 T372 132 L372 175 L18 175 Z" fill="{water_col}" opacity="0.18"/>
                <g fill="none" stroke="{water_col}" stroke-width="1.5" stroke-linecap="round" opacity="0.55" class="fv-anim-water">
                    <path d="M35 148 Q78 142 120 148 T205 148"/>
                    <path d="M190 160 Q240 154 290 160 T360 160"/>
                    <path d="M75 166 Q120 161 165 166"/>
                </g>

                <!-- Conjunto de placas fotovoltaicas flutuantes em perspectiva -->
                <g class="fv-anim-float">
                    <polygon points="56,136 246,98 320,130 130,168" fill="{pontoon}" opacity="0.55"/>
                    <!-- Fileira traseira -->
                    <polygon points="74,122 152,106 184,120 106,136" fill="url(#heroPanelGrad)" stroke="{sun_ring}" stroke-width="1.2"/>
                    <polygon points="160,104 238,88 270,102 192,118" fill="url(#heroPanelGrad)" stroke="{sun_ring}" stroke-width="1.2"/>
                    <!-- Fileira frontal -->
                    <polygon points="112,140 190,124 222,138 144,154" fill="url(#heroPanelGrad)" stroke="{sun_ring}" stroke-width="1.2"/>
                    <polygon points="198,122 276,106 308,120 230,136" fill="url(#heroPanelGrad)" stroke="{sun_ring}" stroke-width="1.2"/>
                    <!-- Grade das células fotovoltaicas -->
                    <g stroke="#FFFFFF" stroke-width="0.7" opacity="0.45">
                        <line x1="113" y1="114" x2="145" y2="128"/>
                        <line x1="199" y1="96" x2="231" y2="110"/>
                        <line x1="151" y1="132" x2="183" y2="146"/>
                        <line x1="237" y1="114" x2="269" y2="128"/>
                        <line x1="90" y1="129" x2="168" y2="113"/>
                        <line x1="128" y1="147" x2="206" y2="131"/>
                    </g>
                </g>
            </svg>
        </div>
        <div class="fv-hero-content">
            <div class="fv-hero-kicker">☀ MONITORAMENTO • USINA FOTOVOLTAICA FLUTUANTE</div>
            <h1>Painel de Análise da Planta Fotovoltaica</h1>
            <p>Acompanhe geração, condições ambientais e desempenho da planta com análises históricas, comparativas e triagem estatística.</p>
        </div>
    </div>
    """


def aplicar_estilo_interface(tema_visual: str):
    """Aplica a identidade visual solar completa nos modos Escuro suave e Claro suave."""
    paleta = obter_paleta_tema(tema_visual)
    bg_svg_uri = gerar_fundo_solar_svg_uri(tema_visual)

    st.markdown(f"""
    <style>
    :root,
    html,
    body,
    .stApp,
    [data-testid="stApp"],
    [data-testid="stAppViewContainer"],
    [data-testid="stSidebar"],
    [data-baseweb="popover"],
    [data-baseweb="tooltip"] {{
        color-scheme: {paleta['color_scheme']};
        --background-color: {paleta['app_bg']};
        --secondary-background-color: {paleta['panel']};
        --text-color: {paleta['text']};
        --primary-color: {paleta['accent_2']};
        --fv-app-bg: {paleta['app_bg']};
        --fv-sidebar-bg: {paleta['sidebar_bg']};
        --fv-panel: {paleta['panel']};
        --fv-panel-alt: {paleta['panel_alt']};
        --fv-panel-hover: {paleta['panel_hover']};
        --fv-input-bg: {paleta['input_bg']};
        --fv-text: {paleta['text']};
        --fv-muted: {paleta['muted']};
        --fv-border: {paleta['border']};
        --fv-border-strong: {paleta['border_strong']};
        --fv-accent: {paleta['accent']};
        --fv-accent-2: {paleta['accent_2']};
        --fv-accent-glow: {paleta['accent_glow']};
        --fv-blue: {paleta['blue']};
        --fv-shadow: {paleta['shadow']};
        --fv-code-bg: {paleta['code_bg']};
        --fv-code-text: {paleta['code_text']};
        --fv-hero-bg: {paleta['hero_bg']};
        --fv-hero-text: {paleta['hero_text']};
        --fv-hero-sub: {paleta['hero_sub']};
        --fv-hero-kicker-text: {paleta['hero_kicker_text']};
        --fv-hero-kicker-bg: {paleta['hero_kicker_bg']};
        --fv-hero-kicker-border: {paleta['hero_kicker_border']};
        --fv-badge-var-bg: {paleta['badge_var_bg']};
        --fv-badge-var-text: {paleta['badge_var_text']};
        --fv-badge-var-border: {paleta['badge_var_border']};
        --fv-badge-gen-bg: {paleta['badge_gen_bg']};
        --fv-badge-gen-text: {paleta['badge_gen_text']};
        --fv-badge-gen-border: {paleta['badge_gen_border']};
        --fv-alert-info-bg: {paleta['alert_info_bg']};
        --fv-alert-success-bg: {paleta['alert_success_bg']};
        --fv-alert-warning-bg: {paleta['alert_warning_bg']};
        --fv-alert-error-bg: {paleta['alert_error_bg']};
    }}

    /* Plano de fundo principal com ilustração sutil de usina fotovoltaica flutuante */
    html, body, .stApp, [data-testid="stApp"] {{
        background-color: var(--fv-app-bg) !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stAppViewContainer"] {{
        background-color: var(--fv-app-bg) !important;
        background-image: url("{bg_svg_uri}") !important;
        background-repeat: no-repeat !important;
        background-position: center bottom !important;
        background-size: cover !important;
        background-attachment: fixed !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"],
    section.main {{
        background: transparent !important;
        color: var(--fv-text) !important;
    }}

    /* Áreas auxiliares e cabeçalho nativo */
    [data-testid="stBottom"],
    [data-testid="stBottomBlockContainer"],
    [data-testid="stStatusWidget"],
    footer {{
        background: var(--fv-app-bg) !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"] {{
        background: transparent !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stToolbar"] button,
    [data-testid="stHeader"] button,
    [data-testid="stHeader"] svg {{
        color: var(--fv-text) !important;
        fill: var(--fv-text) !important;
    }}

    /* O tema é controlado exclusivamente pelo seletor da barra lateral. */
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

    /* Barra lateral */
    [data-testid="stSidebar"] {{
        background: {paleta['sidebar_bg']} !important;
        border-right: 1px solid var(--fv-border) !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stSidebar"] > div:first-child,
    [data-testid="stSidebarContent"],
    [data-testid="stSidebarHeader"] {{
        background: transparent !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] small {{
        color: var(--fv-text) !important;
    }}
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{
        color: var(--fv-muted) !important;
    }}
    [data-testid="stSidebar"] svg,
    [data-testid="collapsedControl"] svg {{
        color: var(--fv-text) !important;
        fill: currentColor !important;
    }}
    [data-testid="collapsedControl"] button,
    [data-testid="stSidebarCollapseButton"] button {{
        background: var(--fv-panel-alt) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 10px !important;
    }}

    /* Tipografia geral */
    h1, h2, h3, h4, h5, h6, p {{
        text-wrap: pretty;
    }}
    label, span, div {{
        overflow-wrap: normal;
        word-break: normal;
    }}
    h1, h2, h3, h4, h5, h6 {{
        color: var(--fv-text) !important;
    }}
    h2 {{
        padding: 0.3rem 0 0.4rem 0.75rem;
        border-left: 4px solid var(--fv-accent-2);
        margin-top: 0.6rem;
    }}
    h3 {{
        color: var(--fv-accent-2) !important;
    }}
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] strong,
    [data-testid="stMarkdownContainer"] b,
    [data-testid="stMarkdownContainer"] span {{
        color: var(--fv-text) !important;
    }}
    /* Mantém a cor do tema também em rótulos e textos internos dos widgets. */
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] *,
    [data-testid="stRadio"] label,
    [data-testid="stRadio"] label p,
    [data-testid="stCheckbox"] label,
    [data-testid="stCheckbox"] label p,
    [data-testid="stToggle"] label,
    [data-testid="stDateInput"] label,
    [data-testid="stTimeInput"] label,
    [data-testid="stNumberInput"] label,
    [data-testid="stTextInput"] label,
    [data-testid="stSelectbox"] label,
    [data-testid="stMultiSelect"] label {{
        color: var(--fv-text) !important;
    }}
    input::placeholder,
    textarea::placeholder,
    [data-baseweb="input"] input::placeholder {{
        color: var(--fv-muted) !important;
        opacity: 0.82 !important;
    }}
    input:focus,
    textarea:focus,
    [data-baseweb="select"] > div:focus-within,
    [data-baseweb="input"] > div:focus-within {{
        outline-color: var(--fv-accent-2) !important;
        border-color: var(--fv-accent-2) !important;
        box-shadow: 0 0 0 1px var(--fv-accent-2) !important;
    }}
    [data-baseweb="calendar"],
    [data-baseweb="calendar"] *,
    [data-baseweb="popover"] [role="grid"] *,
    [data-baseweb="popover"] [role="gridcell"] {{
        color: var(--fv-text) !important;
    }}
    [data-testid="stForm"],
    [data-testid="stPopover"] > div {{
        color: var(--fv-text) !important;
    }}
    button:focus-visible,
    a:focus-visible {{
        outline: 2px solid var(--fv-accent-2) !important;
        outline-offset: 2px !important;
    }}
    [data-testid="stMarkdownContainer"] a {{
        color: var(--fv-accent-2) !important;
        font-weight: 600;
    }}
    [data-testid="stMarkdownContainer"] code,
    code {{
        background: var(--fv-code-bg) !important;
        color: var(--fv-code-text) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 6px !important;
        padding: 0.12rem 0.42rem !important;
        font-size: 0.88em !important;
    }}
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p,
    [data-testid="stWidgetLabel"] p {{
        color: var(--fv-muted) !important;
    }}
    hr {{
        border-color: var(--fv-border) !important;
        opacity: 0.85;
    }}

    /* Cabeçalhos de seção e etiquetas de tipo de análise */
    .fv-section-header {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 10px 14px;
        margin: 0.75rem 0 0.4rem 0;
        padding-bottom: 0.35rem;
        border-bottom: 1px solid var(--fv-border);
    }}
    .fv-section-title-group {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;
    }}
    .fv-section-num {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 28px;
        height: 26px;
        padding: 0 7px;
        border-radius: 8px;
        background: var(--fv-accent-glow);
        border: 1px solid var(--fv-border-strong);
        color: var(--fv-accent-2) !important;
        font-size: 0.78rem;
        font-weight: 800;
        letter-spacing: 0.04em;
    }}
    .fv-section-title-h2 {{
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        color: var(--fv-text) !important;
        font-size: 1.42rem !important;
        font-weight: 780 !important;
        line-height: 1.25;
    }}
    .fv-section-title-h3 {{
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        color: var(--fv-text) !important;
        font-size: 1.15rem !important;
        font-weight: 740 !important;
        line-height: 1.3;
    }}
    .fv-section-title-h4 {{
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        color: var(--fv-text) !important;
        font-size: 1.02rem !important;
        font-weight: 720 !important;
        line-height: 1.3;
    }}
    .fv-section-desc {{
        margin: 0.25rem 0 0.85rem 0;
        color: var(--fv-muted) !important;
        font-size: 0.9rem;
        line-height: 1.45;
    }}
    .fv-badge {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.055em;
        text-transform: uppercase;
        white-space: nowrap;
        line-height: 1.25;
    }}
    .fv-badge-variavel {{
        background: var(--fv-badge-var-bg);
        color: var(--fv-badge-var-text) !important;
        border: 1px solid var(--fv-badge-var-border);
    }}
    .fv-badge-geracao {{
        background: var(--fv-badge-gen-bg);
        color: var(--fv-badge-gen-text) !important;
        border: 1px solid var(--fv-badge-gen-border);
    }}
    .fv-card-header {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-bottom: 0.55rem;
    }}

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
    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {{
        color: var(--fv-muted) !important;
        font-weight: 650 !important;
    }}
    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] div {{
        color: var(--fv-accent-2) !important;
        font-size: 1.8rem !important;
        font-weight: 780 !important;
    }}
    [data-testid="stMetricDelta"],
    [data-testid="stMetricDelta"] div {{
        color: var(--fv-muted) !important;
        font-weight: 600 !important;
    }}

    /* Upload de arquivos (corrige fundo escuro no modo claro) */
    [data-testid="stFileUploader"] {{
        color: var(--fv-text) !important;
    }}
    [data-testid="stFileUploaderDropzone"] {{
        background: var(--fv-input-bg) !important;
        border: 1.5px dashed var(--fv-border-strong) !important;
        border-radius: 14px !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stFileUploaderDropzone"]:hover {{
        border-color: var(--fv-accent-2) !important;
        background: var(--fv-panel-hover) !important;
    }}
    [data-testid="stFileUploaderDropzone"] div,
    [data-testid="stFileUploaderDropzone"] span,
    [data-testid="stFileUploaderDropzone"] small,
    [data-testid="stFileUploaderFile"] div,
    [data-testid="stFileUploaderFile"] span,
    [data-testid="stFileUploaderFile"] small {{
        color: var(--fv-text) !important;
    }}
    [data-testid="stFileUploaderDropzone"] svg,
    [data-testid="stFileUploaderFile"] svg {{
        color: var(--fv-accent-2) !important;
        fill: var(--fv-accent-2) !important;
    }}
    [data-testid="stFileUploaderDropzone"] button {{
        background: var(--fv-panel-alt) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border-strong) !important;
        border-radius: 9px !important;
    }}
    [data-testid="stFileUploaderFile"] {{
        background: var(--fv-panel-alt) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 10px !important;
        padding: 6px 10px !important;
    }}

    /* Campos de seleção, filtros, inputs numéricos e botões */
    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div,
    [data-testid="stDateInput"] input,
    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    input,
    textarea {{
        background: var(--fv-input-bg) !important;
        color: var(--fv-text) !important;
        border-color: var(--fv-border) !important;
        border-radius: 10px !important;
    }}
    [data-testid="stNumberInput"] > div {{
        background: var(--fv-input-bg) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 10px !important;
    }}
    [data-testid="stNumberInput"] button {{
        background: var(--fv-panel-alt) !important;
        color: var(--fv-text) !important;
        border-color: var(--fv-border) !important;
    }}
    [data-testid="stNumberInput"] button svg {{
        fill: var(--fv-text) !important;
        color: var(--fv-text) !important;
    }}
    [data-baseweb="select"] span,
    [data-baseweb="select"] div,
    [data-baseweb="select"] input,
    [data-baseweb="select"] svg {{
        color: var(--fv-text) !important;
        fill: var(--fv-text) !important;
    }}
    [data-baseweb="popover"],
    [data-baseweb="popover"] > div,
    [data-baseweb="menu"],
    [data-baseweb="menu"] ul,
    [data-baseweb="popover"] ul,
    [role="listbox"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 12px !important;
        box-shadow: 0 10px 28px var(--fv-shadow) !important;
    }}
    [role="option"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
    }}
    [role="option"]:hover,
    [role="option"][aria-selected="true"] {{
        background: var(--fv-panel-hover) !important;
        color: var(--fv-accent-2) !important;
    }}
    [data-testid="stRadio"] label,
    [data-testid="stRadio"] p,
    [data-testid="stCheckbox"] label,
    [data-testid="stToggle"] label,
    [data-testid="stSlider"] label,
    [data-testid="stSelectSlider"] label {{
        color: var(--fv-text) !important;
    }}
    [data-testid="stSlider"] [data-baseweb="slider"] [role="slider"],
    [data-testid="stSelectSlider"] [data-baseweb="slider"] [role="slider"] {{
        border-color: var(--fv-accent-2) !important;
        background: var(--fv-accent-2) !important;
    }}
    [data-testid="stSpinner"] > div,
    [data-testid="stProgress"] > div {{
        color: var(--fv-accent-2) !important;
    }}
    [data-testid="stRadio"] input,
    [data-testid="stCheckbox"] input {{
        accent-color: var(--fv-accent-2) !important;
    }}
    [data-baseweb="tag"] {{
        background: var(--fv-accent-2) !important;
        color: #FFFFFF !important;
        border-radius: 8px !important;
    }}
    [data-baseweb="tag"] span,
    [data-baseweb="tag"] svg {{
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }}
    button[kind="secondary"],
    button[kind="primary"],
    button[kind="tertiary"] {{
        border-radius: 10px !important;
        border: 1px solid var(--fv-border) !important;
        transition: all 0.18s ease-in-out;
    }}
    button[kind="primary"] {{
        background: var(--fv-accent-2) !important;
        color: #FFFFFF !important;
    }}
    button[kind="secondary"],
    button[kind="tertiary"] {{
        background: var(--fv-panel-alt) !important;
        color: var(--fv-text) !important;
    }}
    button:hover {{
        filter: brightness(1.04);
        border-color: var(--fv-accent-2) !important;
    }}

    /* Tooltips e ícones de ajuda (?) */
    [data-testid="stTooltipIcon"] svg {{
        color: var(--fv-muted) !important;
        stroke: var(--fv-muted) !important;
    }}
    [data-baseweb="tooltip"],
    [data-baseweb="tooltip"] > div,
    [role="tooltip"],
    [data-testid="stTooltipContent"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border-strong) !important;
        border-radius: 10px !important;
        box-shadow: 0 8px 22px var(--fv-shadow) !important;
    }}
    [data-baseweb="tooltip"] p,
    [role="tooltip"] p {{
        color: var(--fv-text) !important;
    }}

    /* Abas */
    [data-baseweb="tab-list"] {{
        gap: 8px;
        border-bottom: 1px solid var(--fv-border) !important;
        background: transparent !important;
    }}
    [data-baseweb="tab-border"] {{
        background: var(--fv-border) !important;
    }}
    [data-baseweb="tab-highlight"] {{
        background: var(--fv-accent-2) !important;
    }}
    button[data-baseweb="tab"] {{
        background: var(--fv-panel-alt) !important;
        border: 1px solid var(--fv-border) !important;
        border-bottom: none !important;
        border-radius: 10px 10px 0 0 !important;
        color: var(--fv-muted) !important;
        padding: 0.45rem 0.95rem !important;
    }}
    button[data-baseweb="tab"] p {{
        color: var(--fv-muted) !important;
    }}
    button[data-baseweb="tab"][aria-selected="true"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-accent-2) !important;
        border-color: var(--fv-border-strong) !important;
        border-bottom: 3px solid var(--fv-accent-2) !important;
    }}
    button[data-baseweb="tab"][aria-selected="true"] p {{
        color: var(--fv-accent-2) !important;
        font-weight: 700 !important;
    }}

    /* Tabelas e Glide Data Grid */
    [data-testid="stDataFrame"],
    [data-testid="stTable"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 12px !important;
        overflow: hidden;
    }}
    [data-testid="stDataFrame"] {{
        --gdg-bg-cell: var(--fv-panel);
        --gdg-bg-cell-medium: var(--fv-panel-alt);
        --gdg-bg-header: var(--fv-panel-alt);
        --gdg-bg-header-has: var(--fv-panel-hover);
        --gdg-bg-header-hovered: var(--fv-panel-hover);
        --gdg-bg-bubble: var(--fv-panel-alt);
        --gdg-bg-bubble-selected: var(--fv-panel-hover);
        --gdg-bg-search-result: var(--fv-accent-glow);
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
    [data-testid="stTable"] table,
    [data-testid="stTable"] thead tr th,
    [data-testid="stTable"] tbody tr td {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border-color: var(--fv-border) !important;
    }}
    [data-testid="stTable"] thead tr th {{
        background: var(--fv-panel-alt) !important;
    }}
    [data-testid="stElementToolbar"] {{
        background: var(--fv-panel-alt) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 10px !important;
    }}
    [data-testid="stElementToolbar"] button,
    [data-testid="stElementToolbar"] svg {{
        color: var(--fv-text) !important;
        fill: var(--fv-text) !important;
    }}

    /* Expansores (corrige cabeçalho escuro no modo claro) */
    [data-testid="stExpander"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border) !important;
        border-radius: 14px !important;
        overflow: hidden;
    }}
    [data-testid="stExpander"] details,
    [data-testid="stExpander"] summary,
    [data-testid="stExpanderDetails"] {{
        background: var(--fv-panel) !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stExpander"] summary {{
        background: var(--fv-panel-alt) !important;
        padding: 0.75rem 1rem !important;
    }}
    [data-testid="stExpander"] summary:hover {{
        background: var(--fv-panel-hover) !important;
    }}
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary svg {{
        color: var(--fv-text) !important;
        fill: var(--fv-text) !important;
    }}

    /* Alertas (info, success, warning, error) */
    [data-testid="stAlert"] {{
        background: var(--fv-alert-info-bg) !important;
        color: var(--fv-text) !important;
        border: 1px solid var(--fv-border) !important;
        border-left: 4px solid var(--fv-accent-2) !important;
        border-radius: 12px !important;
    }}
    [data-testid="stAlert"] p,
    [data-testid="stAlert"] div,
    [data-testid="stAlert"] strong {{
        color: var(--fv-text) !important;
    }}
    [data-testid="stAlert"] svg {{
        color: var(--fv-accent-2) !important;
        fill: currentColor !important;
    }}
    .stAlert {{
        border-radius: 12px !important;
    }}

    /* Gráficos Plotly e Modebar */
    [data-testid="stPlotlyChart"] {{
        background: var(--fv-panel);
        border: 1px solid var(--fv-border);
        border-radius: 16px;
        padding: 9px 10px 4px 10px;
        box-shadow: 0 7px 20px var(--fv-shadow);
    }}
    [data-testid="stPlotlyChart"] .modebar-container {{
        display: block !important;
        opacity: 1 !important;
        visibility: visible !important;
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
    [data-testid="stPlotlyChart"] .modebar-btn {{
        opacity: 1 !important;
        color: var(--fv-text) !important;
    }}
    [data-testid="stPlotlyChart"] .modebar-btn svg,
    [data-testid="stPlotlyChart"] .modebar-btn path {{
        fill: var(--fv-text) !important;
    }}
    [data-testid="stPlotlyChart"] .modebar-btn:hover {{
        background: var(--fv-panel-hover) !important;
    }}

    /* Cabeçalho principal com cena solar flutuante */
    .fv-hero {{
        position: relative;
        overflow: hidden;
        padding: 26px 32px 25px 32px;
        margin: 0 0 20px 0;
        border: 1px solid var(--fv-border);
        border-radius: 22px;
        background: var(--fv-hero-bg);
        box-shadow: 0 12px 30px var(--fv-shadow);
    }}
    .fv-hero-content {{
        position: relative;
        z-index: 2;
        max-width: 740px;
    }}
    .fv-hero-scene {{
        position: absolute;
        right: 16px;
        bottom: -6px;
        width: 360px;
        height: 168px;
        z-index: 1;
        opacity: 0.92;
        pointer-events: none;
    }}
    .fv-hero-scene svg {{
        width: 100%;
        height: 100%;
    }}
    .fv-hero-kicker {{
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 6px 12px;
        margin-bottom: 10px;
        border: 1px solid var(--fv-hero-kicker-border);
        border-radius: 30px;
        background: var(--fv-hero-kicker-bg);
        color: var(--fv-hero-kicker-text) !important;
        font-size: 0.76rem;
        font-weight: 760;
        letter-spacing: 0.08em;
    }}
    .fv-hero h1 {{
        margin: 0 !important;
        color: var(--fv-hero-text) !important;
        font-size: clamp(1.68rem, 2.9vw, 2.42rem) !important;
        line-height: 1.13;
        letter-spacing: -0.03em;
    }}
    .fv-hero p {{
        max-width: 680px;
        margin: 9px 0 0 0;
        color: var(--fv-hero-sub) !important;
        font-size: 0.99rem;
        line-height: 1.48;
    }}

    /* Caixas explicativas e de introdução */
    .section-intro {{
        padding: 13px 16px;
        border-radius: 13px;
        background: linear-gradient(100deg, var(--fv-accent-glow), rgba(75, 159, 192, 0.10));
        border: 1px solid var(--fv-border);
        border-left: 4px solid var(--fv-accent-2);
        color: var(--fv-text) !important;
        margin: 4px 0 14px 0;
        font-size: 0.93rem;
        line-height: 1.48;
    }}
    .explanation-box {{
        background: linear-gradient(135deg, var(--fv-panel-alt), var(--fv-panel));
        border: 1px solid var(--fv-border);
        border-left: 4px solid var(--fv-blue);
        color: var(--fv-text) !important;
        padding: 16px 18px;
        border-radius: 14px;
        margin-bottom: 12px;
        font-size: 0.94rem;
        line-height: 1.5;
        box-shadow: 0 6px 18px var(--fv-shadow);
    }}
    .explanation-box h4 {{
        color: var(--fv-accent-2) !important;
        margin-top: 0 !important;
        margin-bottom: 0.55rem !important;
    }}
    .explanation-box p,
    .explanation-box li,
    .explanation-box b {{
        color: var(--fv-text) !important;
    }}

    /* Painel meteorológico-térmico animado */
    .thermal-station-card {{
        display: grid;
        grid-template-columns: 220px 1fr;
        gap: 20px;
        align-items: center;
        padding: 18px 20px;
        border-radius: 18px;
        border: 1px solid var(--fv-border);
        background:
            radial-gradient(circle at 12% 16%, var(--fv-accent-glow), transparent 44%),
            linear-gradient(125deg, var(--fv-panel-alt) 0%, var(--fv-panel) 100%);
        box-shadow: 0 10px 26px var(--fv-shadow);
        margin-top: 8px;
    }}
    .thermal-scene-box {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 10px 8px;
        border-radius: 15px;
        border: 1px solid var(--fv-border);
        background: var(--fv-input-bg);
    }}
    .thermal-scene-box svg {{
        width: 100%;
        max-width: 196px;
        height: 124px;
        display: block;
    }}
    .thermal-status-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        margin-top: 8px;
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        border: 1px solid transparent;
    }}
    .thermal-info-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 12px;
        margin-top: 12px;
    }}
    .thermal-kpi {{
        padding: 12px 14px;
        border-radius: 13px;
        border: 1px solid var(--fv-border);
        background: var(--fv-input-bg);
    }}
    .thermal-kpi-label {{
        font-size: 0.78rem;
        color: var(--fv-muted) !important;
        font-weight: 650;
        margin-bottom: 3px;
    }}
    .thermal-kpi-value {{
        font-size: 1.38rem;
        font-weight: 800;
        color: var(--fv-accent-2) !important;
        line-height: 1.25;
    }}
    .thermal-kpi-sub {{
        font-size: 0.76rem;
        color: var(--fv-muted) !important;
        margin-top: 2px;
    }}
    .thermal-headline {{
        font-size: 1.12rem;
        font-weight: 780;
        color: var(--fv-text) !important;
        margin: 0 0 4px 0;
    }}
    .thermal-desc {{
        font-size: 0.91rem;
        color: var(--fv-text) !important;
        margin: 0;
        line-height: 1.45;
    }}
    .thermal-meta {{
        margin-top: 10px;
        font-size: 0.79rem;
        color: var(--fv-muted) !important;
        line-height: 1.4;
    }}

    /* Sensibilidade e slider */
    .sensitivity-badge {{
        margin-top: 26px;
        padding: 10px 12px;
        border-radius: 12px;
        background: linear-gradient(120deg, var(--fv-panel-alt), var(--fv-panel-hover));
        border: 1px solid var(--fv-border);
        color: var(--fv-accent-2) !important;
        text-align: center;
        font-size: 1.05rem;
        font-weight: 800;
        white-space: nowrap;
        box-shadow: 0 4px 12px var(--fv-shadow);
    }}
    [data-testid="stSlider"] [role="slider"] {{
        border-color: var(--fv-accent-2) !important;
        background: var(--fv-accent-2) !important;
    }}
    [data-testid="stSlider"] [data-testid="stTickBarMin"],
    [data-testid="stSlider"] [data-testid="stTickBarMax"],
    [data-testid="stThumbValue"] {{
        color: var(--fv-text) !important;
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
        color: var(--fv-text) !important;
    }}

    /* Animações suaves (SVG + CSS) */
    @keyframes fvSpin {{
        from {{ transform: rotate(0deg); }}
        to {{ transform: rotate(360deg); }}
    }}
    @keyframes fvPulse {{
        0%, 100% {{ transform: scale(1); opacity: 0.85; }}
        50% {{ transform: scale(1.07); opacity: 1; }}
    }}
    @keyframes fvHeatRise {{
        0% {{ transform: translateY(6px); opacity: 0.15; }}
        50% {{ transform: translateY(-3px); opacity: 0.9; }}
        100% {{ transform: translateY(-12px); opacity: 0.12; }}
    }}
    @keyframes fvCloudDrift {{
        0%, 100% {{ transform: translateX(-5px); }}
        50% {{ transform: translateX(7px); }}
    }}
    @keyframes fvCloudDriftSlow {{
        0%, 100% {{ transform: translateX(6px); }}
        50% {{ transform: translateX(-6px); }}
    }}
    @keyframes fvFloatSoft {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-3px); }}
    }}
    @keyframes fvWaterShimmer {{
        0%, 100% {{ opacity: 0.35; transform: translateX(0px); }}
        50% {{ opacity: 0.75; transform: translateX(5px); }}
    }}

    .fv-anim-spin {{
        animation: fvSpin 26s linear infinite;
    }}
    .fv-anim-pulse {{
        animation: fvPulse 4.2s ease-in-out infinite;
    }}
    .fv-anim-heat-1 {{
        animation: fvHeatRise 2.8s ease-in-out infinite;
    }}
    .fv-anim-heat-2 {{
        animation: fvHeatRise 3.2s ease-in-out 0.6s infinite;
    }}
    .fv-anim-heat-3 {{
        animation: fvHeatRise 2.6s ease-in-out 1.2s infinite;
    }}
    .fv-anim-cloud-1 {{
        animation: fvCloudDrift 6.5s ease-in-out infinite;
    }}
    .fv-anim-cloud-2 {{
        animation: fvCloudDriftSlow 8.5s ease-in-out infinite;
    }}
    .fv-anim-float {{
        animation: fvFloatSoft 5.8s ease-in-out infinite;
    }}
    .fv-anim-water {{
        animation: fvWaterShimmer 5.2s ease-in-out infinite;
    }}

    /* Respeita preferência do sistema por redução de movimento */
    @media (prefers-reduced-motion: reduce) {{
        .fv-anim-spin,
        .fv-anim-pulse,
        .fv-anim-heat-1,
        .fv-anim-heat-2,
        .fv-anim-heat-3,
        .fv-anim-cloud-1,
        .fv-anim-cloud-2,
        .fv-anim-float,
        .fv-anim-water {{
            animation: none !important;
        }}
    }}

    /* Responsividade */
    @media (max-width: 980px) {{
        .thermal-station-card {{
            grid-template-columns: 1fr;
        }}
        .thermal-info-grid {{
            grid-template-columns: 1fr;
        }}
        .fv-hero-scene {{
            width: 240px;
            opacity: 0.42;
        }}
    }}
    @media (max-width: 760px) {{
        .block-container {{
            padding-left: 1rem;
            padding-right: 1rem;
        }}
        .fv-hero {{
            padding: 21px 19px;
        }}
        .fv-hero-scene {{
            right: -32px;
            opacity: 0.25;
        }}
    }}
    </style>
    """, unsafe_allow_html=True)


def badge_analise_html(tipo: str) -> str:
    """Retorna o selo visual discreto indicando a natureza da análise do gráfico."""
    if tipo == "geracao":
        return '<span class="fv-badge fv-badge-geracao">⚡ Análise exclusiva de geração</span>'
    return '<span class="fv-badge fv-badge-variavel">📊 Variável selecionada</span>'


def renderizar_cabecalho_secao(
    titulo: str,
    tipo_badge: str = None,
    descricao: str = None,
    nivel: str = "h2",
    numero: str = None,
):
    """Renderiza título de seção padronizado com hierarquia clara e etiqueta opcional."""
    classe_titulo = {
        "h2": "fv-section-title-h2",
        "h3": "fv-section-title-h3",
        "h4": "fv-section-title-h4",
    }.get(nivel, "fv-section-title-h2")

    num_html = f'<span class="fv-section-num">{html.escape(numero)}</span>' if numero else ""
    badge_html = badge_analise_html(tipo_badge) if tipo_badge else ""
    titulo_esc = html.escape(titulo)
    desc_html = f'<p class="fv-section-desc">{html.escape(descricao)}</p>' if descricao else ""

    st.markdown(
        f"""
        <div class="fv-section-header">
            <div class="fv-section-title-group">
                {num_html}
                <div class="{classe_titulo}">{titulo_esc}</div>
            </div>
            {badge_html}
        </div>
        {desc_html}
        """,
        unsafe_allow_html=True,
    )


def renderizar_cabecalho_card(titulo: str, tipo_badge: str = "variavel"):
    """Renderiza cabeçalho compacto dentro de cartões de gráficos (Modo Grid/Foco)."""
    st.markdown(
        f"""
        <div class="fv-card-header">
            <div class="fv-section-title-h4">{html.escape(titulo)}</div>
            {badge_analise_html(tipo_badge)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def exibir_grafico(fig, margem_topo: int = 104, aplicar_eixos: bool = True):
    """Padroniza a aparência dos gráficos Plotly conforme o tema ativo sem alterar os dados."""
    tema_visual = st.session_state.get("tema_dashboard", "Escuro suave")
    paleta = obter_paleta_tema(tema_visual)

    papel = paleta["chart_paper"]
    area = paleta["chart_plot"]
    texto = paleta["chart_text"]
    grade = paleta["grid"]
    hover = paleta["chart_hover"]
    template = paleta["chart_template"]

    fig.update_layout(
        template=template,
        paper_bgcolor=papel,
        plot_bgcolor=area,
        font=dict(family="Inter, Arial, sans-serif", color=texto, size=12),
        title_font=dict(color=texto, size=15),
        legend=dict(font=dict(color=texto), title=dict(font=dict(color=texto)), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(
            bgcolor=hover,
            bordercolor=paleta["border"],
            font=dict(color=texto, size=12),
        ),
        margin=dict(l=18, r=18, t=margem_topo, b=24),
        title=dict(x=0.02, y=0.985, xanchor="left", yanchor="top"),
    )

    if aplicar_eixos:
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


def escurecer_cor_hex(hex_cor: str, fator: float = 0.65) -> str:
    """Escurece uma cor hexadecimal para criar o efeito de espessura 2.5D nas fatias."""
    cor = hex_cor.lstrip("#")
    if len(cor) != 6:
        return hex_cor
    r = max(0, min(255, int(int(cor[0:2], 16) * fator)))
    g = max(0, min(255, int(int(cor[2:4], 16) * fator)))
    b = max(0, min(255, int(int(cor[4:6], 16) * fator)))
    return f"#{r:02X}{g:02X}{b:02X}"


def criar_grafico_rosca_25d(df_pie_grp: pd.DataFrame, variavel_y: str, tema_visual: str):
    """Cria um gráfico de rosca com profundidade visual 2.5D preservando exatamente os dados originais."""
    paleta = obter_paleta_tema(tema_visual)

    if tema_visual == "Claro suave":
        cores_base = [
            "#1E8E63", "#2F9E8F", "#3895B8", "#5A8F56",
            "#8AA82E", "#C89B2B", "#D97F3A", "#56A788",
            "#4A7F9D", "#72A85A", "#B58D3D", "#3B9C74",
        ]
        cor_sombra = "rgba(31, 54, 43, 0.14)"
        cor_borda_fatia = "#F6FAF5"
        cor_texto_fatia = "#FFFFFF"
    else:
        cores_base = [
            "#39C58A", "#2EA89E", "#52B5D9", "#72C46E",
            "#C5DC4E", "#E6B645", "#E88B4D", "#4CD4A0",
            "#68A8CC", "#94CF64", "#D8A54B", "#32B67A",
        ]
        cor_sombra = "rgba(0, 0, 0, 0.34)"
        cor_borda_fatia = "#1D3027"
        cor_texto_fatia = "#102119"

    labels = df_pie_grp["Nome_Mes_Formatado"].tolist()
    values = df_pie_grp[variavel_y].tolist()
    n = len(labels)
    cores_topo = [cores_base[i % len(cores_base)] for i in range(n)]
    cores_parede_alta = [escurecer_cor_hex(c, 0.74) for c in cores_topo]
    cores_parede_baixa = [escurecer_cor_hex(c, 0.52) for c in cores_topo]

    # Destaca discretamente a fatia com maior média mensal em todas as camadas.
    pull = [0.0] * n
    if values:
        idx_max = int(pd.Series(values).idxmax())
        pull[idx_max] = 0.045

    dominio_x = [0.02, 0.76]
    buraco = 0.46
    fig = go.Figure()

    # Camada 1: Sombra suave projetada abaixo da rosca.
    fig.add_trace(
        go.Pie(
            labels=labels,
            values=values,
            hole=buraco,
            sort=False,
            direction="clockwise",
            rotation=0,
            pull=pull,
            domain=dict(x=dominio_x, y=[0.015, 0.855]),
            marker=dict(colors=[cor_sombra] * n, line=dict(color="rgba(0,0,0,0)", width=0)),
            textinfo="none",
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # Camada 2: Base inferior da extrusão 2.5D (espessura mais escura).
    fig.add_trace(
        go.Pie(
            labels=labels,
            values=values,
            hole=buraco,
            sort=False,
            direction="clockwise",
            rotation=0,
            pull=pull,
            domain=dict(x=dominio_x, y=[0.04, 0.88]),
            marker=dict(colors=cores_parede_baixa, line=dict(color=cor_borda_fatia, width=0.8)),
            textinfo="none",
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # Camada 3: Camada intermediária da extrusão 2.5D (transição de luz).
    fig.add_trace(
        go.Pie(
            labels=labels,
            values=values,
            hole=buraco,
            sort=False,
            direction="clockwise",
            rotation=0,
            pull=pull,
            domain=dict(x=dominio_x, y=[0.062, 0.902]),
            marker=dict(colors=cores_parede_alta, line=dict(color=cor_borda_fatia, width=1.0)),
            textinfo="none",
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # Camada 4: Face superior interativa com percentuais e tooltips exatos.
    fig.add_trace(
        go.Pie(
            labels=labels,
            values=values,
            hole=buraco,
            sort=False,
            direction="clockwise",
            rotation=0,
            pull=pull,
            domain=dict(x=dominio_x, y=[0.088, 0.928]),
            marker=dict(
                colors=cores_topo,
                line=dict(color=cor_borda_fatia, width=2.2),
            ),
            textinfo="label+percent",
            textposition="inside",
            insidetextorientation="auto",
            textfont=dict(size=11, color=cor_texto_fatia),
            hovertemplate=(
                "<b>%{label}</b><br>"
                f"Média mensal ({variavel_y}): %{{value:.2f}}<br>"
                "Participação percentual: %{percent}<extra></extra>"
            ),
            showlegend=True,
        )
    )

    media_das_medias = pd.Series(values).mean() if values else 0.0
    fig.update_layout(
        title=f"Participação Percentual por Mês ({variavel_y})",
        height=465,
        legend=dict(
            orientation="v",
            x=0.80,
            y=0.50,
            xanchor="left",
            yanchor="middle",
            title=dict(text="Meses"),
            itemclick=False,
            itemdoubleclick=False,
        ),
        annotations=[
            dict(
                text=(
                    f"<span style='font-size:11px; color:{paleta['muted']};'>Média mensal</span><br>"
                    f"<b style='font-size:17px; color:{paleta['accent_2']};'>{media_das_medias:.2f}</b><br>"
                    f"<span style='font-size:10px; color:{paleta['muted']};'>{n} meses ativos</span>"
                ),
                x=0.39,
                y=0.508,
                xref="paper",
                yref="paper",
                showarrow=False,
                align="center",
            )
        ],
    )
    return fig


def normalizar_identificador(valor: str):
    """Retorna tokens sem acentos e uma versão compacta do nome de uma coluna."""
    texto = unicodedata.normalize("NFKD", str(valor)).encode("ascii", "ignore").decode("ascii")
    tokens = re.findall(r"[a-z0-9]+", texto.lower())
    return tokens, "".join(tokens)


def detectar_perfil_termico(variavel_y: str):
    """Identifica o perfil do sensor por palavras completas, evitando correspondências acidentais."""
    tokens, _ = normalizar_identificador(variavel_y)
    conjunto_tokens = set(tokens)
    for perfil in FAIXAS_TERMICAS_CONFIG.values():
        for chave in perfil["palavras_chave"]:
            chave_tokens, chave_compacta = normalizar_identificador(chave)
            if not chave_compacta:
                continue
            if chave_compacta in conjunto_tokens:
                return perfil
            # Aceita abreviações no início de tokens compostos, sem usar prefixos muito curtos.
            if len(chave_compacta) >= 4 and any(t.startswith(chave_compacta) for t in tokens):
                return perfil
    return None


def eh_variavel_temperatura(nome_variavel: str) -> bool:
    """Reconhece nomes usuais de temperatura, inclusive abreviações como T_modulo ou T_amb."""
    tokens, compacto = normalizar_identificador(nome_variavel)
    termos_temperatura = {
        "temp", "temperatura", "temperature", "termica", "termico",
        "thermal", "celsius", "degc",
    }
    if termos_temperatura.intersection(tokens):
        return True
    if any(t in compacto for t in ("temperatura", "temperature", "celsius", "degc")):
        return True
    if "°c" in str(nome_variavel).lower():
        return True
    if "t" in tokens and detectar_perfil_termico(nome_variavel) is not None:
        return True
    return compacto.startswith(("tmod", "tamb", "tagua", "tinv"))


def classificar_condicao_termica(
    df: pd.DataFrame,
    variavel_y: str,
    media_temp,
    maxima_temp,
    irrad_media,
) -> dict:
    """
    Classifica a condição térmica com faixas configuráveis por perfil de sensor.
    Quando não há perfil reconhecido, utiliza os percentis do histórico da própria
    variável, inclusive em séries curtas, e informa esse critério na interface.
    """
    if media_temp is None or pd.isna(media_temp):
        return {
            "nivel": "indisponivel",
            "titulo": "Dados térmicos indisponíveis",
            "badge": "Sem leitura",
            "descricao": "Não há registros numéricos válidos de temperatura no período selecionado.",
            "criterio": "Sem observações suficientes para classificação térmica.",
            "cor_badge": "#6E8579",
        }

    perfil_encontrado = detectar_perfil_termico(variavel_y)
    if perfil_encontrado:
        lim_baixa, lim_inter, lim_elev = perfil_encontrado["limites"]
        tipo_sensor = perfil_encontrado["rotulo"]
        origem_criterio = (
            perfil_encontrado["referencia_texto"]
            + "; parâmetros iniciais configuráveis, não são limites normativos universais"
        )
    else:
        serie_hist = pd.to_numeric(df[variavel_y], errors="coerce").dropna()
        if serie_hist.empty:
            return {
                "nivel": "indisponivel",
                "titulo": "Histórico térmico insuficiente",
                "badge": "Sem histórico",
                "descricao": "Não há observações históricas suficientes para classificar esta variável.",
                "criterio": "Classificação indisponível: histórico sem valores numéricos.",
                "cor_badge": "#6E8579",
            }

        tipo_sensor = f"Sensor térmico ({variavel_y})"
        quantidade_historico = int(serie_hist.size)
        if serie_hist.nunique() == 1:
            valor_estavel = float(serie_hist.iloc[0])
            passo = max(abs(valor_estavel) * 0.01, 0.1)
            lim_baixa = valor_estavel - passo
            lim_inter = valor_estavel + passo
            lim_elev = valor_estavel + (2 * passo)
            origem_criterio = (
                f"Histórico próprio com {quantidade_historico} observações e sem variação; "
                f"valor estável próximo de {valor_estavel:.1f} °C (classificação relativa ao histórico)"
            )
        else:
            lim_baixa = float(serie_hist.quantile(0.25))
            lim_inter = float(serie_hist.quantile(0.60))
            lim_elev = float(serie_hist.quantile(0.85))
            # Evita limites coincidentes em históricos curtos ou com muitos valores repetidos.
            passo = max(float(serie_hist.max() - serie_hist.min()) * 0.02, 0.05)
            lim_inter = max(lim_inter, lim_baixa + passo)
            lim_elev = max(lim_elev, lim_inter + passo)
            origem_criterio = (
                f"Classificação relativa ao histórico de {variavel_y} ({quantidade_historico} observações): "
                f"P25={serie_hist.quantile(0.25):.1f} °C | "
                f"P60={serie_hist.quantile(0.60):.1f} °C | "
                f"P85={serie_hist.quantile(0.85):.1f} °C"
            )

    valor_ref = float(media_temp)
    maxima_txt = f"{float(maxima_temp):.1f}" if maxima_temp is not None and pd.notna(maxima_temp) else "N/D"
    if valor_ref >= lim_elev:
        nivel = "muito_alta"
        badge = "Calor Intenso"
        titulo = f"Condição térmica muito elevada — {tipo_sensor}"
        descricao = (
            f"A média de {valor_ref:.1f} °C (pico de {maxima_txt} °C) indica aquecimento acentuado "
            "neste período. A leitura merece atenção ao avaliar o comportamento térmico dos componentes."
        )
        cor_badge = "#E06B3C"
    elif valor_ref >= lim_inter:
        nivel = "alta"
        badge = "Temperatura Elevada"
        titulo = f"Condição térmica elevada — {tipo_sensor}"
        descricao = (
            f"A média de {valor_ref:.1f} °C (pico de {maxima_txt} °C) aponta aquecimento elevado "
            "no período analisado."
        )
        cor_badge = "#D99B26"
    elif valor_ref >= lim_baixa:
        nivel = "intermediaria"
        badge = "Temperatura Intermediária"
        titulo = f"Condição térmica moderada — {tipo_sensor}"
        descricao = (
            f"A média de {valor_ref:.1f} °C (máxima de {maxima_txt} °C) caracteriza uma faixa "
            "térmica intermediária em relação ao critério aplicado."
        )
        cor_badge = "#2EA887"
    else:
        nivel = "baixa"
        badge = "Temperatura Amena"
        titulo = f"Condição térmica amena — {tipo_sensor}"
        descricao = (
            f"A média de {valor_ref:.1f} °C (máxima de {maxima_txt} °C) está na faixa mais baixa "
            "do critério de classificação utilizado."
        )
        cor_badge = "#4B9FC0"

    if irrad_media is not None and pd.notna(irrad_media):
        if irrad_media >= 600:
            descricao += " A irradiância média elevada reforça a presença de maior incidência solar no período."
        elif irrad_media >= 250:
            descricao += " A irradiância média intermediária indica variação nas condições de incidência solar."
        else:
            descricao += " A irradiância média reduzida indica menor incidência solar nas leituras consideradas."

    return {
        "nivel": nivel,
        "titulo": titulo,
        "badge": badge,
        "descricao": descricao,
        "criterio": origem_criterio,
        "cor_badge": cor_badge,
    }


def gerar_svg_animacao_termica(nivel: str, irrad_media, tema_visual: str) -> str:
    """Gera ilustração SVG + CSS animada adaptada à condição térmica e à irradiância medidas."""
    claro = tema_visual == "Claro suave"
    nuvem_clara = "#E4EEF0" if claro else "#C8DEDB"
    nuvem_media = "#BFD3D8" if claro else "#7EA5A2"
    nuvem_escura = "#97B5BF" if claro else "#537A7B"
    agua_linha = "#4B9FC0" if claro else "#67C8DF"
    sol_quente = "#F2A629" if claro else "#FFD659"
    sol_intenso = "#E86A2C" if claro else "#FF8A47"
    onda_calor = "#E06B3C" if claro else "#FFB25B"
    brisa_cor = "#4B9FC0" if claro else "#85D7EE"

    alta_irrad = irrad_media is not None and pd.notna(irrad_media) and irrad_media >= 600
    baixa_irrad = irrad_media is not None and pd.notna(irrad_media) and irrad_media < 250

    if nivel == "muito_alta":
        return f"""
        <svg viewBox="0 0 180 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Ilustração de temperatura muito elevada">
            <defs>
                <radialGradient id="thGlowHot" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stop-color="{sol_intenso}" stop-opacity="0.72"/>
                    <stop offset="55%" stop-color="{sol_quente}" stop-opacity="0.25"/>
                    <stop offset="100%" stop-color="{sol_quente}" stop-opacity="0"/>
                </radialGradient>
            </defs>
            <circle cx="90" cy="46" r="44" fill="url(#thGlowHot)" class="fv-anim-pulse"/>
            <g class="fv-anim-spin" style="transform-origin: 90px 46px;" stroke="{sol_quente}" stroke-width="2.5" stroke-linecap="round">
                <line x1="90" y1="7" x2="90" y2="18"/>
                <line x1="90" y1="74" x2="90" y2="85"/>
                <line x1="51" y1="46" x2="62" y2="46"/>
                <line x1="118" y1="46" x2="129" y2="46"/>
                <line x1="63" y1="19" x2="71" y2="27"/>
                <line x1="109" y1="65" x2="117" y2="73"/>
                <line x1="117" y1="19" x2="109" y2="27"/>
                <line x1="71" y1="65" x2="63" y2="73"/>
            </g>
            <circle cx="90" cy="46" r="21" fill="{sol_intenso}"/>
            <circle cx="90" cy="46" r="15" fill="{sol_quente}"/>
            <!-- Ondas de calor ascendentes -->
            <g fill="none" stroke="{onda_calor}" stroke-width="2.2" stroke-linecap="round">
                <path d="M52 104 Q46 95 52 86 T52 70" class="fv-anim-heat-1"/>
                <path d="M90 108 Q84 99 90 90 T90 74" class="fv-anim-heat-2"/>
                <path d="M128 104 Q122 95 128 86 T128 70" class="fv-anim-heat-3"/>
            </g>
            <path d="M22 112 Q90 107 158 112" fill="none" stroke="{agua_linha}" stroke-width="1.5" opacity="0.55" class="fv-anim-water"/>
        </svg>
        """

    if nivel == "alta":
        nuvem_extra = ""
        if baixa_irrad:
            nuvem_extra = f"""
            <g class="fv-anim-cloud-2" opacity="0.72">
                <path d="M108 72 H152 A10 10 0 0 0 150 53 A14 14 0 0 0 124 50 A11 11 0 0 0 108 72 Z" fill="{nuvem_media}"/>
            </g>
            """
        return f"""
        <svg viewBox="0 0 180 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Ilustração de temperatura elevada">
            <defs>
                <radialGradient id="thGlowWarm" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stop-color="{sol_quente}" stop-opacity="0.65"/>
                    <stop offset="60%" stop-color="{sol_quente}" stop-opacity="0.16"/>
                    <stop offset="100%" stop-color="{sol_quente}" stop-opacity="0"/>
                </radialGradient>
            </defs>
            <circle cx="88" cy="48" r="40" fill="url(#thGlowWarm)" class="fv-anim-pulse"/>
            <g class="fv-anim-spin" style="transform-origin: 88px 48px;" stroke="{sol_quente}" stroke-width="2.2" stroke-linecap="round">
                <line x1="88" y1="12" x2="88" y2="22"/>
                <line x1="88" y1="74" x2="88" y2="84"/>
                <line x1="52" y1="48" x2="62" y2="48"/>
                <line x1="114" y1="48" x2="124" y2="48"/>
                <line x1="63" y1="23" x2="70" y2="30"/>
                <line x1="106" y1="66" x2="113" y2="73"/>
                <line x1="113" y1="23" x2="106" y2="30"/>
                <line x1="70" y1="66" x2="63" y2="73"/>
            </g>
            <circle cx="88" cy="48" r="19" fill="{sol_quente}"/>
            <g fill="none" stroke="{onda_calor}" stroke-width="2" stroke-linecap="round" opacity="0.82">
                <path d="M64 106 Q59 98 64 90 T64 78" class="fv-anim-heat-1"/>
                <path d="M112 106 Q107 98 112 90 T112 78" class="fv-anim-heat-3"/>
            </g>
            {nuvem_extra}
            <path d="M26 112 Q90 108 154 112" fill="none" stroke="{agua_linha}" stroke-width="1.5" opacity="0.5" class="fv-anim-water"/>
        </svg>
        """

    if nivel == "intermediaria":
        opacidade_nuvem = "0.78" if alta_irrad else "0.95"
        return f"""
        <svg viewBox="0 0 180 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Ilustração de temperatura intermediária">
            <defs>
                <radialGradient id="thGlowMid" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stop-color="{sol_quente}" stop-opacity="0.58"/>
                    <stop offset="100%" stop-color="{sol_quente}" stop-opacity="0"/>
                </radialGradient>
            </defs>
            <circle cx="68" cy="46" r="34" fill="url(#thGlowMid)" class="fv-anim-pulse"/>
            <g class="fv-anim-spin" style="transform-origin: 68px 46px;" stroke="{sol_quente}" stroke-width="2" stroke-linecap="round" opacity="0.85">
                <line x1="68" y1="16" x2="68" y2="24"/>
                <line x1="68" y1="68" x2="68" y2="76"/>
                <line x1="38" y1="46" x2="46" y2="46"/>
                <line x1="90" y1="46" x2="98" y2="46"/>
                <line x1="47" y1="25" x2="53" y2="31"/>
                <line x1="83" y1="61" x2="89" y2="67"/>
                <line x1="89" y1="25" x2="83" y2="31"/>
                <line x1="53" y1="61" x2="47" y2="67"/>
            </g>
            <circle cx="68" cy="46" r="16" fill="{sol_quente}"/>
            <!-- Nuvem secundária -->
            <g class="fv-anim-cloud-2" opacity="0.72">
                <path d="M98 62 H148 A11 11 0 0 0 146 41 A16 16 0 0 0 116 39 A12 12 0 0 0 98 62 Z" fill="{nuvem_media}"/>
            </g>
            <!-- Nuvem principal em movimento suave -->
            <g class="fv-anim-cloud-1" opacity="{opacidade_nuvem}">
                <path d="M52 88 H134 A15 15 0 0 0 131 59 A22 22 0 0 0 90 54 A17 17 0 0 0 52 88 Z" fill="{nuvem_clara}" stroke="{nuvem_media}" stroke-width="1.2"/>
            </g>
            <path d="M28 108 Q90 103 152 108" fill="none" stroke="{agua_linha}" stroke-width="1.5" opacity="0.52" class="fv-anim-water"/>
        </svg>
        """

    if nivel == "baixa":
        sol_suave = ""
        if not baixa_irrad:
            sol_suave = f'<circle cx="52" cy="42" r="13" fill="{sol_quente}" opacity="0.65" class="fv-anim-pulse"/>'
        return f"""
        <svg viewBox="0 0 180 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Ilustração de temperatura amena">
            {sol_suave}
            <g class="fv-anim-cloud-2" opacity="0.82">
                <path d="M36 70 H112 A13 13 0 0 0 109 45 A19 19 0 0 0 74 42 A14 14 0 0 0 36 70 Z" fill="{nuvem_escura}"/>
            </g>
            <g class="fv-anim-cloud-1">
                <path d="M62 84 H148 A15 15 0 0 0 145 55 A22 22 0 0 0 104 51 A16 16 0 0 0 62 84 Z" fill="{nuvem_clara}" stroke="{nuvem_media}" stroke-width="1.2"/>
            </g>
            <!-- Brisa amena -->
            <g fill="none" stroke="{brisa_cor}" stroke-width="1.8" stroke-linecap="round" opacity="0.72" class="fv-anim-water">
                <path d="M40 97 Q64 92 88 97"/>
                <path d="M84 105 Q112 100 140 105"/>
            </g>
        </svg>
        """

    return f"""
    <svg viewBox="0 0 180 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Sem dados térmicos">
        <circle cx="90" cy="54" r="24" fill="none" stroke="{nuvem_media}" stroke-width="2" stroke-dasharray="5 5" class="fv-anim-spin" style="transform-origin: 90px 54px;"/>
        <path d="M84 42 V58 A9 9 0 1 0 96 58 V42 A6 6 0 0 0 84 42 Z" fill="none" stroke="{agua_linha}" stroke-width="2.2"/>
        <circle cx="90" cy="64" r="4.5" fill="{agua_linha}"/>
        <path d="M32 104 Q90 99 148 104" fill="none" stroke="{agua_linha}" stroke-width="1.5" opacity="0.45"/>
    </svg>
    """


@st.cache_data(show_spinner=False)
def load_and_clean_data(file_bytes: bytes, file_name: str):
    """Lê, normaliza e prepara os dados da planilha enviada."""
    try:
        buffer = io.BytesIO(file_bytes)
        nome = file_name.lower()

        if nome.endswith(".csv"):
            # Primeiro tenta o padrão mais comum em planilhas brasileiras.
            df = pd.read_csv(
                buffer,
                sep=";",
                decimal=",",
                encoding="utf-8-sig",
            )

            # Se tudo veio em uma coluna, tenta CSV separado por vírgula.
            if len(df.columns) == 1:
                buffer.seek(0)
                df = pd.read_csv(
                    buffer,
                    sep=",",
                    decimal=".",
                    encoding="utf-8-sig",
                )
        else:
            df = pd.read_excel(buffer)

        if df.empty:
            st.error("A planilha foi lida, mas não contém linhas de dados.")
            return None, None

        # Localiza a primeira coluna que aparenta conter data/hora.
        col_data = [
            col for col in df.columns
            if any(termo in str(col).lower() for termo in ("data", "hora", "date", "time"))
        ]
        if not col_data:
            st.error("Não foi possível identificar a coluna de Data e Hora.")
            return None, None

        data_col = col_data[0]
        valores_data_originais = df[data_col].copy()
        try:
            df[data_col] = pd.to_datetime(
                valores_data_originais, dayfirst=True, format="mixed", errors="coerce"
            )
        except (TypeError, ValueError):
            df[data_col] = pd.to_datetime(
                valores_data_originais, dayfirst=True, errors="coerce"
            )
        # Em versões antigas do pandas, format="mixed" pode não gerar exceção,
        # mas retornar NaT para todos os registros. Nesse caso, tenta o parser usual.
        if df[data_col].isna().all():
            df[data_col] = pd.to_datetime(
                valores_data_originais, dayfirst=True, errors="coerce"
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
        df["Ano_Num"] = df[data_col].dt.year
        df["Mes_Num"] = df[data_col].dt.month
        df["Dia_Data"] = df[data_col].dt.date
        df["Hora_Tempo"] = df[data_col].dt.time
        df["Dia_Do_Mes"] = df[data_col].dt.day
        df["Ano_Mes_Sort"] = df[data_col].dt.to_period("M").dt.to_timestamp()

        df["Semestre_Num"] = df["Mes_Num"].apply(lambda mes: 1 if mes <= 6 else 2)
        df["Semestre_Nome"] = df["Semestre_Num"].astype(str) + "º Semestre"

        meses_pt = {
            1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
            7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
        }
        df["Nome_Mes_Formatado"] = df["Mes_Num"].map(meses_pt).fillna("Indefinido")
        df["Ano_Mes_Texto"] = df["Nome_Mes_Formatado"] + "/" + df["Ano_Num"].astype(str)

        cols_reservadas = {
            data_col, "Ano_Num", "Mes_Num", "Dia_Data", "Hora_Tempo",
            "Dia_Do_Mes", "Nome_Mes_Formatado", "Semestre_Num",
            "Semestre_Nome", "Ano_Mes_Sort", "Ano_Mes_Texto",
        }

        # Converte as grandezas para números sem trocar espaços por pontos.
        for col in df.columns:
            if col in cols_reservadas or pd.api.types.is_numeric_dtype(df[col]):
                continue

            valores = df[col].astype("string").str.strip()
            valores = valores.str.replace("\u00a0", "", regex=False)
            valores = valores.str.replace(" ", "", regex=False)

            # Trata números no padrão brasileiro, por exemplo: 1.234,56.
            tem_virgula = valores.str.contains(",", na=False)
            valores.loc[tem_virgula] = (
                valores.loc[tem_virgula]
                .str.replace(".", "", regex=False)
                .str.replace(",", ".", regex=False)
            )
            df[col] = pd.to_numeric(valores, errors="coerce")

        var_cols = [col for col in df.columns if col not in cols_reservadas]
        if not var_cols:
            st.error("Não encontrei colunas numéricas para gerar os indicadores e gráficos.")
            return None, None

        return df, data_col

    except Exception as e:
        st.error(f"Erro ao processar o arquivo: {e}")
        return None, None


def criar_grafico_base(df, x_col, y_col, titulo, tipo_grafico, cor="#2980B9"):
    """Cria a estrutura base dos gráficos temporais conforme o estilo selecionado."""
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


def exibir_condicoes_termicas(df: pd.DataFrame, variavel_y: str, irrad_col, tema_visual: str):
    """Exibe o painel térmico animado em visão diária ou mensal com base nos dados reais."""
    renderizar_cabecalho_secao(
        titulo=f"🌡️ Condições Térmicas — {variavel_y}",
        tipo_badge="variavel",
        descricao=(
            "Painel ilustrativo das condições térmicas e de irradiância medidas pela própria planta no período selecionado "
            "(não representa previsão meteorológica)."
        ),
        nivel="h2",
        numero="03",
    )

    col_ctrl_1, col_ctrl_2 = st.columns([1, 2])
    with col_ctrl_1:
        periodo_termico = st.radio(
            "Visualização das métricas térmicas:",
            options=["Diária", "Mensal"],
            horizontal=True,
            key="periodo_condicoes_termicas_topo",
        )

    with col_ctrl_2:
        if periodo_termico == "Diária":
            dias_temperatura = sorted(df["Dia_Data"].dropna().unique())
            if not dias_temperatura:
                st.info("Não há datas disponíveis para contextualizar a temperatura.")
                return

            dia_temperatura = st.selectbox(
                "Dia para contextualizar a temperatura:",
                options=dias_temperatura,
                index=len(dias_temperatura) - 1,
                format_func=lambda d: d.strftime("%d/%m/%Y"),
                key="dia_contexto_temperatura_topo",
            )
            df_temp_contexto = df[df["Dia_Data"] == dia_temperatura]
            periodo_label = dia_temperatura.strftime("%d/%m/%Y")
            periodo_irrad_label = "Irradiância média com luz no dia"
        else:
            meses_temperatura = (
                df[["Ano_Mes_Sort", "Ano_Mes_Texto"]]
                .dropna()
                .drop_duplicates()
                .sort_values("Ano_Mes_Sort")
            )
            if meses_temperatura.empty:
                st.info("Não há meses disponíveis para contextualizar a temperatura.")
                return

            mapa_meses = dict(zip(meses_temperatura["Ano_Mes_Sort"], meses_temperatura["Ano_Mes_Texto"]))
            meses_opcoes = meses_temperatura["Ano_Mes_Sort"].tolist()
            mes_temperatura = st.selectbox(
                "Mês para contextualizar a temperatura:",
                options=meses_opcoes,
                index=len(meses_opcoes) - 1,
                format_func=lambda mes: mapa_meses[mes],
                key="mes_contexto_temperatura_topo",
            )
            df_temp_contexto = df[df["Ano_Mes_Sort"] == mes_temperatura]
            periodo_label = mapa_meses[mes_temperatura]
            periodo_irrad_label = "Irradiância média com luz no mês"

    serie_temp = pd.to_numeric(df_temp_contexto[variavel_y], errors="coerce").dropna()
    media_temp = float(serie_temp.mean()) if not serie_temp.empty else None
    maxima_temp = float(serie_temp.max()) if not serie_temp.empty else None

    irradiancia_media_periodo = None
    if irrad_col:
        serie_irrad = pd.to_numeric(df_temp_contexto[irrad_col], errors="coerce")
        # A média considera apenas leituras de irradiância >= 100 W/m²,
        # evitando que os períodos noturnos reduzam artificialmente o valor.
        serie_irrad_luz = serie_irrad[serie_irrad >= 100].dropna()
        if not serie_irrad_luz.empty:
            irradiancia_media_periodo = float(serie_irrad_luz.mean())

    if irradiancia_media_periodo is not None:
        if irradiancia_media_periodo >= 600:
            texto_ceu = "Irradiância elevada (céu claro predominante)"
        elif irradiancia_media_periodo >= 250:
            texto_ceu = "Irradiância intermediária (nebulosidade variável)"
        else:
            texto_ceu = "Irradiância reduzida (cobertura de nuvens)"
        valor_irrad = f"{irradiancia_media_periodo:.1f} W/m²"
    else:
        texto_ceu = "Irradiância não disponível neste período"
        valor_irrad = "N/D"

    condicao = classificar_condicao_termica(
        df=df,
        variavel_y=variavel_y,
        media_temp=media_temp,
        maxima_temp=maxima_temp,
        irrad_media=irradiancia_media_periodo,
    )
    svg_animado = gerar_svg_animacao_termica(condicao["nivel"], irradiancia_media_periodo, tema_visual)

    valor_media_txt = f"{media_temp:.1f} °C" if media_temp is not None else "N/D"
    valor_max_txt = f"{maxima_temp:.1f} °C" if maxima_temp is not None else "N/D"
    cor_badge = condicao["cor_badge"]

    st.markdown(
        f"""
        <div class="thermal-station-card">
            <div class="thermal-scene-box">
                {svg_animado}
                <div class="thermal-status-pill" style="background: {cor_badge}22; color: {cor_badge}; border-color: {cor_badge}66;">
                    {html.escape(condicao['badge'])}
                </div>
            </div>
            <div>
                <div class="thermal-headline">{html.escape(condicao['titulo'])}</div>
                <p class="thermal-desc">{html.escape(condicao['descricao'])}</p>
                <div class="thermal-info-grid">
                    <div class="thermal-kpi">
                        <div class="thermal-kpi-label">Temperatura média</div>
                        <div class="thermal-kpi-value">{html.escape(valor_media_txt)}</div>
                        <div class="thermal-kpi-sub">{html.escape(variavel_y)}</div>
                    </div>
                    <div class="thermal-kpi">
                        <div class="thermal-kpi-label">Temperatura máxima</div>
                        <div class="thermal-kpi-value">{html.escape(valor_max_txt)}</div>
                        <div class="thermal-kpi-sub">Período: {html.escape(periodo_label)}</div>
                    </div>
                    <div class="thermal-kpi">
                        <div class="thermal-kpi-label">{html.escape(periodo_irrad_label)}</div>
                        <div class="thermal-kpi-value">{html.escape(valor_irrad)}</div>
                        <div class="thermal-kpi-sub">{html.escape(texto_ceu)}</div>
                    </div>
                </div>
                <div class="thermal-meta">
                    <b>Critério aplicado:</b> {html.escape(condicao['criterio'])}.
                    As faixas por tipo de sensor são configuráveis e devem ser validadas para o equipamento instalado.
                    A ilustração representa as medições da planta; não é previsão meteorológica.
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main():
    # --- BARRA LATERAL ---
    st.sidebar.header("☀️ Central Solar")
    st.sidebar.caption(f"Aplicação: Streamlit {st.__version__}")
    tema_visual = st.sidebar.selectbox(
        "Aparência da interface",
        ["Escuro suave", "Claro suave"],
        index=0,
        key="tema_dashboard",
        help="Escolha uma paleta equilibrada. O tema atualiza toda a interface, tabelas e gráficos.",
    )
    aplicar_estilo_interface(tema_visual)

    # --- 1. CABEÇALHO PRINCIPAL E IDENTIFICAÇÃO DO SISTEMA ---
    st.markdown(gerar_hero_html(tema_visual), unsafe_allow_html=True)

    st.sidebar.divider()
    st.sidebar.header("📁 Importação de Dados")
    uploaded_file = st.sidebar.file_uploader(
        "Carregue sua planilha (.csv, .xls, .xlsx)",
        type=["csv", "xlsx", "xls"],
    )

    if uploaded_file is not None:
        with st.spinner("Carregando dados..."):
            df, col_data = load_and_clean_data(uploaded_file.getvalue(), uploaded_file.name)

        if df is not None:
            cols_reservadas = [
                col_data, "Ano_Num", "Mes_Num", "Dia_Data", "Hora_Tempo", "Dia_Do_Mes",
                "Nome_Mes_Formatado", "Semestre_Num", "Semestre_Nome", "Ano_Mes_Sort", "Ano_Mes_Texto",
            ]
            var_cols = [c for c in df.columns if c not in cols_reservadas]

            st.sidebar.divider()
            st.sidebar.header("⚙️ Configurações Visuais")
            variavel_y = st.sidebar.selectbox("Variável Principal (Eixo Y):", var_cols, key="variavel_principal_y")
            modo_exibicao = st.sidebar.radio(
                "Layout dos Gráficos:",
                ["📊 Modo Grid (3 Simultâneos)", "🔍 Modo Foco (Ampliado)"],
                key="modo_exibicao_graficos",
            )
            tipo_grafico = st.sidebar.selectbox(
                "Estilo do Gráfico:",
                ["Pontos e Linhas", "Linhas", "Colunas", "Pontos"],
                key="tipo_grafico_estilo",
            )

            # Identificação automática das colunas-chave da planta
            potencia_col = next(
                (c for c in var_cols if "power" in c.lower() or "potência" in c.lower() or "potencia" in c.lower()),
                None,
            )
            temp_mod_col = next(
                (c for c in var_cols if "temp" in c.lower() and ("mod" in c.lower() or "fv" in c.lower())),
                None,
            )
            irrad_col = next(
                (
                    c for c in var_cols
                    if "piranometro" in c.lower() or "irradiância" in c.lower() or "g" == c.lower() or "irrad" in c.lower()
                ),
                None,
            )
            variavel_temperatura = eh_variavel_temperatura(variavel_y)

            # Busca a data exata em que ocorreu o valor máximo.
            def obter_data_maxima(col_nome):
                if col_nome and not df[col_nome].dropna().empty:
                    idx_max = df[col_nome].idxmax()
                    return df.loc[idx_max, col_data].strftime("%d/%m/%Y")
                return "N/A"

            # =========================================================================
            # 2. INDICADORES GERAIS E QUALIDADE DOS DADOS
            # =========================================================================
            renderizar_cabecalho_secao(
                titulo="📊 Indicadores Gerais e Qualidade dos Dados",
                descricao="Resumo executivo da integridade da planilha e dos extremos registrados pelos principais sensores da planta.",
                nivel="h2",
                numero="02",
            )

            total_celulas = df[var_cols].size
            celulas_vazias = df[var_cols].isnull().sum().sum()
            pct_saude = ((total_celulas - celulas_vazias) / total_celulas) * 100 if total_celulas > 0 else 100

            if celulas_vazias > 0:
                st.warning(
                    f"⚠️ **Aviso de Integridade:** Foram identificadas **{celulas_vazias} células em branco/nulas** "
                    f"na planilha ({pct_saude:.1f}% de preenchimento). Os cálculos e gráficos tratam automaticamente "
                    "essas lacunas sem travar o painel."
                )
            else:
                st.success("✅ **Qualidade dos Dados:** Planilha 100% preenchida (sem células em branco).")

            data_pot_max = obter_data_maxima(potencia_col)
            data_temp_max = obter_data_maxima(temp_mod_col)
            data_irrad_max = obter_data_maxima(irrad_col)

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                with st.container(border=True):
                    val_p = f"{df[potencia_col].max():.2f} W" if potencia_col and df[potencia_col].notna().any() else "N/A"
                    st.metric("Potência Máxima", val_p, delta=f"📅 {data_pot_max}", delta_color="off")
            with c2:
                with st.container(border=True):
                    val_e = f"{(df[potencia_col].sum() * 0.25) / 1000:.2f} kWh" if potencia_col and df[potencia_col].notna().any() else "N/A"
                    st.metric("Energia Estimada Total (geração)", val_e)
            with c3:
                with st.container(border=True):
                    val_t = f"{df[temp_mod_col].max():.1f} °C" if temp_mod_col and df[temp_mod_col].notna().any() else "N/A"
                    st.metric("Temp. Máxima Módulo", val_t, delta=f"📅 {data_temp_max}", delta_color="off")
            with c4:
                with st.container(border=True):
                    val_i = f"{df[irrad_col].max():.1f} W/m²" if irrad_col and df[irrad_col].notna().any() else "N/A"
                    st.metric("Irradiância Máxima", val_i, delta=f"📅 {data_irrad_max}", delta_color="off")

            # =========================================================================
            # 3. CONDIÇÕES TÉRMICAS (QUANDO APLICÁVEL)
            # =========================================================================
            if variavel_temperatura:
                st.divider()
                exibir_condicoes_termicas(df, variavel_y, irrad_col, tema_visual)

            # =========================================================================
            # 4. DESTAQUES DE DESEMPENHO DA VARIÁVEL SELECIONADA
            # =========================================================================
            st.divider()
            renderizar_cabecalho_secao(
                titulo=f"🏆 Destaques de Desempenho — {variavel_y}",
                tipo_badge="variavel",
                descricao="Identifica automaticamente o dia e o mês com as maiores médias registradas para a variável principal selecionada.",
                nivel="h2",
                numero="04",
            )

            df_dia_grp = df.groupby("Dia_Data")[variavel_y].mean().reset_index()
            top_dia_row = (
                df_dia_grp.loc[df_dia_grp[variavel_y].idxmax()]
                if not df_dia_grp.empty and df_dia_grp[variavel_y].notna().any()
                else None
            )

            df_mes_grp_total = df.groupby(["Ano_Num", "Mes_Num", "Nome_Mes_Formatado"])[variavel_y].mean().reset_index()
            top_mes_row = (
                df_mes_grp_total.loc[df_mes_grp_total[variavel_y].idxmax()]
                if not df_mes_grp_total.empty and df_mes_grp_total[variavel_y].notna().any()
                else None
            )

            ct1, ct2 = st.columns(2)
            with ct1:
                with st.container(border=True):
                    if top_dia_row is not None:
                        st.metric(
                            "🥇 Dia de Maior Média",
                            f"{top_dia_row['Dia_Data'].strftime('%d/%m/%Y')}",
                            f"Média: {top_dia_row[variavel_y]:.2f}",
                        )
                    else:
                        st.metric("🥇 Dia de Maior Média", "N/A")
            with ct2:
                with st.container(border=True):
                    if top_mes_row is not None:
                        label_mes = f"{top_mes_row['Nome_Mes_Formatado']}/{int(top_mes_row['Ano_Num'])}"
                        st.metric("🏆 Mês de Maior Média", label_mes, f"Média: {top_mes_row[variavel_y]:.2f}")
                    else:
                        st.metric("🏆 Mês de Maior Média", "N/A")

            # =========================================================================
            # 5. VISÃO HISTÓRICA COMPLETA
            # =========================================================================
            st.divider()
            renderizar_cabecalho_secao(
                titulo=f"🌐 Visão Histórica Completa ({variavel_y})",
                tipo_badge="variavel",
                descricao="Evolução cronológica contínua das médias mensais de todos os meses presentes na planilha importada.",
                nivel="h2",
                numero="05",
            )

            df_hist_grp = (
                df.groupby(["Ano_Mes_Sort", "Ano_Mes_Texto"])[variavel_y]
                .mean()
                .reset_index()
                .sort_values("Ano_Mes_Sort")
            )

            fig_hist = criar_grafico_base(
                df_hist_grp,
                x_col="Ano_Mes_Texto",
                y_col=variavel_y,
                titulo=f"Evolução Média Mensal de {variavel_y} (Todos os Meses do Arquivo)",
                tipo_grafico=tipo_grafico,
                cor="#8E44AD",
            )
            fig_hist.update_layout(xaxis=dict(title="Mês/Ano"), yaxis=dict(title=variavel_y))
            exibir_grafico(fig_hist)

            # =========================================================================
            # 6. ANÁLISES TEMPORAIS: SEMESTRAL, MENSAL E DIÁRIA
            # =========================================================================
            st.divider()
            renderizar_cabecalho_secao(
                titulo="📈 Análises Temporais (Semestral, Mensal e Diária)",
                tipo_badge="variavel",
                descricao="Explore a variável selecionada em diferentes granularidades de tempo usando o Modo Grid ou o Modo Foco.",
                nivel="h2",
                numero="06",
            )
            anos_disponiveis = sorted(df["Ano_Num"].dropna().unique())

            if modo_exibicao == "📊 Modo Grid (3 Simultâneos)":
                g1, g2, g3 = st.columns(3)

                # CARD 1: SEMESTRAL
                with g1:
                    with st.container(border=True):
                        renderizar_cabecalho_card("🗓️ Visão Semestral", "variavel")
                        cs1, cs2 = st.columns(2)
                        with cs1:
                            ano_semestral = st.selectbox("Ano:", anos_disponiveis, key="k_ano_semestral")
                        semestres_disp = sorted(df[df["Ano_Num"] == ano_semestral]["Semestre_Nome"].dropna().unique())
                        with cs2:
                            semestre_sel = st.selectbox("Semestre:", semestres_disp, key="k_semestre_semestral")

                        df_sem = df[(df["Ano_Num"] == ano_semestral) & (df["Semestre_Nome"] == semestre_sel)]
                        df_sem_grp = (
                            df_sem.groupby(["Mes_Num", "Nome_Mes_Formatado"])[variavel_y]
                            .mean()
                            .reset_index()
                            .sort_values("Mes_Num")
                        )
                        fig_sem = criar_grafico_base(
                            df_sem_grp,
                            "Nome_Mes_Formatado",
                            variavel_y,
                            f"Média Mensal de {variavel_y} ({semestre_sel}/{ano_semestral})",
                            tipo_grafico,
                            "#E67E22",
                        )
                        fig_sem.update_layout(xaxis_title="Mês", yaxis_title=variavel_y)
                        exibir_grafico(fig_sem)

                # CARD 2: MENSAL
                with g2:
                    with st.container(border=True):
                        renderizar_cabecalho_card("📆 Visão Mensal", "variavel")
                        cm1, cm2 = st.columns(2)
                        with cm1:
                            ano_mensal = st.selectbox("Ano:", anos_disponiveis, key="k_ano_mensal")
                        meses_disp = sorted(df[df["Ano_Num"] == ano_mensal]["Mes_Num"].dropna().unique())
                        with cm2:
                            mes_mensal = st.selectbox("Mês:", meses_disp, key="k_mes_mensal")

                        df_mes = df[(df["Ano_Num"] == ano_mensal) & (df["Mes_Num"] == mes_mensal)]
                        df_mes_grp = df_mes.groupby("Dia_Do_Mes")[variavel_y].mean().reset_index()
                        fig_mes = criar_grafico_base(
                            df_mes_grp,
                            "Dia_Do_Mes",
                            variavel_y,
                            f"Média Diária de {variavel_y} ({mes_mensal:02d}/{ano_mensal})",
                            tipo_grafico,
                            "#2980B9",
                        )
                        fig_mes.update_layout(
                            xaxis=dict(title="Dia do mês", tickmode="linear", dtick=1),
                            yaxis_title=variavel_y,
                        )
                        exibir_grafico(fig_mes)

                # CARD 3: DIÁRIO
                with g3:
                    with st.container(border=True):
                        renderizar_cabecalho_card("🕐 Visão Diária", "variavel")
                        dias_disp = sorted(df["Dia_Data"].dropna().unique())
                        dia_diario = st.selectbox(
                            "Data:",
                            dias_disp,
                            format_func=lambda d: d.strftime("%d/%m/%Y"),
                            key="k_dia_diario",
                        )

                        df_dia = df[df["Dia_Data"] == dia_diario].sort_values(by=col_data)
                        fig_dia = criar_grafico_base(
                            df_dia,
                            col_data,
                            variavel_y,
                            f"Intradiário de {variavel_y} ({dia_diario.strftime('%d/%m/%Y')})",
                            tipo_grafico,
                            "#27AE60",
                        )
                        fig_dia.update_layout(xaxis_title="Horário", yaxis_title=variavel_y)
                        fig_dia.update_xaxes(tickformat="%H:%M")
                        exibir_grafico(fig_dia)

            else:
                # MODO FOCO (AMPLIADO)
                with st.container(border=True):
                    renderizar_cabecalho_card("🔍 Selecione o Gráfico para Ampliar", "variavel")
                    opcao_foco = st.radio(
                        "Gráfico em Destaque:",
                        ["🗓️ Semestral", "📆 Mensal", "🕐 Diário"],
                        horizontal=True,
                        key="opcao_foco_temporal",
                    )

                    if "Semestral" in opcao_foco:
                        cf1, cf2 = st.columns(2)
                        with cf1:
                            ano_semestral = st.selectbox("Ano:", anos_disponiveis, key="foco_ano_s")
                        semestres_disp = sorted(df[df["Ano_Num"] == ano_semestral]["Semestre_Nome"].dropna().unique())
                        with cf2:
                            semestre_sel = st.selectbox("Semestre:", semestres_disp, key="foco_semestre")
                        df_sem = df[(df["Ano_Num"] == ano_semestral) & (df["Semestre_Nome"] == semestre_sel)]
                        df_sem_grp = (
                            df_sem.groupby(["Mes_Num", "Nome_Mes_Formatado"])[variavel_y]
                            .mean()
                            .reset_index()
                            .sort_values("Mes_Num")
                        )
                        fig_sem = criar_grafico_base(
                            df_sem_grp,
                            "Nome_Mes_Formatado",
                            variavel_y,
                            f"Evolução Semestral de {variavel_y} ({semestre_sel}/{ano_semestral})",
                            tipo_grafico,
                            "#E67E22",
                        )
                        fig_sem.update_layout(xaxis_title="Mês", yaxis_title=variavel_y)
                        exibir_grafico(fig_sem)

                    elif "Mensal" in opcao_foco:
                        cf1, cf2 = st.columns(2)
                        with cf1:
                            ano_mensal = st.selectbox("Ano:", anos_disponiveis, key="foco_ano_m")
                        meses_disp = sorted(df[df["Ano_Num"] == ano_mensal]["Mes_Num"].dropna().unique())
                        with cf2:
                            mes_mensal = st.selectbox("Mês:", meses_disp, key="foco_mes")
                        df_mes = df[(df["Ano_Num"] == ano_mensal) & (df["Mes_Num"] == mes_mensal)]
                        df_mes_grp = df_mes.groupby("Dia_Do_Mes")[variavel_y].mean().reset_index()
                        fig_mes = criar_grafico_base(
                            df_mes_grp,
                            "Dia_Do_Mes",
                            variavel_y,
                            f"Evolução Mensal de {variavel_y} ({mes_mensal:02d}/{ano_mensal})",
                            tipo_grafico,
                            "#2980B9",
                        )
                        fig_mes.update_layout(
                            xaxis=dict(title="Dia do mês", tickmode="linear", dtick=1),
                            yaxis_title=variavel_y,
                        )
                        exibir_grafico(fig_mes)

                    else:
                        dias_disp = sorted(df["Dia_Data"].dropna().unique())
                        dia_diario = st.selectbox(
                            "Data:",
                            dias_disp,
                            format_func=lambda d: d.strftime("%d/%m/%Y"),
                            key="foco_dia",
                        )
                        df_dia = df[df["Dia_Data"] == dia_diario].sort_values(by=col_data)
                        fig_dia = criar_grafico_base(
                            df_dia,
                            col_data,
                            variavel_y,
                            f"Evolução Diária de {variavel_y} ({dia_diario.strftime('%d/%m/%Y')})",
                            tipo_grafico,
                            "#27AE60",
                        )
                        fig_dia.update_layout(xaxis_title="Horário", yaxis_title=variavel_y)
                        fig_dia.update_xaxes(tickformat="%H:%M")
                        exibir_grafico(fig_dia)

            # =========================================================================
            # 7. COMPARAÇÕES ENTRE DIFERENTES PERÍODOS (DIAS, MESES E ANOS)
            # =========================================================================
            st.divider()
            renderizar_cabecalho_secao(
                titulo="📅 Comparações entre Diferentes Períodos",
                descricao=(
                    "Sobreponha curvas entre dias (perfil intradiário), entre meses (dia 1 ao 31) e entre anos "
                    "(energia mensal estimada quando há potência disponível)."
                ),
                nivel="h2",
                numero="07",
            )

            tab_dias, tab_meses, tab_anos = st.tabs([
                "🗓️ Comparar dias",
                "📆 Comparar meses",
                "📊 Comparar anos",
            ])

            with tab_dias:
                renderizar_cabecalho_secao(
                    titulo=f"Comparação Intradiária entre Dias ({variavel_y})",
                    tipo_badge="variavel",
                    descricao="Selecione dois ou mais dias para comparar o comportamento intradiário da variável escolhida na barra lateral.",
                    nivel="h3",
                )
                dias_comparacao = sorted(df["Dia_Data"].dropna().unique())
                padrao_dias = dias_comparacao[-2:] if len(dias_comparacao) >= 2 else dias_comparacao
                dias_selecionados = st.multiselect(
                    "Dias para comparar:",
                    options=dias_comparacao,
                    default=padrao_dias,
                    format_func=lambda d: d.strftime("%d/%m/%Y"),
                    key="novos_dias_comparacao",
                )

                if len(dias_selecionados) >= 2:
                    df_dias_novo = df[df["Dia_Data"].isin(dias_selecionados)].copy()
                    df_dias_novo["Horario_Comparacao"] = df_dias_novo[col_data].dt.strftime("%H:%M")
                    df_dias_novo["Dia_Comparacao"] = df_dias_novo["Dia_Data"].apply(
                        lambda d: d.strftime("%d/%m/%Y")
                    )
                    df_dias_novo_grp = (
                        df_dias_novo.groupby(["Dia_Comparacao", "Horario_Comparacao"], as_index=False)[variavel_y]
                        .mean()
                    )
                    fig_dias_novo = px.line(
                        df_dias_novo_grp,
                        x="Horario_Comparacao",
                        y=variavel_y,
                        color="Dia_Comparacao",
                        markers=True,
                        title=f"Comparação Intradiária de {variavel_y}",
                    )
                    fig_dias_novo.update_layout(
                        xaxis_title="Horário",
                        yaxis_title=variavel_y,
                        hovermode="x unified",
                        legend_title="Dia",
                    )
                    exibir_grafico(fig_dias_novo)
                elif len(dias_selecionados) == 1:
                    st.info("Selecione pelo menos dois dias para realizar a comparação.")
                else:
                    st.info("Selecione os dias que deseja comparar.")

            with tab_meses:
                renderizar_cabecalho_secao(
                    titulo=f"Comparação Diária entre Meses ({variavel_y})",
                    tipo_badge="variavel",
                    descricao=(
                        "Selecione dois ou mais meses para sobrepor as curvas de média diária (dia 1 ao 31) "
                        "da variável escolhida na barra lateral."
                    ),
                    nivel="h3",
                )
                meses_disponiveis = (
                    df[["Ano_Mes_Sort", "Ano_Mes_Texto"]]
                    .dropna()
                    .drop_duplicates()
                    .sort_values("Ano_Mes_Sort")
                )
                mapa_meses_adicionais = dict(zip(
                    meses_disponiveis["Ano_Mes_Sort"],
                    meses_disponiveis["Ano_Mes_Texto"],
                ))
                opcoes_meses_adicionais = meses_disponiveis["Ano_Mes_Sort"].tolist()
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
                    key="novos_meses_comparacao",
                )

                if len(meses_adicionais_selecionados) >= 2:
                    df_meses_adicionais = df[
                        df["Ano_Mes_Sort"].isin(meses_adicionais_selecionados)
                    ].copy()
                    df_meses_adicionais["Mes_Comparacao"] = df_meses_adicionais["Ano_Mes_Sort"].map(
                        mapa_meses_adicionais
                    )
                    df_meses_adicionais_grp = (
                        df_meses_adicionais
                        .groupby(["Mes_Comparacao", "Dia_Do_Mes"], as_index=False)[variavel_y]
                        .mean()
                    )
                    fig_meses_adicionais = px.line(
                        df_meses_adicionais_grp,
                        x="Dia_Do_Mes",
                        y=variavel_y,
                        color="Mes_Comparacao",
                        markers=True,
                        title=f"Curvas Comparativas de {variavel_y} entre Meses (Dia 1 ao 31)",
                    )
                    fig_meses_adicionais.update_layout(
                        xaxis=dict(title="Dia do mês", tickmode="linear", dtick=1),
                        yaxis_title=variavel_y,
                        hovermode="x unified",
                        legend_title="Mês",
                    )
                    exibir_grafico(fig_meses_adicionais)
                elif len(meses_adicionais_selecionados) == 1:
                    st.info("Selecione pelo menos dois meses para realizar a comparação.")
                else:
                    st.info("Selecione os meses que deseja comparar.")

            with tab_anos:
                if potencia_col:
                    renderizar_cabecalho_secao(
                        titulo="Comparação Anual de Energia Mensal Estimada (kWh)",
                        tipo_badge="geracao",
                        descricao=(
                            f"Este gráfico utiliza exclusivamente a coluna de potência ({potencia_col}) para calcular "
                            "a energia mensal estimada em kWh (amostragem de 15 minutos), independentemente da variável "
                            "selecionada na barra lateral."
                        ),
                        nivel="h3",
                    )
                else:
                    renderizar_cabecalho_secao(
                        titulo=f"Comparação Anual da Média Mensal ({variavel_y})",
                        tipo_badge="variavel",
                        descricao="Como não foi detectada coluna de potência, o comparativo anual acompanha a média mensal da variável selecionada.",
                        nivel="h3",
                    )

                anos_para_comparar = sorted(df["Ano_Num"].dropna().unique())
                padrao_anos = anos_para_comparar[-2:] if len(anos_para_comparar) >= 2 else anos_para_comparar
                anos_selecionados = st.multiselect(
                    "Anos para comparar:",
                    options=anos_para_comparar,
                    default=padrao_anos,
                    key="novos_anos_comparacao",
                )

                if len(anos_selecionados) >= 2:
                    df_anos_novo = df[df["Ano_Num"].isin(anos_selecionados)].copy()
                    if potencia_col:
                        df_anos_novo["_Energia_Intervalo_kWh"] = df_anos_novo[potencia_col] * 0.25 / 1000
                        df_anos_grp = (
                            df_anos_novo.groupby(["Ano_Num", "Mes_Num"], as_index=False)["_Energia_Intervalo_kWh"]
                            .sum(min_count=1)
                        )
                        df_anos_grp = df_anos_grp.rename(
                            columns={"_Energia_Intervalo_kWh": "Energia mensal estimada (kWh)"}
                        )
                        coluna_ano_y = "Energia mensal estimada (kWh)"
                        titulo_ano = "Energia Mensal Estimada por Ano (kWh) — Análise Exclusiva de Geração"
                        eixo_y_ano = "Energia estimada (kWh)"
                    else:
                        df_anos_grp = (
                            df_anos_novo.groupby(["Ano_Num", "Mes_Num"], as_index=False)[variavel_y]
                            .mean()
                        )
                        coluna_ano_y = variavel_y
                        titulo_ano = f"Média Mensal de {variavel_y} por Ano"
                        eixo_y_ano = variavel_y

                    meses_nomes = {
                        1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
                        7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
                    }
                    df_anos_grp["Mês"] = df_anos_grp["Mes_Num"].map(meses_nomes)
                    df_anos_grp["Ano"] = df_anos_grp["Ano_Num"].astype(int).astype(str)
                    fig_anos_novo = px.line(
                        df_anos_grp,
                        x="Mes_Num",
                        y=coluna_ano_y,
                        color="Ano",
                        markers=True,
                        title=titulo_ano,
                    )
                    fig_anos_novo.update_layout(
                        xaxis=dict(
                            title="Mês",
                            tickmode="array",
                            tickvals=list(range(1, 13)),
                            ticktext=[meses_nomes[m] for m in range(1, 13)],
                        ),
                        yaxis_title=eixo_y_ano,
                        hovermode="x unified",
                        legend_title="Ano",
                    )
                    exibir_grafico(fig_anos_novo)
                elif len(anos_selecionados) == 1:
                    st.info("Selecione pelo menos dois anos para realizar a comparação.")
                else:
                    st.info("Selecione os anos que deseja comparar.")

            # =========================================================================
            # 8. COMPARAÇÃO ENTRE DIFERENTES GRANDEZAS FÍSICAS
            # =========================================================================
            st.divider()
            renderizar_cabecalho_secao(
                titulo="🔄 Comparação entre Diferentes Grandezas Físicas",
                tipo_badge="variavel",
                descricao=(
                    "Correlacione a variável principal selecionada (eixo esquerdo) com até 3 grandezas secundárias "
                    "(eixo direito) em um dia específico ou ao longo de um mês inteiro."
                ),
                nivel="h2",
                numero="08",
            )

            col_g_per, col_g_data = st.columns([1, 2])
            with col_g_per:
                periodo_comp_var = st.radio(
                    "Período da comparação:",
                    options=["Diária", "Mensal"],
                    horizontal=True,
                    key="periodo_comparacao_grandezas",
                )

            with col_g_data:
                if periodo_comp_var == "Diária":
                    dias_disp = sorted(df["Dia_Data"].dropna().unique())
                    dia_comp_var = st.selectbox(
                        "Data para análise das grandezas:",
                        dias_disp,
                        format_func=lambda d: d.strftime("%d/%m/%Y"),
                        key="dia_comp_var",
                    )
                    df_comp_var = df[df["Dia_Data"] == dia_comp_var].sort_values(by=col_data)
                    periodo_comp_label = dia_comp_var.strftime("%d/%m/%Y")
                    eixo_x_comp = "Horário"
                else:
                    meses_comp_var = (
                        df[["Ano_Mes_Sort", "Ano_Mes_Texto"]]
                        .dropna()
                        .drop_duplicates()
                        .sort_values("Ano_Mes_Sort")
                    )
                    mapa_meses_comp_var = dict(zip(
                        meses_comp_var["Ano_Mes_Sort"],
                        meses_comp_var["Ano_Mes_Texto"],
                    ))
                    meses_opcoes_comp_var = meses_comp_var["Ano_Mes_Sort"].tolist()
                    mes_comp_var = st.selectbox(
                        "Mês para análise das grandezas:",
                        options=meses_opcoes_comp_var,
                        format_func=lambda mes: mapa_meses_comp_var[mes],
                        key="mes_comp_var",
                    )
                    df_comp_var = df[df["Ano_Mes_Sort"] == mes_comp_var].sort_values(by=col_data)
                    periodo_comp_label = mapa_meses_comp_var[mes_comp_var]
                    eixo_x_comp = "Data e horário"

            var_opcoes = [c for c in var_cols if c != variavel_y]
            vars_comparacao = st.multiselect(
                "Selecione até 3 grandezas secundárias para comparar:",
                options=var_opcoes,
                max_selections=3,
                key="grandezas_secundarias_comparacao",
            )

            if vars_comparacao:
                fig_comp = make_subplots(specs=[[{"secondary_y": True}]])
                fig_comp.add_trace(
                    go.Scatter(
                        x=df_comp_var[col_data],
                        y=df_comp_var[variavel_y],
                        name=f"Principal: {variavel_y}",
                        line=dict(color="#27AE60", width=3),
                    ),
                    secondary_y=False,
                )

                cores_sec = ["#E74C3C", "#8E44AD", "#F39C12"]
                for idx, v_sec in enumerate(vars_comparacao):
                    fig_comp.add_trace(
                        go.Scatter(
                            x=df_comp_var[col_data],
                            y=df_comp_var[v_sec],
                            name=v_sec,
                            line=dict(
                                color=cores_sec[idx % len(cores_sec)],
                                width=2,
                                dash="dot",
                            ),
                        ),
                        secondary_y=True,
                    )

                fig_comp.update_layout(
                    title=f"Comparação de Grandezas ({variavel_y} × Secundárias) — {periodo_comp_label}",
                    hovermode="x unified",
                    xaxis_title=eixo_x_comp,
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

            # =========================================================================
            # 9. DISTRIBUIÇÃO PERCENTUAL POR MÊS (ROSCA 2.5D)
            # =========================================================================
            st.divider()
            renderizar_cabecalho_secao(
                titulo=f"🍩 Distribuição Percentual por Mês ({variavel_y})",
                tipo_badge="variavel",
                descricao="Representação em rosca com efeito 2.5D da participação percentual das médias mensais da variável selecionada.",
                nivel="h2",
                numero="09",
            )

            exp_col, pie_col = st.columns([0.95, 1.35], gap="large")

            with exp_col:
                st.markdown(
                    """
                    <div class="explanation-box">
                        <h4>💡 Como interpretar este gráfico?</h4>
                        <p>Este gráfico de rosca representa a <b>participação percentual</b> de cada mês na soma das médias mensais da variável selecionada.</p>
                        <ul>
                            <li><b>Fatias maiores:</b> indicam os meses com médias relativamente maiores para a grandeza escolhida.</li>
                            <li><b>Fatias menores:</b> indicam meses com médias relativamente menores. A interpretação depende da variável: em potência pode refletir menor geração; em temperatura, uma condição térmica mais baixa.</li>
                            <li><b>Interatividade:</b> passe o ponteiro sobre uma fatia para consultar o mês, a média mensal utilizada e sua participação percentual.</li>
                        </ul>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with pie_col:
                with st.container(border=True):
                    df_pie_grp = (
                        df.groupby(["Mes_Num", "Nome_Mes_Formatado"], as_index=False)[variavel_y]
                        .mean()
                        .dropna(subset=[variavel_y])
                        .sort_values("Mes_Num")
                    )
                    df_pie_valid = df_pie_grp[df_pie_grp[variavel_y] > 0].copy()
                    if not df_pie_valid.empty:
                        fig_pie = criar_grafico_rosca_25d(df_pie_valid, variavel_y, tema_visual)
                        exibir_grafico(fig_pie, margem_topo=92, aplicar_eixos=False)
                    else:
                        st.info(
                            f"Não há médias mensais positivas disponíveis para montar o gráfico de rosca de {variavel_y}."
                        )

            # =========================================================================
            # 10. ANÁLISE ESPECÍFICA DE GERAÇÃO E POSSÍVEIS ANOMALIAS
            # =========================================================================
            st.divider()
            renderizar_cabecalho_secao(
                titulo="🚨 Análise de Geração e Possíveis Anomalias",
                tipo_badge="geracao",
                descricao=(
                    "Seção exclusiva de desempenho energético da planta: utiliza potência e irradiância para comparar "
                    "a energia diária estimada com uma referência estatística histórica, independentemente da variável "
                    "selecionada na barra lateral."
                ),
                nivel="h2",
                numero="10",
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
                df_anomalia_base["_Energia_Intervalo_kWh"] = df_anomalia_base[potencia_col] * 0.25 / 1000
                agregacoes_diarias = {
                    "Energia_kWh": ("_Energia_Intervalo_kWh", lambda s: s.sum(min_count=1)),
                    "Amostras": (potencia_col, "count"),
                    "Potencia_Media": (potencia_col, "mean"),
                    "Potencia_Maxima": (potencia_col, "max"),
                }
                df_diario_energia = (
                    df_anomalia_base.groupby("Dia_Data")
                    .agg(**agregacoes_diarias)
                    .reset_index()
                )
                df_diario_energia["Mes_Num"] = pd.to_datetime(df_diario_energia["Dia_Data"]).dt.month

                if irrad_col:
                    df_irrad_diaria = df.dropna(subset=[irrad_col]).copy()
                    # Irradiância (W/m²) integrada em intervalos de 15 min -> kWh/m².
                    df_irrad_diaria["_Irradiacao_Intervalo_kWh_m2"] = df_irrad_diaria[irrad_col] * 0.25 / 1000
                    df_irrad_diaria = (
                        df_irrad_diaria.groupby("Dia_Data")["_Irradiacao_Intervalo_kWh_m2"]
                        .sum(min_count=1)
                        .reset_index(name="Irradiacao_kWh_m2")
                    )
                    df_diario_energia = df_diario_energia.merge(df_irrad_diaria, on="Dia_Data", how="left")
                    denominador_irrad = df_diario_energia["Irradiacao_kWh_m2"].where(
                        df_diario_energia["Irradiacao_kWh_m2"] > 0
                    )
                    df_diario_energia["Energia_por_Irradiacao"] = (
                        df_diario_energia["Energia_kWh"] / denominador_irrad
                    )

                # Dias com menos de 75% da quantidade típica de amostras não entram
                # na referência nem na classificação de anomalia, pois podem estar incompletos.
                amostras_tipicas = df_diario_energia["Amostras"].median()
                if pd.notna(amostras_tipicas) and amostras_tipicas > 0:
                    df_diario_energia["Dados_Completos"] = df_diario_energia["Amostras"] >= (0.75 * amostras_tipicas)
                else:
                    df_diario_energia["Dados_Completos"] = False

                if irrad_col:
                    IRRADIACAO_MINIMA_REFERENCIA = 0.5
                    condicao_referencia = (
                        df_diario_energia["Irradiacao_kWh_m2"].notna()
                        & (df_diario_energia["Irradiacao_kWh_m2"] >= IRRADIACAO_MINIMA_REFERENCIA)
                        & df_diario_energia["Dados_Completos"]
                        & df_diario_energia["Energia_por_Irradiacao"].notna()
                        & (df_diario_energia["Energia_por_Irradiacao"] > 0)
                    )
                    dias_com_irradiacao = df_diario_energia.loc[condicao_referencia].copy()
                    referencia_mediana_global = (
                        float(dias_com_irradiacao["Energia_por_Irradiacao"].median())
                        if not dias_com_irradiacao.empty else None
                    )
                    referencia_media_global = (
                        float(dias_com_irradiacao["Energia_por_Irradiacao"].mean())
                        if not dias_com_irradiacao.empty else None
                    )

                    metodos_referencia = [
                        "Mediana do mesmo mês do ano (recomendada)",
                        "Mediana do histórico completo",
                        "Média do histórico completo",
                        "Valor manual",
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
                            ),
                        )
                    with col_sens:
                        limite_amostras = st.slider(
                            "Sensibilidade para sinalizar desempenho abaixo da referência:",
                            min_value=10,
                            max_value=50,
                            value=20,
                            step=5,
                            format="%d",
                            key="sensibilidade_anomalia",
                            help=(
                                "Exemplo: 25% sinaliza quando o índice diário fica abaixo de 75% da referência. "
                                "Isso não representa uma tolerância oficial do fabricante."
                            ),
                        )
                    with col_badge:
                        st.markdown(
                            f'<div class="sensitivity-badge">{limite_amostras}%</div>',
                            unsafe_allow_html=True,
                        )

                    referencia_manual = None
                    if metodo_referencia == "Valor manual":
                        valor_padrao_manual = (
                            referencia_mediana_global
                            if referencia_mediana_global and referencia_mediana_global > 0
                            else 0.5
                        )
                        referencia_manual = st.number_input(
                            "Índice de referência manual (kWh ÷ kWh/m²)",
                            min_value=0.0001,
                            max_value=100000.0,
                            value=float(valor_padrao_manual),
                            step=0.01,
                            format="%.4f",
                            key="referencia_manual_anomalia",
                            help=(
                                "Informe o índice energia/irradiação que deseja adotar como meta de comparação. "
                                "Use um valor obtido de um período comprovadamente saudável ou definido em um estudo técnico."
                            ),
                        )

                    # A referência é materializada por dia para que cada linha da tabela
                    # mostre exatamente o valor usado em sua classificação.
                    df_diario_energia["Referencia_Indice"] = float("nan")
                    df_diario_energia["Dias_Referencia"] = 0
                    df_diario_energia["Metodo_Referencia_Usado"] = "Sem referência suficiente"

                    if metodo_referencia == "Mediana do mesmo mês do ano (recomendada)":
                        estatisticas_mensais = (
                            dias_com_irradiacao.groupby("Mes_Num")["Energia_por_Irradiacao"]
                            .agg(["median", "count"])
                        )
                        for mes_num, estatistica in estatisticas_mensais.iterrows():
                            mascara_mes = df_diario_energia["Mes_Num"] == int(mes_num)
                            quantidade_mes = int(estatistica["count"])
                            if quantidade_mes >= 5:
                                df_diario_energia.loc[mascara_mes, "Referencia_Indice"] = float(estatistica["median"])
                                df_diario_energia.loc[mascara_mes, "Dias_Referencia"] = quantidade_mes
                                df_diario_energia.loc[mascara_mes, "Metodo_Referencia_Usado"] = (
                                    f"Mediana de {quantidade_mes} dias do mesmo mês"
                                )
                            elif referencia_mediana_global is not None:
                                df_diario_energia.loc[mascara_mes, "Referencia_Indice"] = referencia_mediana_global
                                df_diario_energia.loc[mascara_mes, "Dias_Referencia"] = len(dias_com_irradiacao)
                                df_diario_energia.loc[mascara_mes, "Metodo_Referencia_Usado"] = (
                                    f"Mediana global (fallback: {quantidade_mes} dias no mês)"
                                )
                        meses_sem_linha = ~df_diario_energia["Mes_Num"].isin(estatisticas_mensais.index)
                        if referencia_mediana_global is not None:
                            df_diario_energia.loc[meses_sem_linha, "Referencia_Indice"] = referencia_mediana_global
                            df_diario_energia.loc[meses_sem_linha, "Dias_Referencia"] = len(dias_com_irradiacao)
                            df_diario_energia.loc[meses_sem_linha, "Metodo_Referencia_Usado"] = (
                                "Mediana global (sem amostra mensal)"
                            )

                    elif metodo_referencia == "Mediana do histórico completo":
                        if referencia_mediana_global is not None:
                            df_diario_energia["Referencia_Indice"] = referencia_mediana_global
                            df_diario_energia["Dias_Referencia"] = len(dias_com_irradiacao)
                            df_diario_energia["Metodo_Referencia_Usado"] = "Mediana do histórico completo"

                    elif metodo_referencia == "Média do histórico completo":
                        if referencia_media_global is not None:
                            df_diario_energia["Referencia_Indice"] = referencia_media_global
                            df_diario_energia["Dias_Referencia"] = len(dias_com_irradiacao)
                            df_diario_energia["Metodo_Referencia_Usado"] = "Média do histórico completo"

                    elif metodo_referencia == "Valor manual":
                        df_diario_energia["Referencia_Indice"] = float(referencia_manual)
                        df_diario_energia["Dias_Referencia"] = 0
                        df_diario_energia["Metodo_Referencia_Usado"] = "Referência manual definida pelo usuário"

                    df_diario_energia["Limite_Alerta"] = (
                        df_diario_energia["Referencia_Indice"] * (1 - limite_amostras / 100)
                    )
                    df_diario_energia["Desvio_Referencia_pct"] = (
                        (df_diario_energia["Energia_por_Irradiacao"] / df_diario_energia["Referencia_Indice"] - 1) * 100
                    )

                    condicao_comparavel = (
                        df_diario_energia["Irradiacao_kWh_m2"].notna()
                        & (df_diario_energia["Irradiacao_kWh_m2"] >= IRRADIACAO_MINIMA_REFERENCIA)
                        & df_diario_energia["Dados_Completos"]
                        & df_diario_energia["Energia_por_Irradiacao"].notna()
                    )
                    condicao_com_referencia = (
                        condicao_comparavel
                        & df_diario_energia["Referencia_Indice"].notna()
                        & (df_diario_energia["Referencia_Indice"] > 0)
                    )
                    df_diario_energia["Classificacao"] = "Sem irradiância suficiente"
                    df_diario_energia.loc[
                        condicao_comparavel & ~condicao_com_referencia,
                        "Classificacao",
                    ] = "Sem referência suficiente"
                    df_diario_energia.loc[condicao_com_referencia, "Classificacao"] = "Dentro da referência"
                    condicao_anomalia = (
                        condicao_com_referencia
                        & (df_diario_energia["Energia_por_Irradiacao"] < df_diario_energia["Limite_Alerta"])
                    )
                    df_diario_energia.loc[condicao_anomalia, "Classificacao"] = "Possível anomalia"
                else:
                    limite_amostras = 20
                    df_diario_energia["Classificacao"] = "Menor geração (sem ajuste por irradiância)"

                df_diario_energia.loc[~df_diario_energia["Dados_Completos"], "Classificacao"] = "Dados incompletos"

                if not df_diario_energia.empty:
                    menor_dia = df_diario_energia.loc[df_diario_energia["Energia_kWh"].idxmin()]
                    maior_dia = df_diario_energia.loc[df_diario_energia["Energia_kWh"].idxmax()]
                    ka, kb, kc = st.columns(3)
                    with ka:
                        st.metric(
                            "Menor geração diária",
                            f"{menor_dia['Energia_kWh']:.2f} kWh",
                            delta=menor_dia["Dia_Data"].strftime("%d/%m/%Y"),
                            delta_color="off",
                        )
                    with kb:
                        st.metric(
                            "Maior geração diária",
                            f"{maior_dia['Energia_kWh']:.2f} kWh",
                            delta=maior_dia["Dia_Data"].strftime("%d/%m/%Y"),
                            delta_color="off",
                        )
                    with kc:
                        qtd_anomalias = int((df_diario_energia["Classificacao"] == "Possível anomalia").sum())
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
                            f"Base energética calculada com a coluna `{potencia_col}` e irradiância `{irrad_col}`."
                        )

                    renderizar_cabecalho_secao(
                        titulo="Energia Estimada por Dia e Classificação de Desempenho",
                        tipo_badge="geracao",
                        nivel="h3",
                    )
                    df_energia_plot = df_diario_energia.sort_values("Dia_Data")
                    fig_energia_dias = px.bar(
                        df_energia_plot,
                        x="Dia_Data",
                        y="Energia_kWh",
                        color="Classificacao",
                        title="Energia Estimada por Dia (kWh) e Classificação — Análise Exclusiva de Geração",
                        color_discrete_map={
                            "Dentro da referência": "#25A56A",
                            "Possível anomalia": "#E74C3C",
                            "Menor geração (sem ajuste por irradiância)": "#E67E22",
                            "Sem referência suficiente": "#7F8C8D",
                            "Sem irradiância suficiente": "#3498DB",
                            "Dados incompletos": "#8E44AD",
                        },
                    )
                    fig_energia_dias.update_layout(
                        xaxis_title="Dia",
                        yaxis_title="Energia estimada (kWh)",
                        hovermode="x unified",
                        legend_title="Classificação",
                    )
                    exibir_grafico(fig_energia_dias)

                    if irrad_col:
                        df_indice_plot = df_diario_energia.loc[condicao_com_referencia].sort_values("Dia_Data").copy()
                        if not df_indice_plot.empty:
                            renderizar_cabecalho_secao(
                                titulo="Índice Energia/Irradiação: Dias Observados × Referência",
                                tipo_badge="geracao",
                                nivel="h3",
                            )
                            fig_indice_ref = go.Figure()
                            fig_indice_ref.add_trace(
                                go.Scatter(
                                    x=df_indice_plot["Dia_Data"],
                                    y=df_indice_plot["Energia_por_Irradiacao"],
                                    mode="lines+markers",
                                    name="Índice diário observado",
                                    line=dict(color="#2D9CDB", width=2),
                                    marker=dict(size=6),
                                    customdata=df_indice_plot[
                                        ["Referencia_Indice", "Limite_Alerta", "Desvio_Referencia_pct"]
                                    ],
                                    hovertemplate=(
                                        "Dia: %{x|%d/%m/%Y}<br>Índice observado: %{y:.4f}"
                                        "<br>Referência: %{customdata[0]:.4f}"
                                        "<br>Limite de alerta: %{customdata[1]:.4f}"
                                        "<br>Desvio: %{customdata[2]:.1f}%<extra></extra>"
                                    ),
                                )
                            )
                            fig_indice_ref.add_trace(
                                go.Scatter(
                                    x=df_indice_plot["Dia_Data"],
                                    y=df_indice_plot["Referencia_Indice"],
                                    mode="lines",
                                    name="Referência aplicada",
                                    line=dict(color="#25A56A", width=2, dash="solid"),
                                )
                            )
                            fig_indice_ref.add_trace(
                                go.Scatter(
                                    x=df_indice_plot["Dia_Data"],
                                    y=df_indice_plot["Limite_Alerta"],
                                    mode="lines",
                                    name=f"Limite de alerta (-{limite_amostras}%)",
                                    line=dict(color="#E74C3C", width=2, dash="dash"),
                                )
                            )
                            fig_indice_ref.update_layout(
                                title="Índice Energia/Irradiação (kWh ÷ kWh/m²): Observado × Referência",
                                xaxis_title="Dia",
                                yaxis_title="Índice energia/irradiação (kWh ÷ kWh/m²)",
                                hovermode="x unified",
                                legend_title="Séries",
                            )
                            exibir_grafico(fig_indice_ref)

                        renderizar_cabecalho_secao(
                            titulo="Dias com Possível Desempenho Abaixo da Referência",
                            tipo_badge="geracao",
                            descricao=(
                                "A tabela mostra o índice medido, a referência aplicada àquela data e o limite abaixo do qual "
                                "o dia é sinalizado. Em referências sazonais, o valor pode variar conforme o mês."
                            ),
                            nivel="h4",
                        )
                        df_suspeitos = df_diario_energia[
                            df_diario_energia["Classificacao"].isin(["Possível anomalia", "Dados incompletos"])
                        ].copy()
                        if not df_suspeitos.empty:
                            colunas_tabela = [
                                "Dia_Data", "Energia_kWh", "Irradiacao_kWh_m2",
                                "Energia_por_Irradiacao", "Referencia_Indice", "Limite_Alerta",
                                "Desvio_Referencia_pct", "Dias_Referencia",
                                "Metodo_Referencia_Usado", "Amostras", "Classificacao",
                            ]
                            tabela_suspeitos = (
                                df_suspeitos[colunas_tabela]
                                .sort_values(
                                    ["Classificacao", "Desvio_Referencia_pct"],
                                    ascending=[True, True],
                                    na_position="last",
                                )
                                .rename(
                                    columns={
                                        "Dia_Data": "Dia",
                                        "Energia_kWh": "Energia (kWh)",
                                        "Irradiacao_kWh_m2": "Irradiação (kWh/m²)",
                                        "Energia_por_Irradiacao": "Índice observado",
                                        "Referencia_Indice": "Referência usada",
                                        "Limite_Alerta": "Limite de alerta",
                                        "Desvio_Referencia_pct": "Desvio da referência (%)",
                                        "Dias_Referencia": "Dias na referência",
                                        "Metodo_Referencia_Usado": "Método aplicado",
                                        "Amostras": "Amostras",
                                        "Classificacao": "Classificação",
                                    }
                                )
                            )
                            st.dataframe(
                                tabela_suspeitos,
                                use_container_width=True,
                                hide_index=True,
                                column_config={
                                    "Energia (kWh)": st.column_config.NumberColumn(format="%.4f"),
                                    "Irradiação (kWh/m²)": st.column_config.NumberColumn(format="%.4f"),
                                    "Índice observado": st.column_config.NumberColumn(format="%.4f"),
                                    "Referência usada": st.column_config.NumberColumn(format="%.4f"),
                                    "Limite de alerta": st.column_config.NumberColumn(format="%.4f"),
                                    "Desvio da referência (%)": st.column_config.NumberColumn(format="%.1f%%"),
                                },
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
                            df_diario_energia.nsmallest(10, "Energia_kWh")[
                                ["Dia_Data", "Energia_kWh", "Amostras", "Classificacao"]
                            ],
                            use_container_width=True,
                            hide_index=True,
                        )
                else:
                    st.info("Não há registros suficientes de potência para calcular a geração diária.")
            else:
                st.info(
                    "Não encontrei uma coluna identificável como potência. Para calcular energia diária "
                    "e procurar dias com baixa geração, inclua uma coluna cujo nome contenha 'Power' ou 'Potência'."
                )

            # =========================================================================
            # 11. INSPEÇÃO DA TABELA COMPLETA E DOS DADOS BRUTOS
            # =========================================================================
            st.divider()
            renderizar_cabecalho_secao(
                titulo="🔍 Inspeção da Tabela Completa e Dados Brutos",
                descricao="Consulte diretamente todos os registros normalizados e colunas auxiliares geradas a partir da planilha importada.",
                nivel="h2",
                numero="11",
            )
            with st.expander("Abrir tabela completa de dados processados", expanded=False):
                st.dataframe(df, use_container_width=True)

    else:
        st.info("Por favor, carregue a planilha de dados no menu lateral para iniciar o sistema.")


if __name__ == "__main__":
    main()
