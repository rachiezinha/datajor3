# DataJor v1.3  --  Analise de Dados para Jornalismo

## Instalacao rapida

    python -m venv venv
    source venv/bin/activate        # Mac / Linux
    venv\Scripts\activate            # Windows
    pip install -r requirements.txt
    streamlit run app.py

## Modulos

| Arquivo         | Funcao                                              |
|-----------------|-----------------------------------------------------|
| app.py          | Interface principal (Streamlit)                     |
| carregamento.py | Leitura de CSV e Excel, resumo basico               |
| tratamento.py   | Limpeza, conversao de tipos, filtros                |
| visualizacao.py | Classificacao, sugestoes e geracao de graficos      |
| mapas.py        | Mapas coroplete (Brasil/mundo) e bubble map         |

## Abas

1. Upload       -- CSV ou Excel (.xlsx / .xls)
2. Dados        -- Preview, classificacao de colunas, perfil estatistico
3. Tratamento   -- Padronizacao, duplicatas, nulos, tipos, filtros
4. Graficos     -- 7 tipos de grafico; modo simples (IA) e avancado
5. Mapas        -- Choropleth Brasil, mundial e pontos lat/lon  [NOVO v1.3]
6. Exportar     -- CSV e Excel

## Mapas -- formatos aceitos

| Modo          | Coluna necessaria          | Exemplos             |
|---------------|----------------------------|----------------------|
| Brasil        | Sigla ou nome do estado    | SP, Sao Paulo        |
| Mundo         | Nome ou ISO-3 do pais      | Brazil, BRA          |
| Pontos        | Latitude + Longitude       | -23.5505 / -46.6333  |
