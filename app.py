"""
app.py  DataJor v1.3
streamlit run app.py
"""
import io
import pandas as pd
import streamlit as st

from carregamento import carregar_arquivo, resumo_basico
from tratamento   import (padronizar_colunas, remover_duplicatas, tratar_nulos,
                           converter_tipo, remover_colunas, filtrar_por_coluna,
                           filtrar_por_intervalo, perfil_colunas)
from visualizacao import (classificar_colunas, sugerir_graficos,
                           aplicar_filtros, agregar_dados, gerar_grafico)
from mapas        import detectar_modo_mapa, gerar_mapa

st.set_page_config(page_title="DataJor", page_icon="\U0001f4f0",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown("""<style>
.hdr{background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460);color:white;
  padding:1.8rem 2.2rem;border-radius:12px;margin-bottom:1.4rem}
.hdr h1{margin:0;font-size:1.9rem;font-weight:800}
.hdr p{margin:.35rem 0 0;opacity:.72;font-size:.9rem}
.kpi{background:#f8f9fa;border:1px solid #e9ecef;border-radius:10px;
  padding:.9rem 1.1rem;text-align:center}
.kv{font-size:1.9rem;font-weight:700;color:#0f3460}
.kl{font-size:.75rem;color:#6c757d;text-transform:uppercase;letter-spacing:.5px}
.sec{font-size:1.05rem;font-weight:700;color:#1a1a2e;
  border-left:4px solid #0f3460;padding-left:.7rem;margin:1.4rem 0 .9rem}
.tip{background:#e8f4f8;border-left:3px solid #0f3460;padding:.7rem .95rem;
  border-radius:0 8px 8px 0;font-size:.85rem;color:#1a1a2e;margin:.4rem 0 .9rem}
</style>""", unsafe_allow_html=True)

st.markdown('''<div class="hdr"><h1>\U0001f4f0 DataJor</h1>
<p>Tratamento, analise e visualizacao de dados para jornalismo</p></div>''',
unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## Navegacao")
    pag = st.radio("", ["\U0001f4c2 Upload","\U0001f50d Dados","\U0001f9f9 Tratamento",
                         "\U0001f4ca Graficos","\U0001f5fa Mapas","\U0001f4be Exportar"],
                   label_visibility="collapsed")
    st.markdown("---")
    st.caption("DataJor v1.3")

for k in ["df_orig","df","sug"]:
    if k not in st.session_state: st.session_state[k] = None

def kpi(col, lbl, val):
    col.markdown(f'''<div class="kpi"><div class="kv">{val}</div>
<div class="kl">{lbl}</div></div>''', unsafe_allow_html=True)

def sec(t):  st.markdown(f'<div class="sec">{t}</div>', unsafe_allow_html=True)
def tip(t):  st.markdown(f'<div class="tip">{t}</div>', unsafe_allow_html=True)

def filtros_ui(df, tipos, px="f"):
    fil = {}
    cands = (tipos["categorica"]+tipos["numerica"]+tipos["data"])[:5]
    if not cands: return fil
    cs = st.columns(min(len(cands),3))
    for i,col in enumerate(cands):
        with cs[i%3]:
            if col in tipos["categorica"]:
                u = sorted(df[col].dropna().unique().tolist())
                if len(u) <= 30:
                    fil[col] = st.multiselect(f"{col}:", u, default=u, key=f"{px}_{col}")
            elif col in tipos["numerica"]:
                mn,mx = float(df[col].min()), float(df[col].max())
                if mn < mx:
                    fil[col] = st.slider(f"{col}:", mn, mx, (mn,mx), key=f"{px}_{col}")
            elif col in tipos["data"]:
                try:
                    s = pd.to_datetime(df[col], errors="coerce")
                    sel = st.date_input(f"{col}:", (s.min().date(),s.max().date()), key=f"{px}_{col}")
                    if isinstance(sel,tuple) and len(sel)==2: fil[col]=sel
                except Exception: pass
    return fil

# ── UPLOAD ─────────────────────────────────────────────────────────────────
if pag == "\U0001f4c2 Upload":
    sec("Carregar arquivo")
    tip("\U0001f4a1 Formatos aceitos: CSV e Excel (.xlsx / .xls)")
    arq = st.file_uploader("Selecione", type=["csv","xlsx","xls"])
    if arq:
        with st.spinner("Lendo..."): df, err = carregar_arquivo(arq)
        if err: st.error(err)
        else:
            st.session_state.update({"df_orig":df,"df":df.copy(),"sug":None})
            r = resumo_basico(df)
            st.success(f"Arquivo **{arq.name}** carregado!")
            c1,c2,c3,c4 = st.columns(4)
            kpi(c1,"Linhas",r["linhas"]); kpi(c2,"Colunas",r["colunas"])
            kpi(c3,"Nulos",r["nulos_totais"]); kpi(c4,"Completude",f"{r['completude_pct']}%")
            st.dataframe(df.head(), use_container_width=True)
    elif st.session_state["df_orig"] is not None:
        st.info("Arquivo ja carregado. Navegue pelo menu.")
    else:
        st.info("Envie um arquivo CSV ou Excel para comecar.")

# ── DADOS ──────────────────────────────────────────────────────────────────
elif pag == "\U0001f50d Dados":
    if st.session_state["df"] is None: st.warning("Carregue um arquivo primeiro."); st.stop()
    df = st.session_state["df"]
    sec("Visao geral")
    r = resumo_basico(df)
    c1,c2,c3,c4 = st.columns(4)
    kpi(c1,"Linhas",r["linhas"]); kpi(c2,"Colunas",r["colunas"])
    kpi(c3,"Nulos",r["nulos_totais"]); kpi(c4,"Completude",f"{r['completude_pct']}%")
    st.markdown("---")
    st.dataframe(df, use_container_width=True, height=380)
    tipos = classificar_colunas(df)
    sec("Classificacao automatica de colunas")
    tip("O DataJor classificou cada coluna automaticamente para sugerir graficos e filtros.")
    rows = [{"Coluna":c,"Tipo":t} for t,cols in tipos.items() for c in cols]
    if rows: st.dataframe(pd.DataFrame(rows), use_container_width=True)
    sec("Perfil estatistico")
    st.dataframe(perfil_colunas(df), use_container_width=True)

# ── TRATAMENTO ─────────────────────────────────────────────────────────────
elif pag == "\U0001f9f9 Tratamento":
    if st.session_state["df"] is None: st.warning("Carregue um arquivo primeiro."); st.stop()
    df = st.session_state["df"]
    sec("Limpeza e transformacao")
    r = resumo_basico(df)
    c1,c2,c3 = st.columns(3)
    c1.metric("Linhas",r["linhas"]); c2.metric("Colunas",r["colunas"]); c3.metric("Nulos",r["nulos_totais"])
    st.markdown("---")

    st.markdown("#### 1 Padronizar nomes de colunas")
    tip("Minusculas, sem acentos, underline no lugar de espacos.")
    if st.button("Padronizar"):
        df=padronizar_colunas(df); st.session_state["df"]=df
        st.success("Colunas: "+str(list(df.columns)))

    st.markdown("#### 2 Remover duplicatas")
    if st.button("Remover duplicatas"):
        df,n=remover_duplicatas(df); st.session_state["df"]=df; st.success(f"{n} linha(s) removida(s).")

    st.markdown("#### 3 Tratar nulos")
    a,b = st.columns(2)
    with a:
        est=st.selectbox("Estrategia:",["remover_linhas","preencher_zero","preencher_media",
                                         "preencher_moda","preencher_fixo"],
            format_func=lambda x:{"remover_linhas":"Remover linhas","preencher_zero":"Zero",
                "preencher_media":"Media","preencher_moda":"Mais frequente","preencher_fixo":"Fixo"}[x])
    with b:
        cn=st.multiselect("Colunas (vazio=todas):",df.columns.tolist())
        vf=st.text_input("Valor fixo:","Nao informado") if est=="preencher_fixo" else None
    if st.button("Tratar nulos"):
        df,n=tratar_nulos(df,est,vf,cn or None); st.session_state["df"]=df
        st.success(f"{n} nulo(s) tratado(s).")

    st.markdown("#### 4 Converter tipo")
    a,b=st.columns(2)
    with a: cc=st.selectbox("Coluna:",df.columns.tolist(),key="kc")
    with b: td=st.selectbox("Para:",["texto","inteiro","decimal","data","logico"],
        format_func=lambda x:{"texto":"Texto","inteiro":"Inteiro","decimal":"Decimal",
                               "data":"Data","logico":"Logico"}[x])
    if st.button("Converter"):
        df,err=converter_tipo(df,cc,td)
        if err: st.error(err)
        else: st.session_state["df"]=df; st.success(f"{cc} convertida.")

    st.markdown("#### 5 Remover colunas")
    cr=st.multiselect("Selecione:",df.columns.tolist())
    if st.button("Remover") and cr:
        df=remover_colunas(df,cr); st.session_state["df"]=df; st.success(f"{len(cr)} removida(s).")

    st.markdown("#### 6 Filtrar")
    a,b=st.columns(2)
    with a: cf=st.selectbox("Coluna:",df.columns.tolist(),key="kf")
    if pd.api.types.is_numeric_dtype(df[cf]):
        mn,mx=float(df[cf].min()),float(df[cf].max())
        with b: iv=st.slider("Intervalo:",mn,mx,(mn,mx))
        if st.button("Filtrar numerico"):
            df=filtrar_por_intervalo(df,cf,iv[0],iv[1]); st.session_state["df"]=df
            st.success(f"{len(df)} linhas.")
    else:
        u=df[cf].dropna().unique().tolist()
        with b: vs=st.multiselect("Valores:",u,default=u[:5] if len(u)>5 else u)
        if st.button("Filtrar categorico") and vs:
            df=filtrar_por_coluna(df,cf,vs); st.session_state["df"]=df; st.success(f"{len(df)} linhas.")

    st.markdown("---")
    if st.button("Resetar para original"):
        st.session_state["df"]=st.session_state["df_orig"].copy(); st.success("Resetado.")
    st.dataframe(st.session_state["df"], use_container_width=True, height=280)

# ── GRAFICOS ───────────────────────────────────────────────────────────────
elif pag == "\U0001f4ca Graficos":
    if st.session_state["df"] is None: st.warning("Carregue um arquivo primeiro."); st.stop()
    df = st.session_state["df"]
    sec("Explorador de graficos")
    tipos = classificar_colunas(df)
    nums=tipos["numerica"]; cats=tipos["categorica"]; datas=tipos["data"]; all_=df.columns.tolist()

    modo = st.radio("Modo:",["Simples (sugestoes automaticas)","Avancado (controle manual)"],horizontal=True)
    st.markdown("---")

    if "Simples" in modo:
        sugs = sugerir_graficos(df, tipos)
        if not sugs: st.info("Nenhuma sugestao. Use o modo Avancado."); st.stop()
        tip("Clique em uma sugestao para gerar o grafico.")
        cols = st.columns(3)
        for i,s in enumerate(sugs):
            with cols[i%3]:
                if st.button(f"{s['emoji']} {s['label']}", key=f"s{i}", use_container_width=True):
                    st.session_state["sug"]=s
        sa = st.session_state["sug"]
        if sa:
            st.markdown("---")
            fil = filtros_ui(df, tipos, "sg")
            df2 = aplicar_filtros(df, fil)
            tit = st.text_input("Titulo:", sa["label"], key="tsg")
            fig = gerar_grafico(df2, sa["tipo"], sa["dimensao"], sa["metrica"],
                                 sa.get("agregacao","soma"), sa.get("top_n"), "decrescente", tit)
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"{len(df2):,} linhas")
    else:
        tg = st.selectbox("Tipo:", ["Barras","Linha","Pizza","Histograma","Dispersao","Correlacao"])
        c1,c2,c3 = st.columns(3)
        dim=met=cor=None; agr="soma"; tn=None; ord_="decrescente"; nb=20
        if tg=="Histograma":
            with c1: met=st.selectbox("Coluna:",nums or all_)
            with c2: nb=st.slider("Barras:",5,100,20)
            with c3:
                op=st.selectbox("Colorir:",["--"]+cats); cor=None if op=="--" else op
        elif tg=="Dispersao":
            with c1: dim=st.selectbox("Eixo X:",nums or all_)
            with c2: met=st.selectbox("Eixo Y:",[c for c in (nums or all_) if c!=dim] or all_)
            with c3: op=st.selectbox("Colorir:",["--"]+cats); cor=None if op=="--" else op
        elif tg=="Correlacao": pass
        else:
            with c1: dim=st.selectbox("Dimensao X:",(cats+datas) or all_)
            with c2:
                ms=st.selectbox("Metrica Y:",["contagem"]+nums)
                met=None if ms=="contagem" else ms
            with c3:
                if met: agr=st.selectbox("Agregacao:",["soma","media","min","max"],
                    format_func=lambda x:{"soma":"Soma","media":"Media","min":"Min","max":"Max"}[x])
                else: agr="contagem"
            c4,c5=st.columns(2)
            with c4:
                to=st.selectbox("Top N:",["Todos","Top 5","Top 10","Top 20","Top 50"])
                tn=None if to=="Todos" else int(to.split()[1])
            with c5: ord_=st.radio("Ordem:",["decrescente","crescente"],horizontal=True)
        tit=st.text_input("Titulo:",key="tav")
        fil=filtros_ui(df,tipos,"av"); df2=aplicar_filtros(df,fil)
        st.caption(f"{len(df2):,} linhas (total: {len(df):,})")
        mt={"Barras":"barras","Linha":"linha","Pizza":"pizza","Histograma":"histograma",
            "Dispersao":"dispersao","Correlacao":"correlacao"}
        if st.button("Gerar grafico", type="primary"):
            fig=gerar_grafico(df2,mt[tg],dim,met,agr,tn,ord_,tit,cor,nbins=nb)
            st.plotly_chart(fig,use_container_width=True)

# ── MAPAS ───────────────────────────────────────────────────────────────────
elif pag == "\U0001f5fa Mapas":
    if st.session_state["df"] is None: st.warning("Carregue um arquivo primeiro."); st.stop()
    df = st.session_state["df"]
    sec("Mapa geografico interativo")

    det = detectar_modo_mapa(df)
    nums = df.select_dtypes(include="number").columns.tolist()
    conf = det["confianca"]
    icone = {"alta":"\U0001f7e2","media":"\U0001f7e1","baixa":"\U0001f534"}[conf]

    if det["modo"]:
        nomes = {"brasil":"\U0001f1e7\U0001f1f7 Brasil (estados)",
                 "mundo":"\U0001f30d Mundo (paises)","bubble":"\U0001f4cd Pontos (lat/lon)"}
        tip(f"\U0001f50d Detectado: <strong>{nomes.get(det['modo'])}</strong> &nbsp; {icone} confianca {conf}")
    else:
        tip("Nenhuma coluna geografica detectada automaticamente. Configure abaixo.")

    st.markdown("---")
    c1,c2 = st.columns(2)
    with c1:
        ms = st.selectbox("Tipo de mapa:",
            ["\U0001f1e7\U0001f1f7 Brasil (estados)","\U0001f30d Mundo (paises)","\U0001f4cd Pontos (lat/lon)"],
            index={"brasil":0,"mundo":1,"bubble":2}.get(det["modo"],0))
    mk = {"\U0001f1e7\U0001f1f7 Brasil (estados)":"brasil",
          "\U0001f30d Mundo (paises)":"mundo",
          "\U0001f4cd Pontos (lat/lon)":"bubble"}[ms]

    cg=cl=clo=cm=None; agm="soma"; tnm=None

    if mk in ("brasil","mundo"):
        with c2:
            dg = det.get("col_geo") or df.columns[0]
            idx = list(df.columns).index(dg) if dg in df.columns else 0
            cg = st.selectbox("Coluna geografica:", df.columns.tolist(), index=idx)
        c3,c4,c5 = st.columns(3)
        with c3:
            ms2=st.selectbox("Metrica:",["contagem"]+nums)
            cm=None if ms2=="contagem" else ms2
        with c4:
            if cm: agm=st.selectbox("Agregacao:",["soma","media","min","max","contagem"],
                format_func=lambda x:{"soma":"Soma","media":"Media","min":"Min","max":"Max","contagem":"Contagem"}[x])
            else: agm="contagem"
        with c5:
            to=st.selectbox("Top N:",["Todos","Top 5","Top 10","Top 20"])
            tnm=None if to=="Todos" else int(to.split()[1])
    else:
        with c2:
            dl=det.get("col_lat") or df.columns[0]
            cl=st.selectbox("Latitude:",df.columns.tolist(),
                             index=list(df.columns).index(dl) if dl in df.columns else 0)
        c3,c4=st.columns(2)
        with c3:
            dlo=det.get("col_lon") or df.columns[0]
            clo=st.selectbox("Longitude:",df.columns.tolist(),
                              index=list(df.columns).index(dlo) if dlo in df.columns else 0)
        with c4:
            ms3=st.selectbox("Tamanho/cor:",["--"]+nums)
            cm=None if ms3=="--" else ms3

    c6,c7=st.columns(2)
    with c6: tit_m=st.text_input("Titulo do mapa:",key="tm")
    with c7: esc=st.selectbox("Escala de cores:",
        ["Blues","Reds","Greens","Oranges","Purples","YlOrRd","RdYlGn","Viridis","Plasma","Turbo"])

    tipos_m=classificar_colunas(df)
    sec("Filtros")
    fil_m=filtros_ui(df,tipos_m,"mp")
    df2=aplicar_filtros(df,fil_m)
    st.caption(f"{len(df2):,} linhas apos filtros (total: {len(df):,})")

    if st.button("Gerar mapa", type="primary"):
        with st.spinner("Carregando dados geograficos..."):
            fig=gerar_mapa(df=df2,modo=mk,col_geo=cg,col_lat=cl,col_lon=clo,
                            col_metrica=cm,agregacao=agm,titulo=tit_m,
                            escala_cores=esc,top_n=tnm)
        st.plotly_chart(fig,use_container_width=True)
        tip("Passe o mouse para ver valores  |  scroll para zoom  |  arraste para mover")

    with st.expander("Formatos aceitos"):
        st.markdown("""
| Tipo | Coluna | Exemplos |
|---|---|---|
| Brasil | Sigla ou nome do estado | SP, RJ, Sao Paulo |
| Mundo | Nome ou ISO-3 do pais | Brazil, BRA, France, FRA |
| Pontos | lat + lon numericos | -23.5, -46.6 |
""")

# ── EXPORTAR ────────────────────────────────────────────────────────────────
elif pag == "\U0001f4be Exportar":
    if st.session_state["df"] is None: st.warning("Carregue um arquivo primeiro."); st.stop()
    df = st.session_state["df"]
    sec("Exportar base tratada")
    r=resumo_basico(df)
    c1,c2,c3=st.columns(3)
    c1.metric("Linhas",r["linhas"]); c2.metric("Colunas",r["colunas"])
    c3.metric("Completude",f"{r['completude_pct']}%")
    st.dataframe(df.head(10),use_container_width=True)
    st.markdown("---")
    nome=st.text_input("Nome do arquivo:","dados_tratados")
    c1,c2=st.columns(2)
    with c1:
        csv=df.to_csv(index=False,encoding="utf-8-sig").encode("utf-8-sig")
        st.download_button("Baixar CSV",csv,f"{nome}.csv","text/csv",use_container_width=True)
    with c2:
        buf=io.BytesIO()
        with pd.ExcelWriter(buf,engine="openpyxl") as w: df.to_excel(w,index=False)
        buf.seek(0)
        st.download_button("Baixar Excel",buf.getvalue(),f"{nome}.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
    st.dataframe(perfil_colunas(df),use_container_width=True)
