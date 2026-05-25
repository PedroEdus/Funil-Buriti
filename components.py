import base64
import os

import pandas as pd
import plotly.express as px
import streamlit as st

# ── Assets ────────────────────────────────────────────────────────────────────

_ASSETS     = os.path.join(os.path.dirname(__file__), "assets")
LOGO_CLARA  = os.path.join(_ASSETS, "logo_preta.png")
LOGO_ESCURA = os.path.join(_ASSETS, "logo_branca.png")

# ── Paleta ────────────────────────────────────────────────────────────────────

_VERDE_BASE   = "#008140"
_VERDE_ESCURO = "#004d26"
_VERDE_MEDIO  = "#006633"
_VERDE_CLARO  = "#00a851"
_VERDE_BRILHO = "#00cc66"
_BRANCO       = "#ffffff"


def _font_color_para_fundo(hex_color: str) -> str:
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return "black" if lum > 0.55 else "white"

COLOR_MAP = {
    "Aguardando Atendimento": _VERDE_ESCURO,
    "Em Atendimento":         _VERDE_MEDIO,
    "Visita Agendada":        _VERDE_BASE,
    "Negociação":             _VERDE_CLARO,
    "Venda Ganha":            _VERDE_BRILHO,
    "Venda Perdida":          _BRANCO,
    "Acompanhamento":         "#335544",
    "Outros":                 "#444444",
    "On":                     _VERDE_BASE,
    "Off":                    _BRANCO,
}

ORDEM_FUNIL = [
    "Venda Ganha",
    "Negociação",
    "Visita Agendada",
    "Em Atendimento",
    "Aguardando Atendimento",
]

POR_PAGINA = 20

# ── Design System CSS (portado do meta_ads) ───────────────────────────────────

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

.pub-card {
    background: #1c1c1c;
    border-radius: 8px;
    padding: 18px 20px 14px;
    margin-bottom: 4px;
}
.pub-card-title {
    font-family: 'Manrope', sans-serif;
    font-size: 15px;
    font-weight: 600;
    color: #ffffff;
    margin-bottom: 16px;
}

/* ── Barras ── */
.pub-bar-list { display: flex; flex-direction: column; gap: 9px; }
.pub-bar-row {
    display: grid;
    grid-template-columns: 220px 1fr 120px;
    align-items: center;
    gap: 12px;
}
.pub-bar-name {
    font-family: 'Manrope', sans-serif;
    font-size: 12px;
    color: #ffffff;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.pub-bar-track {
    height: 16px;
    background: #262626;
    border-radius: 3px;
    overflow: hidden;
}
.pub-bar-fill {
    height: 100%;
    border-radius: 3px;
    transition: width 0.3s ease;
}
.pub-bar-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: rgba(255,255,255,0.72);
    text-align: right;
    font-variant-numeric: tabular-nums;
}
.pub-bar-legend {
    display: flex;
    gap: 14px;
    margin-top: 14px;
    padding-top: 12px;
    border-top: 1px solid #2a2a2a;
    flex-wrap: wrap;
}
.pub-legend-item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: 'Manrope', sans-serif;
    font-size: 12px;
    color: rgba(255,255,255,0.72);
}
.pub-legend-dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}

/* ── Tabelas ── */
.pub-table-wrap { overflow-x: auto; }
.pub-table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'Manrope', sans-serif;
    font-size: 13px;
}
.pub-table th {
    padding: 9px 12px;
    text-align: left;
    border-bottom: 1px solid #2a2a2a;
    color: rgba(255,255,255,0.50);
    font-size: 12px;
    font-weight: 500;
    white-space: nowrap;
}
.pub-table td {
    padding: 9px 12px;
    border-bottom: 1px solid #1f1f1f;
    color: #ffffff;
    white-space: nowrap;
}
.pub-table th.num, .pub-table td.num {
    text-align: right;
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 12px;
}
.pub-table tbody tr:hover td { background: rgba(255,255,255,0.025); }
.pub-table tr.total td {
    border-top: 1px solid #3a3a3a;
    border-bottom: none;
    font-weight: 700;
    background: rgba(0,129,64,0.07);
}

