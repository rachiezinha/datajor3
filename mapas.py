"""
mapas.py  — DataJor v1.3
Tres modos de mapa interativo via Plotly:
  1. brasil  → choropleth estados brasileiros
  2. mundo   → choropleth mundial por pais
  3. bubble  → pontos por latitude/longitude
"""

import re, json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from urllib.request import urlopen

# ── Tabelas de referencia ──────────────────────────────────────────────────
_UF_SIGLAS = {
    "AC","AL","AP","AM","BA","CE","DF","ES","GO","MA","MT","MS",
    "MG","PA","PB","PR","PE","PI","RJ","RN","RS","RO","RR","SC",
    "SP","SE","TO"
}

_UF_NOMES = {
    "acre":"AC","alagoas":"AL","amapa":"AP","amapa":"AP","amazonas":"AM",
    "bahia":"BA","ceara":"CE","distrito federal":"DF","espirito santo":"ES",
    "goias":"GO","maranhao":"MA","mato grosso":"MT","mato grosso do sul":"MS",
    "minas gerais":"MG","para":"PA","paraiba":"PB","parana":"PR","pernambuco":"PE",
    "piaui":"PI","rio de janeiro":"RJ","rio grande do norte":"RN",
    "rio grande do sul":"RS","rondonia":"RO","roraima":"RR",
    "santa catarina":"SC","sao paulo":"SP","sergipe":"SE","tocantins":"TO"
}

_ISO3 = {
    "AFG","ALB","DZA","AND","AGO","ARG","ARM","AUS","AUT","AZE","BHS","BHR",
    "BGD","BLR","BEL","BLZ","BEN","BTN","BOL","BIH","BWA","BRA","BRN","BGR",
    "BFA","BDI","CPV","KHM","CMR","CAN","CAF","TCD","CHL","CHN","COL","COD",
    "COG","CRI","CIV","HRV","CUB","CYP","CZE","DNK","DJI","DOM","ECU","EGY",
    "SLV","GNQ","ERI","EST","ETH","FJI","FIN","FRA","GAB","GMB","GEO","DEU",
    "GHA","GRC","GTM","GIN","GUY","HTI","HND","HUN","ISL","IND","IDN","IRN",
    "IRQ","IRL","ISR","ITA","JAM","JPN","JOR","KAZ","KEN","PRK","KOR","KWT",
    "KGZ","LAO","LVA","LBN","LSO","LBR","LBY","LTU","LUX","MDG","MWI","MYS",
    "MDV","MLI","MLT","MRT","MUS","MEX","MDA","MNG","MNE","MAR","MOZ","MMR",
    "NAM","NPL","NLD","NZL","NIC","NER","NGA","MKD","NOR","OMN","PAK","PAN",
    "PNG","PRY","PER","PHL","POL","PRT","QAT","ROU","RUS","RWA","SAU","SEN",
    "SRB","SLE","SGP","SVK","SVN","SOM","ZAF","SSD","ESP","LKA","SDN","SUR",
    "SWE","CHE","SYR","TJK","TZA","THA","TLS","TGO","TTO","TUN","TUR","TKM",
    "UGA","UKR","ARE","GBR","USA","URY","UZB","VEN","VNM","YEM","ZMB","ZWE"
}

# ── Deteccao automatica ────────────────────────────────────────────────────
def detectar_modo_mapa(df):
    res = {"modo":None,"col_geo":None,"col_lat":None,"col_lon":None,
           "cols_metrica":df.select_dtypes(include="number").columns.tolist(),
           "confianca":"baixa"}
    cl = {c: c.lower() for c in df.columns}
    lat = lon = None
    for c, lo in cl.items():
        if re.search(r"\blat(itude)?\b", lo) and lat is None: lat = c
        if re.search(r"\blon(gitude|g)?\b", lo) and lon is None: lon = c
    if lat and lon:
        res.update({"modo":"bubble","col_lat":lat,"col_lon":lon,"confianca":"alta"}); return res
    n = len(df)
    for col in df.columns:
        am = df[col].dropna().astype(str).str.upper().str.strip()
        if len(am) == 0: continue
        h = am.isin(_UF_SIGLAS).mean()
        if h >= 0.7:
            res.update({"modo":"brasil","col_geo":col,"confianca":"alta" if h>=.9 else "media"}); return res
    for col in df.columns:
        am = df[col].dropna().astype(str).str.lower().str.strip()
        if am.isin(_UF_NOMES).mean() >= 0.5:
            res.update({"modo":"brasil","col_geo":col,"confianca":"media"}); return res
    for col in df.columns:
        am = df[col].dropna().astype(str).str.upper().str.strip()
        if am.isin(_ISO3).mean() >= 0.6:
            res.update({"modo":"mundo","col_geo":col,"confianca":"alta"}); return res
    return res

# ── GeoJSON cache ──────────────────────────────────────────────────────────
_gj_brasil = None
_gj_mundo  = None

def _geojson_brasil():
    global _gj_brasil
    if _gj_brasil is None:
        try:
            url = ("https://raw.githubusercontent.com/codeforamerica/"
                   "click_that_hood/master/public/data/brazil-states.geojson")
            with urlopen(url, timeout=12) as r:
                _gj_brasil = json.loads(r.read())
        except Exception:
            _gj_brasil = {}
    return _gj_brasil

