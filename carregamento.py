import io, re
import pandas as pd

def detectar_separador(b):
    t = b[:4096].decode("utf-8", errors="replace")
    return ";" if t.count(";") > t.count(",") else ","

def carregar_arquivo(arq):
    if arq is None:
        return pd.DataFrame(), "Nenhum arquivo fornecido."
    nome = arq.name
    ext  = nome.rsplit(".", 1)[-1].lower()
    try:
        b   = arq.read()
        buf = io.BytesIO(b)
        if ext == "csv":
            df = pd.read_csv(io.BytesIO(b), sep=detectar_separador(b),
                             encoding_errors="replace", low_memory=False)
        elif ext in ("xlsx", "xls"):
            df = pd.read_excel(buf, sheet_name=0,
                               engine="openpyxl" if ext=="xlsx" else "xlrd")
        else:
            return pd.DataFrame(), f"Formato .{ext} nao suportado."
        df = df.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
        return df, None
    except Exception as e:
        return pd.DataFrame(), f"Erro ao carregar '{nome}': {e}"

def resumo_basico(df):
    tot  = df.size
    nul  = int(df.isna().sum().sum())
    comp = round((1 - nul/tot)*100, 1) if tot > 0 else 0.0
    return {"linhas": len(df), "colunas": len(df.columns),
            "nulos_totais": nul, "completude_pct": comp}