/* ── Badge etapa ── */
.pub-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    border-radius: 9999px;
    padding: 2px 9px;
    font-size: 11px;
    font-weight: 500;
    white-space: nowrap;
}
.pub-badge-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}
</style>
"""


def _html(content: str) -> None:
    if hasattr(st, "html"):
        st.html(_CSS + content)
    else:
        st.markdown(_CSS + content, unsafe_allow_html=True)


def _br(valor, decimais: int = 0, prefixo: str = "") -> str:
    fmt = f"{valor:,.{decimais}f}"
    fmt = fmt.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{prefixo}{fmt}"


def _badge_html(etapa: str) -> str:
    color = COLOR_MAP.get(etapa, "#888888")
    bg    = color + "22"
    bord  = color + "55"
    return (
        f'<span class="pub-badge" style="background:{bg};border:1px solid {bord};color:{color}">'
        f'<span class="pub-badge-dot" style="background:{color}"></span>{etapa}</span>'
    )


# ── Logo ──────────────────────────────────────────────────────────────────────

def _imagem_base64(caminho: str) -> str:
    with open(caminho, "rb") as f:
        return base64.b64encode(f.read()).decode()


def exibir_logo() -> None:
    existe_clara  = os.path.exists(LOGO_CLARA)
    existe_escura = os.path.exists(LOGO_ESCURA)
    if not existe_clara and not existe_escura:
        return

    caminho_claro  = LOGO_CLARA  if existe_clara  else LOGO_ESCURA
    caminho_escuro = LOGO_ESCURA if existe_escura else LOGO_CLARA

    clara_b64  = _imagem_base64(caminho_claro)
    escura_b64 = _imagem_base64(caminho_escuro)

    st.markdown(
        f"""
        <style>
            .logo-container {{ display:flex; justify-content:flex-start; margin-bottom:0.75rem; }}
            .logo-container img {{ width:min(220px,55vw); height:auto; }}
            .logo-dark {{ display:none; }}
            @media (prefers-color-scheme:dark) {{
                .logo-light {{ display:none; }}
                .logo-dark  {{ display:block; }}
            }}
        </style>
        <div class="logo-container">
            <img class="logo-light" src="data:image/png;base64,{clara_b64}">
            <img class="logo-dark"  src="data:image/png;base64,{escura_b64}">
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Tema ──────────────────────────────────────────────────────────────────────

def _tema() -> str:
    return "plotly_dark" if st.get_option("theme.base") == "dark" else "plotly_white"


def _layout(fig, altura: int = 500):
    fig.update_layout(
        height=altura,
        template=_tema(),
        margin=dict(l=20, r=60, t=60, b=20),
        font=dict(color="#ffffff"),
        legend=dict(font=dict(color="#ffffff")),
    )
    return fig


# ── Helper: agrupar descartando nulos ────────────────────────────────────────

def _agrupar(df: pd.DataFrame, coluna: str, top: int | None = None) -> pd.DataFrame:
    resumo = (
        df[coluna]
        .dropna()
        .loc[lambda s: s.astype(str).str.strip() != ""]
        .value_counts()
        .reset_index()
    )
    resumo.columns = [coluna, "Leads"]
    if top:
        resumo = resumo.head(top)
    return resumo


def _resolver_origem(df: pd.DataFrame) -> pd.Series:
    source = df["UtmSource"].astype(str).str.strip().copy()
    nulo   = source.isin(["", "None", "nan", "NaN"])

    forma = df.get("FormaCadastro", pd.Series([""] * len(df), index=df.index))
    forma = forma.fillna("").astype(str).str.lower()

    source.loc[nulo & forma.str.contains("meta",   na=False)] = "Meta"
    source.loc[nulo & forma.str.contains("google", na=False)] = "Google"
    source.loc[nulo & ~forma.str.contains("meta|google", na=False)] = "Não Informado"

    return source


# ── KPIs ──────────────────────────────────────────────────────────────────────