# ── Normaliza UF ───────────────────────────────────────────────────────────
def _norm_uf(s):
    def _c(v):
        u = str(v).strip().upper()
        if u in _UF_SIGLAS: return u
        return _UF_NOMES.get(str(v).strip().lower(), u[:2])
    return s.apply(_c)

# ── Figura vazia ───────────────────────────────────────────────────────────
def _vazia(msg):
    fig = go.Figure()
    fig.add_annotation(text=msg, xref="paper", yref="paper",
                        x=.5, y=.5, showarrow=False, font=dict(size=13,color="#666"))
    fig.update_layout(template="plotly_white"); return fig

# ── Gerar mapa ─────────────────────────────────────────────────────────────
def gerar_mapa(df, modo, col_geo=None, col_lat=None, col_lon=None,
               col_metrica=None, agregacao="soma", titulo="",
               escala_cores="Blues", top_n=None):

    if df.empty: return _vazia("Nenhum dado disponivel.")

    # ── BUBBLE ──────────────────────────────────────────────────────────
    if modo == "bubble":
        if not col_lat or not col_lon: return _vazia("Colunas lat/lon nao encontradas.")
        d = df.copy()
        d[col_lat] = pd.to_numeric(d[col_lat], errors="coerce")
        d[col_lon] = pd.to_numeric(d[col_lon], errors="coerce")
        d = d.dropna(subset=[col_lat, col_lon])
        hd = [c for c in d.columns if c not in [col_lat,col_lon]][:5]
        kw = dict(lat=col_lat, lon=col_lon, hover_data=hd, zoom=3,
                   title=titulo or "Mapa de pontos", map_style="carto-positron")
        if col_metrica and col_metrica in d.columns:
            d[col_metrica] = pd.to_numeric(d[col_metrica], errors="coerce")
            kw.update(size=col_metrica, color=col_metrica, color_continuous_scale=escala_cores)
        fig = px.scatter_map(d, **kw)
        fig.update_layout(margin=dict(l=0,r=0,t=40,b=0)); return fig

    # ── Agrega ──────────────────────────────────────────────────────────
    if not col_geo: return _vazia("Coluna geografica nao definida.")
    if col_metrica and col_metrica in df.columns:
        op = {"soma":"sum","media":"mean","min":"min","max":"max","contagem":"count"}.get(agregacao,"sum")
        da = df.groupby(col_geo)[col_metrica].agg(op).reset_index().rename(columns={col_metrica:"valor"})
        da["valor"] = da["valor"].round(2)
    else:
        da = df.groupby(col_geo).size().reset_index(name="valor")
    if top_n: da = da.nlargest(top_n, "valor")
    label = f"{col_metrica} ({agregacao})" if col_metrica else "contagem"

    # ── BRASIL ──────────────────────────────────────────────────────────
    if modo == "brasil":
        da[col_geo] = _norm_uf(da[col_geo])
        gj = _geojson_brasil()
        if gj and gj.get("features"):
            props0 = gj["features"][0]["properties"]
            sk = next((k for k in props0 if "sigla" in k.lower()), None)
            nk = next((k for k in props0 if "nome" in k.lower() or "name" in k.lower()), None)
            gk = sk or nk or list(props0.keys())[0]
            for feat in gj["features"]:
                p = feat["properties"]
                v = str(p.get(gk,"")).strip().upper()
                p["_uf"] = v if v in _UF_SIGLAS else _UF_NOMES.get(str(p.get(gk,"")).strip().lower(), v[:2])
            fig = px.choropleth(da, geojson=gj, locations=col_geo,
                                 featureidkey="properties._uf", color="valor",
                                 hover_name=col_geo, color_continuous_scale=escala_cores,
                                 title=titulo or f"{label} por Estado")
        else:
            fig = px.choropleth(da, locations=col_geo, locationmode="geojson-id",
                                 color="valor", hover_name=col_geo,
                                 color_continuous_scale=escala_cores, scope="south america",
                                 title=titulo or f"{label} por Estado")
        fig.update_geos(fitbounds="locations", visible=False)
        fig.update_layout(margin=dict(l=0,r=0,t=40,b=0),
                           coloraxis_colorbar=dict(title=label)); return fig

    # ── MUNDO ────────────────────────────────────────────────────────────
    if modo == "mundo":
        am = da[col_geo].dropna().astype(str).str.upper()
        if am.isin(_ISO3).mean() >= 0.5:
            da["_loc"] = da[col_geo].str.upper().str.strip(); lm = "ISO-3"
        else:
            da["_loc"] = da[col_geo].astype(str).str.strip(); lm = "country names"
        fig = px.choropleth(da, locations="_loc", locationmode=lm,
                             color="valor", hover_name=col_geo,
                             color_continuous_scale=escala_cores,
                             title=titulo or f"{label} por Pais")
        fig.update_layout(margin=dict(l=0,r=0,t=40,b=0),
                           coloraxis_colorbar=dict(title=label),
                           geo=dict(showframe=False, showcoastlines=True)); return fig

    return _vazia(f"Modo '{modo}' nao reconhecido.")
