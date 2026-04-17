import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

PALETA = px.colors.qualitative.Set2

# ── Classificacao automatica ──────────────────────────────────────────────
def classificar_colunas(df):
    res = {"numerica":[], "categorica":[], "data":[], "id":[]}
    n = len(df)
    for col in df.columns:
        s = df[col].dropna()
        if s.empty: continue
        if pd.api.types.is_datetime64_any_dtype(s):
            res["data"].append(col); continue
        if s.dtype == object:
            try:
                pd.to_datetime(s.iloc[:50], infer_datetime_format=True)
                if s.nunique() > 3: res["data"].append(col); continue
            except Exception: pass
        if pd.api.types.is_numeric_dtype(s):
            nu = s.nunique()
            if nu <= 20 and nu/n < 0.05: res["categorica"].append(col)
            else: res["numerica"].append(col)
            continue
        nu = s.nunique(); r = nu/n if n else 1
        if r > 0.8 and nu > 50: res["id"].append(col)
        else: res["categorica"].append(col)
    return res

# ── Sugestoes automaticas ─────────────────────────────────────────────────
def sugerir_graficos(df, tipos):
    sugs = []
    cats, nums, datas = tipos["categorica"], tipos["numerica"], tipos["data"]
    for cat in cats[:2]:
        for num in nums[:2]:
            top = min(10, df[cat].nunique())
            sugs.append({"emoji":"🏆","label":f"Top {top} de '{cat}' por '{num}' (soma)",
                          "tipo":"barras","dimensao":cat,"metrica":num,"agregacao":"soma","top_n":top})
            if len(sugs) >= 2: break
        if len(sugs) >= 2: break
    for num in nums[:2]:
        sugs.append({"emoji":"📊","label":f"Distribuicao de '{num}'",
                      "tipo":"histograma","dimensao":None,"metrica":num,"agregacao":None,"top_n":None})
    for data in datas[:1]:
        for num in nums[:1]:
            sugs.append({"emoji":"📈","label":f"Evolucao de '{num}' por '{data}'",
                          "tipo":"linha","dimensao":data,"metrica":num,"agregacao":"soma","top_n":None})
    for cat in cats[:1]:
        sugs.append({"emoji":"🔢","label":f"Contagem por '{cat}'",
                      "tipo":"barras","dimensao":cat,"metrica":None,"agregacao":"contagem","top_n":15})
    for cat in cats:
        if df[cat].nunique() <= 8:
            for num in nums[:1]:
                sugs.append({"emoji":"🥧","label":f"Proporcao de '{cat}' por '{num}'",
                              "tipo":"pizza","dimensao":cat,"metrica":num,"agregacao":"soma","top_n":None})
            break
    if len(nums) >= 2:
        sugs.append({"emoji":"🔵","label":f"Relacao entre '{nums[0]}' e '{nums[1]}'",
                      "tipo":"dispersao","dimensao":nums[0],"metrica":nums[1],"agregacao":None,"top_n":None})
    return sugs[:6]

# ── Filtros ───────────────────────────────────────────────────────────────
def aplicar_filtros(df, filtros):
    df = df.copy()
    for col, val in filtros.items():
        if col not in df.columns: continue
        if isinstance(val, list):
            if val: df = df[df[col].isin(val)]
        elif isinstance(val, tuple) and len(val)==2:
            df = df[df[col].between(val[0], val[1])]
    return df.reset_index(drop=True)

# ── Agregacao ─────────────────────────────────────────────────────────────
def agregar_dados(df, dim, met, agr="soma", top_n=None, ordem="decrescente"):
    if met is None or agr=="contagem":
        da = df.groupby(dim).size().reset_index(name="contagem"); cy = "contagem"
    else:
        op = {"soma":"sum","media":"mean","min":"min","max":"max"}.get(agr,"sum")
        da = df.groupby(dim)[met].agg(op).reset_index(); da[met]=da[met].round(2); cy=met
    da = da.sort_values(cy, ascending=(ordem=="crescente"))
    if top_n:
        da = da.tail(top_n) if ordem=="crescente" else da.head(top_n)
    return da

# ── Figura vazia ──────────────────────────────────────────────────────────
def _vazia(msg):
    fig = go.Figure()
    fig.add_annotation(text=msg, xref="paper", yref="paper", x=.5, y=.5,
                        showarrow=False, font=dict(size=14,color="#666"))
    fig.update_layout(template="plotly_white")
    return fig