def kpis(df: pd.DataFrame) -> None:
    total = len(df)

    def _conta(etapa: str) -> int:
        if "Etapa_NF" not in df.columns:
            return 0
        return int(df["Etapa_NF"].eq(etapa).sum())

    aguardando  = _conta("Aguardando Atendimento")
    atendimento = _conta("Em Atendimento")
    visita      = _conta("Visita Agendada")
    negociacao  = _conta("Negociação")
    ganhas      = _conta("Venda Ganha")

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total de Leads",  _br(total))
    c2.metric("Aguardando",      _br(aguardando))
    c3.metric("Em Atendimento",  _br(atendimento))
    c4.metric("Visita Agendada", _br(visita))
    c5.metric("Negociação",      _br(negociacao))
    c6.metric("Venda Ganha",     _br(ganhas))


# ── Barras paginadas (design system pub-card) ─────────────────────────────────

def _barras_card(
    df_plot: pd.DataFrame,
    x: str,
    y: str,
    titulo: str,
    key: str,
    color_map: dict | None = None,
    fmt_func=None,
) -> None:
    if df_plot.empty:
        st.info(f"Sem dados para '{titulo}'.")
        return

    if fmt_func is None:
        fmt_func = lambda v: _br(v)

    df_plot = df_plot.sort_values(x, ascending=False).reset_index(drop=True)

    if key not in st.session_state:
        st.session_state[key] = 0

    n_total = len(df_plot)
    n_pages = max(1, -(-n_total // POR_PAGINA))
    page    = min(st.session_state[key], n_pages - 1)
    st.session_state[key] = page

    df_pag  = df_plot.iloc[page * POR_PAGINA:(page + 1) * POR_PAGINA]
    max_val = df_plot[x].max() or 1

    rows_html = ""
    for _, row in df_pag.iterrows():
        label  = str(row[y])
        val    = float(row[x])
        bar_w  = val / max_val * 100
        color  = (color_map or {}).get(label, _VERDE_BASE)
        lbl_tr = (label[:38] + "…") if len(label) > 38 else label
        rows_html += (
            f'<div class="pub-bar-row">'
            f'<div class="pub-bar-name" title="{label}">{lbl_tr}</div>'
            f'<div class="pub-bar-track" style="display:flex;overflow:hidden;border-radius:3px;">'
            f'<div style="width:{bar_w:.2f}%;height:100%;background:{color};border-radius:3px;"></div>'
            f'</div>'
            f'<div class="pub-bar-value">{fmt_func(val)}</div>'
            f'</div>'
        )

    _html(f"""
        <div class="pub-card">
            <div class="pub-card-title">{titulo}</div>
            <div class="pub-bar-list">{rows_html}</div>
        </div>
    """)

    if n_pages > 1:
        c1, c2, c3 = st.columns([1, 5, 1])
        with c1:
            if st.button("← Ant.", key=f"prev_{key}", disabled=page == 0):
                st.session_state[key] -= 1
                st.rerun()
        with c2:
            st.caption(f"Página {page + 1} de {n_pages}  ·  {n_total} itens")
        with c3:
            if st.button("Próx. →", key=f"next_{key}", disabled=page >= n_pages - 1):
                st.session_state[key] += 1
                st.rerun()


# ── Aba Funil ─────────────────────────────────────────────────────────────────

def grafico_funil(df: pd.DataFrame) -> None:
    if "Etapa_NF" not in df.columns:
        st.warning("Coluna Etapa_NF não encontrada.")
        return

    contagem = df["Etapa_NF"].value_counts().to_dict()
    funil_data = [
        {"Etapa_NF": e, "Leads": contagem.get(e, 0)}
        for e in ORDEM_FUNIL
        if contagem.get(e, 0) > 0
    ]

    if not funil_data:
        st.info("Sem dados de funil para o período selecionado.")
        return

    funil_df = pd.DataFrame(funil_data)
    fig = px.funnel(
        funil_df,
        x="Leads", y="Etapa_NF",
        title="Funil de Vendas",
        color="Etapa_NF",
        color_discrete_map=COLOR_MAP,
        template=_tema(),
    )
    fig.update_traces(
        texttemplate="%{value:,.0f}",
        textposition="outside",
        textfont=dict(size=13, color=_BRANCO, family="Manrope, sans-serif"),
    )
    fig.update_layout(showlegend=False)
    fig = _layout(fig, altura=440)
    st.plotly_chart(fig, use_container_width=True)


def cards_resultado(df: pd.DataFrame) -> None:
    if "Etapa_NF" not in df.columns:
        return

    total    = len(df)
    ganhas   = int(df["Etapa_NF"].eq("Venda Ganha").sum())
    perdidas = int(df["Etapa_NF"].eq("Venda Perdida").sum())
    p_ganhas  = f"{ganhas   / total:.1%}" if total else "0%"
    p_perdidas= f"{perdidas / total:.1%}" if total else "0%"

    c1, c2 = st.columns(2)
    c1.metric("Venda Ganha",   _br(ganhas),   f"{p_ganhas} do total",   delta_color="normal")
    c2.metric("Venda Perdida", _br(perdidas), f"{p_perdidas} do total", delta_color="inverse")


def card_acompanhamento(df: pd.DataFrame) -> None:
    if "Etapa_NF" not in df.columns:
        return

    total = len(df)
    qtd   = int(df["Etapa_NF"].eq("Acompanhamento").sum())
    perc  = f"{qtd / total:.1%}" if total else "0%"

    st.metric(
        label="Acompanhamento (remarketing)",
        value=_br(qtd),
        delta=f"{perc} do total",
        delta_color="off",
    )
    st.caption("Leads identificados como oportunidades futuras — fora do funil ativo.")


def grafico_onoff(df: pd.DataFrame) -> None:
    if "On_Off" not in df.columns:
        st.warning("Coluna On_Off não encontrada.")
        return

    resumo = _agrupar(df, "On_Off")
    if resumo.empty:
        return

    total = resumo["Leads"].sum()
    resumo["_pct"]  = (resumo["Leads"] / total * 100).round(1) if total else 0
    resumo["_text"] = resumo.apply(
        lambda r: f"{_br(r['Leads'])}<br>{r['_pct']:.1f}%" if r["_pct"] >= 5 else "",
        axis=1,
    )
    font_colors = [
        _font_color_para_fundo(COLOR_MAP.get(cat, "#888888"))
        for cat in resumo["On_Off"]
    ]

    fig = px.pie(
        resumo,
        names="On_Off", values="Leads",
        hole=0.58, title="Distribuição On / Off",
        color="On_Off", color_discrete_map=COLOR_MAP,
    )
    fig.update_traces(
        text=resumo["_text"].tolist(),
        textposition="inside",
        textinfo="text",
        insidetextfont=dict(family="JetBrains Mono, monospace", size=11, color=font_colors),
        hovertemplate="%{label}: %{value:,.0f} (%{percent})",
        domain=dict(x=[0, 0.62], y=[0, 1]),
    )
    fig.add_annotation(
        text=f"<b>{_br(total)}</b><br><span style='font-size:11px;color:rgba(255,255,255,0.5)'>total</span>",
        x=0.31, y=0.5,
        xanchor="center", yanchor="middle",
        showarrow=False,
        font=dict(family="JetBrains Mono, monospace", size=18, color="#ffffff"),
        align="center",
    )
    fig.update_layout(
        template=_tema(), height=320,
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(
            orientation="v", x=0.65, y=0.5,
            xanchor="left", yanchor="middle",
            font=dict(size=12, color="rgba(255,255,255,0.8)"),
        ),
        title=dict(font=dict(size=14, color="#ffffff")),
    )
    st.plotly_chart(fig, use_container_width=True)


def grafico_evolucao_mensal(df: pd.DataFrame) -> None:
    if "DataCadastro" not in df.columns:
        return

    serie = (
        df.dropna(subset=["DataCadastro"])
        .assign(Mes=lambda d: d["DataCadastro"].dt.to_period("M").dt.to_timestamp())
        .groupby("Mes")
        .size()
        .reset_index(name="Leads")
    )
    if serie.empty:
        return

    serie["_label"] = serie["Leads"].apply(_br)

    fig = px.bar(
        serie, x="Mes", y="Leads",
        text="_label",
        title="Evolução mensal de leads",
        color_discrete_sequence=[_VERDE_BASE],
    )
    fig.update_traces(
        textposition="outside",
        textfont=dict(color=_BRANCO, size=12, family="JetBrains Mono, monospace"),
        marker_line_width=0,
    )
    fig.update_xaxes(
        tickformat="%b %Y",
        dtick="M1",
        ticklabelmode="period",
    )
    fig = _layout(fig, altura=360)
    st.plotly_chart(fig, use_container_width=True)


# ── Aba Origem e Campanhas ────────────────────────────────────────────────────

def grafico_origem(df: pd.DataFrame) -> None:
    if "UtmSource" not in df.columns:
        st.warning("Coluna UtmSource não encontrada.")
        return
    df2 = df.copy()
    df2["UtmSource"] = _resolver_origem(df2)
    resumo = _agrupar(df2, "UtmSource", top=15)
    _barras_card(resumo, "Leads", "UtmSource", "Top origens de leads", "bar_origem")


def grafico_campanha(df: pd.DataFrame) -> None:
    if "UtmCampaign" not in df.columns:
        st.warning("Coluna UtmCampaign não encontrada.")
        return
    resumo = _agrupar(df, "UtmCampaign", top=15)
    _barras_card(resumo, "Leads", "UtmCampaign", "Top campanhas", "bar_campanha")


def matriz_origem_etapa(df: pd.DataFrame) -> None:
    if not {"UtmSource", "Etapa_NF"}.issubset(df.columns):
        return
    df2 = df.copy()
    df2["UtmSource"] = _resolver_origem(df2)
    df2 = df2.dropna(subset=["Etapa_NF"])
    if df2.empty:
        return
    st.subheader("Matriz origem × etapa")
    st.dataframe(
        pd.crosstab(df2["UtmSource"], df2["Etapa_NF"]),
        use_container_width=True,
    )


# ── Aba Cidades e Cadastro ────────────────────────────────────────────────────

def grafico_cidades(df: pd.DataFrame) -> None:
    if "Cidade" not in df.columns:
        st.warning("Coluna Cidade não encontrada.")
        return
    df2 = df.copy()
    df2["Cidade"] = df2["Cidade"].fillna("Não Informado").astype(str).str.strip()
    df2 = df2[df2["Cidade"] != ""]
    resumo = (
        df2.groupby("Cidade")
        .size()
        .reset_index(name="Leads")
        .sort_values("Leads", ascending=False)
        .head(20)
    )
    _barras_card(resumo, "Leads", "Cidade", "Top cidades", "bar_cidades")


def grafico_forma_cadastro(df: pd.DataFrame) -> None:
    if "FormaCadastro" not in df.columns:
        st.warning("Coluna FormaCadastro não encontrada.")
        return
    resumo = _agrupar(df, "FormaCadastro")
    _barras_card(resumo, "Leads", "FormaCadastro", "Leads por forma de cadastro", "bar_forma")


def matrizes_cidade_forma(df: pd.DataFrame) -> None:
    col_c, col_d = st.columns(2)
    if {"Cidade", "Etapa_NF"}.issubset(df.columns):
        df_v = df.dropna(subset=["Cidade", "Etapa_NF"])
        if not df_v.empty:
            m = pd.crosstab(df_v["Cidade"], df_v["Etapa_NF"])
            m["Total"] = m.sum(axis=1)
            col_c.subheader("Matriz cidade × etapa")
            col_c.dataframe(m.sort_values("Total", ascending=False).head(30), use_container_width=True)
    if {"FormaCadastro", "Etapa_NF"}.issubset(df.columns):
        df_v = df.dropna(subset=["FormaCadastro", "Etapa_NF"])
        if not df_v.empty:
            m = pd.crosstab(df_v["FormaCadastro"], df_v["Etapa_NF"])
            m["Total"] = m.sum(axis=1)
            col_d.subheader("Matriz forma de cadastro × etapa")
            col_d.dataframe(m.sort_values("Total", ascending=False), use_container_width=True)


# ── Aba Operação ──────────────────────────────────────────────────────────────

def grafico_produto(df: pd.DataFrame) -> None:
    if not {"Produto", "Cidade"}.issubset(df.columns):
        st.warning("Colunas Produto e/ou Cidade não encontradas.")
        return

    df2 = df.copy()
    df2["Produto"] = df2["Produto"].fillna("Não Informado").astype(str).str.strip()
    df2["Cidade"]  = df2["Cidade"].fillna("Não Informado").astype(str).str.strip()
    df2 = df2[(df2["Produto"] != "") & (df2["Cidade"] != "")]

    resumo = (
        df2.groupby(["Produto", "Cidade"])
        .size()
        .reset_index(name="Leads")
        .sort_values("Leads", ascending=False)
        .head(20)
    )
    resumo["Produto — Cidade"] = resumo["Produto"] + "  ·  " + resumo["Cidade"]
    _barras_card(resumo, "Leads", "Produto — Cidade", "Leads por produto e cidade", "bar_produto")


def grafico_responsavel(df: pd.DataFrame) -> None:
    if not {"Responsavel", "Codigo"}.issubset(df.columns):
        st.warning("Colunas Responsavel e/ou Codigo não encontradas.")
        return

    df_valido = df.dropna(subset=["Responsavel"])
    df_valido = df_valido[df_valido["Responsavel"].astype(str).str.strip() != ""]

    if df_valido.empty:
        st.info("Sem dados de responsável para o período.")
        return

    agg: dict = {"Leads": ("Codigo", "count")}
    if "TempoTotal" in df_valido.columns:
        agg["Tempo Médio (dias)"] = ("TempoTotal", "mean")

    resumo = (
        df_valido.groupby("Responsavel")
        .agg(**agg)
        .reset_index()
        .sort_values("Leads", ascending=False)
        .head(20)
    )
    if "Tempo Médio (dias)" in resumo.columns:
        resumo["Tempo Médio (dias)"] = resumo["Tempo Médio (dias)"].round(1)

    _barras_card(resumo, "Leads", "Responsavel", "Leads por responsável", "bar_responsavel")

    if "Tempo Médio (dias)" in resumo.columns:
        st.subheader("Resumo por responsável")
        st.dataframe(resumo, hide_index=True, use_container_width=True)


# ── Aba Base Analítica ────────────────────────────────────────────────────────

def tabela_base(df: pd.DataFrame) -> None:
    colunas = [
        "Codigo", "Nome", "Produto", "Cidade", "DataCadastro",
        "FormaCadastro", "UtmCampaign", "UtmMedium", "UtmSource",
        "Etapa", "Status", "Etapa_NF", "On_Off", "Responsavel", "TempoTotal",
    ]
    df_exibir = df[[c for c in colunas if c in df.columns]].copy()

    csv = df_exibir.to_csv(index=False, sep=";", encoding="utf-8-sig")
    st.download_button(
        "⬇ Baixar base filtrada (CSV)",
        data=csv,
        file_name="base_crm_filtrada.csv",
        mime="text/csv",
    )

    header_cols = [c for c in colunas if c in df_exibir.columns]
    num_cols = {"Codigo", "TempoTotal"}

    header_html = "".join(
        f"<th class='num'>{c}</th>" if c in num_cols else f"<th>{c}</th>"
        for c in header_cols
    )

    def _fmt_cell(col, val):
        if pd.isna(val):
            return "—"
        if col == "Etapa_NF":
            return _badge_html(str(val))
        if col == "DataCadastro":
            try:
                return str(val)[:10]
            except Exception:
                return str(val)
        if col in num_cols:
            try:
                return _br(float(val))
            except Exception:
                return str(val)
        return str(val)

    rows_html = ""
    for _, row in df_exibir.head(500).iterrows():
        cells = "".join(
            f"<td class='num'>{_fmt_cell(c, row[c])}</td>" if c in num_cols
            else f"<td>{_fmt_cell(c, row[c])}</td>"
            for c in header_cols
        )
        rows_html += f"<tr>{cells}</tr>"

    _html(f"""
        <div class="pub-card">
            <div class="pub-table-wrap">
                <table class="pub-table">
                    <thead><tr>{header_html}</tr></thead>
                    <tbody>{rows_html}</tbody>
                </table>
            </div>
        </div>
    """)
