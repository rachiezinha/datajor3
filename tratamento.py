import re, unicodedata
import pandas as pd

def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t)
                   if unicodedata.category(c) != "Mn")

def padronizar_colunas(df):
    df = df.copy()
    cols = []
    for c in df.columns:
        n = _sem_acento(str(c).strip()).lower()
        n = re.sub(r"[^a-z0-9]+", "_", n).strip("_") or "coluna"
        cols.append(n)
    df.columns = cols
    return df

def remover_duplicatas(df):
    antes = len(df)
    df2   = df.drop_duplicates().reset_index(drop=True)
    return df2, antes - len(df2)

def tratar_nulos(df, estrategia="remover_linhas", valor_fixo=None, colunas=None):
    df   = df.copy()
    ant  = int(df.isna().sum().sum())
    cols = colunas or df.columns.tolist()
    if estrategia == "remover_linhas":
        df = df.dropna(subset=cols).reset_index(drop=True)
    elif estrategia == "preencher_zero":
        for c in cols:
            if pd.api.types.is_numeric_dtype(df[c]): df[c] = df[c].fillna(0)
    elif estrategia == "preencher_media":
        for c in cols:
            if pd.api.types.is_numeric_dtype(df[c]): df[c] = df[c].fillna(df[c].mean())
    elif estrategia == "preencher_moda":
        for c in cols:
            m = df[c].mode()
            if not m.empty: df[c] = df[c].fillna(m[0])
    elif estrategia == "preencher_fixo" and valor_fixo is not None:
        for c in cols: df[c] = df[c].fillna(valor_fixo)
    return df, ant - int(df.isna().sum().sum())

def converter_tipo(df, coluna, tipo):
    if coluna not in df.columns: return df, f"Coluna '{coluna}' nao encontrada."
    df = df.copy()
    try:
        if tipo == "texto":   df[coluna] = df[coluna].astype(str)
        elif tipo == "inteiro": df[coluna] = pd.to_numeric(df[coluna], errors="coerce").astype("Int64")
        elif tipo == "decimal": df[coluna] = pd.to_numeric(df[coluna], errors="coerce")
        elif tipo == "data":    df[coluna] = pd.to_datetime(df[coluna], dayfirst=True, errors="coerce")
        elif tipo == "logico":  df[coluna] = df[coluna].astype(bool)
        else: return df, f"Tipo '{tipo}' nao reconhecido."
        return df, None
    except Exception as e: return df, str(e)

def remover_colunas(df, colunas):
    return df.copy().drop(columns=[c for c in colunas if c in df.columns])

def filtrar_por_coluna(df, col, vals):
    if col not in df.columns or not vals: return df
    return df[df[col].isin(vals)].reset_index(drop=True)

def filtrar_por_intervalo(df, col, mn, mx):
    if col not in df.columns: return df
    return df[df[col].between(mn, mx)].reset_index(drop=True)

def perfil_colunas(df):
    rows = []
    for col in df.columns:
        s  = df[col]
        nn = int(s.notna().sum())
        r  = {"Coluna": col, "Tipo": str(s.dtype),
              "Nao nulos": nn, "Nulos %": round(s.isna().mean()*100,1),
              "Unicos": int(s.nunique()),
              "Min": None, "Max": None, "Media": None,
              "Mediana": None, "Desvio": None, "Mais frequente": None}
        try:
            if pd.api.types.is_numeric_dtype(s):
                r.update({"Min": round(float(s.min()),4), "Max": round(float(s.max()),4),
                           "Media": round(float(s.mean()),4), "Mediana": round(float(s.median()),4),
                           "Desvio": round(float(s.std()),4)})
            else:
                top = s.dropna().value_counts()
                r["Mais frequente"] = str(top.index[0])[:50] if not top.empty else None
        except Exception: pass
        rows.append(r)
    return pd.DataFrame(rows)