# ── Geracao de graficos ───────────────────────────────────────────────────
def gerar_grafico(df, tipo, dimensao=None, metrica=None, agregacao="soma",
                  top_n=None, ordem="decrescente", titulo="",
                  cor_extra=None, formato_num="inteiro", nbins=20):
    T = "plotly_white"
    if tipo == "histograma":
        if not metrica: return _vazia("Selecione uma coluna numerica.")
        fig = px.histogram(df, x=metrica, nbins=nbins, color=cor_extra,
                            title=titulo or f"Distribuicao de {metrica}",
                            template=T, color_discrete_sequence=PALETA)
        fig.update_layout(bargap=.05); return fig
    if tipo == "dispersao":
        if not dimensao or not metrica: return _vazia("Selecione dois eixos numericos.")
        fig = px.scatter(df, x=dimensao, y=metrica, color=cor_extra,
                          title=titulo or f"{dimensao} x {metrica}",
                          template=T, color_discrete_sequence=PALETA,
                          hover_data=df.columns.tolist())
        fig.update_traces(marker=dict(opacity=.7,size=7)); return fig
    if tipo == "correlacao":
        dn = df.select_dtypes(include="number")
        if dn.shape[1] < 2: return _vazia("Insuficientes colunas numericas.")
        return px.imshow(dn.corr().round(2), text_auto=True,
                          color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                          title=titulo or "Correlacao", template=T)
    if not dimensao: return _vazia("Selecione uma dimensao.")
    da   = agregar_dados(df, dimensao, metrica, agregacao, top_n, ordem)
    cy   = metrica if (metrica and agregacao!="contagem") else "contagem"
    laby = f"{cy} ({agregacao})" if metrica else "contagem"
    if da.empty: return _vazia("Nenhum dado apos agregacao.")
    if tipo == "barras":
        fig = px.bar(da, x=dimensao, y=cy, title=titulo or f"{laby} por {dimensao}",
                      template=T, color_discrete_sequence=PALETA, text=cy)
        fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside",
                           hovertemplate=f"<b>%{{x}}</b><br>{laby}: %{{y:,.2f}}<extra></extra>")
        return fig
    if tipo == "linha":
        fig = px.line(da, x=dimensao, y=cy, title=titulo or f"{laby} — {dimensao}",
                       template=T, color_discrete_sequence=PALETA, markers=True)
        return fig
    if tipo == "pizza":
        fig = px.pie(da, names=dimensao, values=cy,
                      title=titulo or f"Proporcao {dimensao}",
                      template=T, color_discrete_sequence=PALETA, hole=.3)
        fig.update_traces(textposition="inside", textinfo="percent+label"); return fig
    return _vazia(f"Tipo '{tipo}' nao reconhecido.")

# ── Legados ───────────────────────────────────────────────────────────────
def grafico_barras(df,cx,cy,titulo="",ori="v",cor=None):
    return px.bar(df,x=cx if ori=="v" else cy,y=cy if ori=="v" else cx,
                   color=cor,title=titulo,orientation=ori,
                   color_discrete_sequence=PALETA,template="plotly_white")
def grafico_linha(df,cx,cy,titulo="",cor=None):
    if isinstance(cy,list):
        dl=df.melt(id_vars=[cx],value_vars=cy,var_name="Serie",value_name="Valor")
        return px.line(dl,x=cx,y="Valor",color="Serie",title=titulo,
                        template="plotly_white",color_discrete_sequence=PALETA)
    return px.line(df,x=cx,y=cy,color=cor,title=titulo,markers=True,
                    template="plotly_white",color_discrete_sequence=PALETA)
def histograma(df,col,titulo="",nbins=20,cor=None):
    return px.histogram(df,x=col,color=cor,nbins=nbins,title=titulo,
                         template="plotly_white",color_discrete_sequence=PALETA)
def mapa_calor_correlacao(df,titulo="Correlacao"):
    dn=df.select_dtypes(include="number")
    if dn.shape[1]<2: return _vazia("Insuficientes colunas numericas.")
    return px.imshow(dn.corr().round(2),text_auto=True,color_continuous_scale="RdBu_r",
                      zmin=-1,zmax=1,title=titulo,template="plotly_white")
