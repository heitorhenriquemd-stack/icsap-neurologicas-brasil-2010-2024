import os
import pandas as pd
import numpy as np
import statsmodels.api as sm
from scipy import stats
import matplotlib.pyplot as plt

# ==============================================================================
# 1. CONFIGURAÇÕES E PARÂMETROS DO ESTUDO
# ==============================================================================
PASTA_BRUTOS = "dados_brutos"
PASTA_SAIDA = "resultados"
os.makedirs(PASTA_SAIDA, exist_ok=True)

ANOS = [str(a) for a in range(2010, 2025)]
ANOS_NUM = np.arange(2010, 2025)

# População Padrão Mundial da OMS (Ahmad et al., 2001) ajustada para faixas do TabNet
# Usada na padronização direta para neutralizar o efeito do envelhecimento populacional
PESOS_OMS = {
    "0 a 4 anos": 0.0886,
    "5 a 9 anos": 0.0869,
    "10 a 14 anos": 0.0860,
    "15 a 19 anos": 0.0847,
    "20 a 29 anos": 0.1615,
    "30 a 39 anos": 0.1434,
    "40 a 49 anos": 0.1233,
    "50 a 59 anos": 0.0981,
    "60 a 69 anos": 0.0672,
    "70 a 79 anos": 0.0419,
    "80 anos e mais": 0.0184
}

# ==============================================================================
# 2. LEITURA E LIMPEZA DOS CSVs DO TABNET (DATASUS)
# ==============================================================================
def ler_tabnet(nome_arquivo, col_chave):
    caminho = os.path.join(PASTA_BRUTOS, nome_arquivo)
    
    for enc in ["latin1", "utf-8", "cp1252"]:
        try:
            with open(caminho, "r", encoding=enc) as f:
                linhas = f.readlines()
            idx_header = next(i for i, l in enumerate(linhas) if col_chave in l and ";" in l)
            encoding_usado = enc
            break
        except Exception:
            continue
    else:
        raise ValueError(f"Não foi possível encontrar o cabeçalho '{col_chave}' em {nome_arquivo}")

    # na_values=["-"] converte os tracinhos do DATASUS em vazio antes de ler como número
    df = pd.read_csv(caminho, sep=";", encoding=encoding_usado, skiprows=idx_header, na_values=["-", "..."])
    df.columns = [c.replace('"', '').strip() for c in df.columns]
    
    df = df[df[col_chave].notna()].copy()
    df[col_chave] = df[col_chave].astype(str).str.replace('"', '').str.strip()
    
    filtro_lixo = "Total|Fonte|Notas|Dados|IBGE|Realização|Trabalho|Estes|http|Projeção|Unidades|Para consultar|ignorada"
    df = df[~df[col_chave].str.contains(filtro_lixo, case=False, na=False)]
    
    cols = [col_chave] + [a for a in ANOS if a in df.columns]
    df = df[cols].copy()
    
    for a in ANOS:
        df[a] = pd.to_numeric(df[a], errors="coerce").fillna(0)
        
    return df.reset_index(drop=True)

print("1. Lendo e limpando arquivos do DATASUS...")
ep_reg = ler_tabnet("epilepsia_regiao.csv", "Região")
ep_ida = ler_tabnet("epilepsia_idade.csv", "Faixa Etária 1")
ep_sex = ler_tabnet("epilepsia_sexo.csv", "Sexo")

avc_reg = ler_tabnet("avc_regiao.csv", "Região")
avc_ida = ler_tabnet("avc_idade.csv", "Faixa Etária 1")
avc_sex = ler_tabnet("avc_sexo.csv", "Sexo")

pop_reg = ler_tabnet("pop_regiao.csv", "Região")
pop_ida = ler_tabnet("pop_idade.csv", "Faixa Etária 1")

# ==============================================================================
# 3. PADRONIZAÇÃO DIRETA POR IDADE (BRASIL)
# ==============================================================================
def calcular_taxa_padronizada_brasil(df_casos_ida, df_pop_ida):
    mapa_sih = {
        "Menor 1 ano": "0 a 4 anos", "1 a 4 anos": "0 a 4 anos",
        "5 a 9 anos": "5 a 9 anos", "10 a 14 anos": "10 a 14 anos",
        "15 a 19 anos": "15 a 19 anos", "20 a 29 anos": "20 a 29 anos",
        "30 a 39 anos": "30 a 39 anos", "40 a 49 anos": "40 a 49 anos",
        "50 a 59 anos": "50 a 59 anos", "60 a 69 anos": "60 a 69 anos",
        "70 a 79 anos": "70 a 79 anos", "80 anos e mais": "80 anos e mais"
    }
    c = df_casos_ida.copy()
    c["Grupo"] = c["Faixa Etária 1"].str.strip().map(mapa_sih)
    c = c[c["Grupo"].notna()]
    c_agrup = c.groupby("Grupo", as_index=False)[ANOS].sum()

    mapa_ibge = {
        "0 a 4 anos": "0 a 4 anos", "5 a 9 anos": "5 a 9 anos",
        "10 a 14 anos": "10 a 14 anos", "15 a 19 anos": "15 a 19 anos",
        "20 a 24 anos": "20 a 29 anos", "25 a 29 anos": "20 a 29 anos",
        "30 a 34 anos": "30 a 39 anos", "35 a 39 anos": "30 a 39 anos",
        "40 a 44 anos": "40 a 49 anos", "45 a 49 anos": "40 a 49 anos",
        "50 a 54 anos": "50 a 59 anos", "55 a 59 anos": "50 a 59 anos",
        "60 a 64 anos": "60 a 69 anos", "65 a 69 anos": "60 a 69 anos",
        "70 a 74 anos": "70 a 79 anos", "75 a 79 anos": "70 a 79 anos",
        "80 a 84 anos": "80 anos e mais", "85 a 89 anos": "80 anos e mais", "90 anos e mais": "80 anos e mais"
    }
    p = df_pop_ida.copy()
    p["Grupo"] = p["Faixa Etária 1"].str.strip().map(mapa_ibge)
    p = p[p["Grupo"].notna()]
    p_agrup = p.groupby("Grupo", as_index=False)[ANOS].sum()

    merged = pd.merge(c_agrup, p_agrup, on="Grupo", suffixes=("_casos", "_pop"), how="inner")
    merged["Peso_OMS"] = merged["Grupo"].map(PESOS_OMS)

    # Garante que todas as 11 faixas etárias foram pareadas corretamente
    assert len(merged) == 11, f"Erro no pareamento de faixas etárias: encontrou {len(merged)} grupos"

    taxas_pad = {}
    for a in ANOS:
        taxa_especifica = (merged[f"{a}_casos"] / merged[f"{a}_pop"]) * 100000
        taxas_pad[a] = np.sum(taxa_especifica * merged["Peso_OMS"])

    return pd.DataFrame([["0 Brasil (Padronizada OMS)"] + [taxas_pad[a] for a in ANOS]], columns=["Região"] + ANOS)

# ==============================================================================
# 4. REGRESSÃO DE PRAIS-WINSTEN E CÁLCULO DA APC (PADRÃO RESS)
# ==============================================================================
def prais_winsten_apc(anos_lista, taxas_lista):
    x = np.array(anos_lista, dtype=float)
    y = np.log10(np.array(taxas_lista, dtype=float))
    
    # Passo 1: Regressão OLS para estimar a autocorrelação serial de 1ª ordem (rho)
    X = sm.add_constant(x)
    modelo_ols = sm.OLS(y, X).fit()
    residuos = modelo_ols.resid
    rho = np.sum(residuos[1:] * residuos[:-1]) / np.sum(residuos[:-1]**2)
    rho = np.clip(rho, -0.99, 0.99)
    
    # Passo 2: Transformação de Prais-Winsten (preserva a 1ª observação da série)
    y_pw = np.empty_like(y)
    X_pw = np.empty_like(X)
    
    y_pw[0] = np.sqrt(1 - rho**2) * y[0]
    X_pw[0] = np.sqrt(1 - rho**2) * X[0]
    
    y_pw[1:] = y[1:] - rho * y[:-1]
    X_pw[1:] = X[1:] - rho * X[:-1]
    
    modelo_pw = sm.OLS(y_pw, X_pw).fit()
    b1 = modelo_pw.params[1]
    se_b1 = modelo_pw.bse[1]
    p_val = modelo_pw.pvalues[1]
    
    df_resid = len(y) - 2
    t_crit = stats.t.ppf(0.975, df_resid)
    
    b1_inf = b1 - t_crit * se_b1
    b1_sup = b1 + t_crit * se_b1
    
    apc = (-1 + 10**b1) * 100
    apc_inf = (-1 + 10**b1_inf) * 100
    apc_sup = (-1 + 10**b1_sup) * 100
    
    if p_val < 0.05:
        tendencia = "Crescente" if apc > 0 else "Decrescente"
    else:
        tendencia = "Estacionária"
        
    return round(apc, 2), round(apc_inf, 2), round(apc_sup, 2), round(p_val, 4), tendencia

# ==============================================================================
# 5. PROCESSAMENTO DE TAXAS E EXPORTAÇÃO DAS TABELAS 1, 2 E 3
# ==============================================================================
def processar_doenca(df_reg, df_ida, pop_reg, pop_ida, nome_doenca):
    br_casos = pd.DataFrame([["0 Brasil (Bruta)"] + df_reg[ANOS].sum().tolist()], columns=["Região"] + ANOS)
    br_pop = pd.DataFrame([["0 Brasil (Bruta)"] + pop_reg[ANOS].sum().tolist()], columns=["Região"] + ANOS)
    
    c = pd.concat([br_casos, df_reg], ignore_index=True)
    p = pd.concat([br_pop, pop_reg], ignore_index=True)
    
    taxas = c.copy()
    for a in ANOS:
        taxas[a] = (c[a] / p[a]) * 100000

    # Adiciona linha da Taxa Padronizada Brasil logo após a Bruta
    taxa_pad_br = calcular_taxa_padronizada_brasil(df_ida, pop_ida)
    taxas = pd.concat([taxas.iloc[[0]], taxa_pad_br, taxas.iloc[1:]], ignore_index=True)
        
    periodos = [
        ("2010-2024 (Total)", list(range(2010, 2025))),
        ("2010-2019 (Pré-pandemia)", list(range(2010, 2020))),
        ("2020-2024 (Pandemia/Pós)", list(range(2020, 2025)))
    ]
    
    linhas_tendencia = []
    for _, row in taxas.iterrows():
        regiao = row["Região"]
        for nome_per, anos_per in periodos:
            vals = [row[str(a)] for a in anos_per]
            apc, inf, sup, pval, tend = prais_winsten_apc(anos_per, vals)
            linhas_tendencia.append({
                "Região": regiao,
                "Período": nome_per,
                "Taxa_Inicial": round(vals[0], 2),
                "Taxa_Final": round(vals[-1], 2),
                "APC (%)": apc,
                "IC95%_Inf": inf,
                "IC95%_Sup": sup,
                "IC95% Formatado": f"{apc:.2f} ({inf:.2f}; {sup:.2f})",
                "Valor_p": pval,
                "Interpretação": tend
            })
            
    df_tend = pd.DataFrame(linhas_tendencia)
    df_tend.to_csv(os.path.join(PASTA_SAIDA, f"Tabela_Tendencia_{nome_doenca}.csv"), sep=";", index=False, decimal=",")
    taxas.to_csv(os.path.join(PASTA_SAIDA, f"Taxas_Anuais_{nome_doenca}.csv"), sep=";", index=False, decimal=",")
    return taxas, df_tend

print("2. Calculando taxas brutas, padronizadas e regressões de Prais-Winsten...")
taxas_ep, tend_ep = processar_doenca(ep_reg, ep_ida, pop_reg, pop_ida, "Epilepsia")
taxas_avc, tend_avc = processar_doenca(avc_reg, avc_ida, pop_reg, pop_ida, "Doencas_Cerebrovasculares")

def gerar_tabela1():
    linhas = []
    for nome, df_r, df_s, df_i in [
        ("Epilepsia (G40-G41)", ep_reg, ep_sex, ep_ida),
        ("Doenças Cerebrovasculares (G45, I63–I69)", avc_reg, avc_sex, avc_ida)
    ]:
        total_geral = df_r[ANOS].values.sum()
        linhas.append({"Grupo": nome, "Variável": "Total Brasil (2010-2024)", "N": int(total_geral), "%": 100.0})
        
        for _, r in df_s.iterrows():
            n = r[ANOS].sum()
            linhas.append({"Grupo": nome, "Variável": f"Sexo: {r['Sexo']}", "N": int(n), "%": round(n/total_geral*100, 1)})
            
        for _, r in df_r.iterrows():
            n = r[ANOS].sum()
            linhas.append({"Grupo": nome, "Variável": f"Região: {r['Região']}", "N": int(n), "%": round(n/total_geral*100, 1)})
            
        df_i_temp = df_i.copy()
        df_i_temp["Total_15a"] = df_i_temp[ANOS].sum(axis=1)
        jovens = df_i_temp[df_i_temp["Faixa Etária 1"].isin(["Menor 1 ano", "1 a 4 anos", "5 a 9 anos", "10 a 14 anos", "15 a 19 anos"])]["Total_15a"].sum()
        adultos = df_i_temp[df_i_temp["Faixa Etária 1"].isin(["20 a 29 anos", "30 a 39 anos", "40 a 49 anos", "50 a 59 anos"])]["Total_15a"].sum()
        idosos = df_i_temp[df_i_temp["Faixa Etária 1"].isin(["60 a 69 anos", "70 a 79 anos", "80 anos e mais"])]["Total_15a"].sum()
        
        for faixa, n in [("0 a 19 anos", jovens), ("20 a 59 anos", adultos), ("60 anos e mais", idosos)]:
            linhas.append({"Grupo": nome, "Variável": f"Faixa Etária: {faixa}", "N": int(n), "%": round(n/total_geral*100, 1)})

    t1 = pd.DataFrame(linhas)
    t1.to_csv(os.path.join(PASTA_SAIDA, "Tabela1_Perfil_Descritivo.csv"), sep=";", index=False, decimal=",")
    return t1

t1 = gerar_tabela1()

# ==============================================================================
# 6. GERAÇÃO DAS FIGURAS 1 E 2 (COM TODOS OS ANOS NO EIXO X)
# ==============================================================================
print("3. Gerando gráficos em alta resolução (300 dpi) com alto contraste...")
plt.rcParams["font.sans-serif"] = "Arial"
plt.rcParams["axes.edgecolor"] = "#222222"
plt.rcParams["axes.linewidth"] = 0.9

# Paleta de alto contraste (sem cores parecidas entre si)
cores = {
    "0 Brasil (Bruta)": "#000000",            # Preto sólido
    "0 Brasil (Padronizada OMS)": "#64748b",  # Cinza ardósia médio
    "1 Região Norte": "#009E73",              # Verde esmeralda forte
    "2 Região Nordeste": "#D55E00",           # Laranja avermelhado intenso
    "3 Região Sudeste": "#0072B2",            # Azul royal escuro
    "4 Região Sul": "#CC79A7",                # Magenta / Rosa vibrante (ou #DC2626 Vermelho vivo)
    "5 Região Centro-Oeste": "#E69F00"        # Amarelo ouro / Mostarda escuro
}
# Deixando o Sul em Vermelho Carmesim (#DC2626) para máximo destaque contra o Azul e o Laranja:
cores["4 Região Sul"] = "#DC2626"

estilos = {
    "0 Brasil (Bruta)": "-",
    "0 Brasil (Padronizada OMS)": "--",
    "1 Região Norte": "-",
    "2 Região Nordeste": "-",
    "3 Região Sudeste": "-",
    "4 Região Sul": "-",
    "5 Região Centro-Oeste": "-"
}

marcadores = {
    "0 Brasil (Bruta)": "o",             # Círculo preenchido
    "0 Brasil (Padronizada OMS)": "s",   # Quadrado
    "1 Região Norte": "^",               # Triângulo para cima
    "2 Região Nordeste": "D",            # Losango
    "3 Região Sudeste": "v",             # Triângulo para baixo
    "4 Região Sul": "P",                 # Cruz grossa
    "5 Região Centro-Oeste": "*"         # Estrela
}

# FIGURA 1: Séries Temporais (2010 a 2024 - todos os anos visíveis)
fig, axes = plt.subplots(1, 2, figsize=(15, 5.6), dpi=300)

for ax, df_t, titulo in [
    (axes[0], taxas_ep, "A) Epilepsia (CID-10: G40–G41)"),
    (axes[1], taxas_avc, "B) Doenças Cerebrovasculares (CID-10: G45, I63–I69)")
]:
    ax.axvspan(2019.5, 2021.5, color="#e2e8f0", alpha=0.65, label="Período COVID-19 (2020–2021)")
    
    for _, row in df_t.iterrows():
        reg = row["Região"]
        label_limpo = reg.split(" ", 1)[1] if " " in reg else reg
        lw = 2.6 if "Brasil" in reg else 1.7
        ms = 5.0 if "Brasil" in reg else 4.5
        vals = [row[str(a)] for a in ANOS_NUM]
        
        ax.plot(
            ANOS_NUM, vals,
            label=label_limpo,
            color=cores[reg],
            linestyle=estilos[reg],
            linewidth=lw,
            marker=marcadores[reg],
            markersize=ms,
            markeredgewidth=0.6,
            markeredgecolor="#ffffff"
        )
        
    ax.set_title(titulo, fontsize=11.5, fontweight="bold", loc="left", pad=10)
    ax.set_xlabel("Ano de atendimento", fontsize=9.5, labelpad=6)
    ax.set_ylabel("Taxa de internação (por 100.000 hab.)", fontsize=9.5)
    
    ax.set_xticks(ANOS_NUM)
    ax.set_xticklabels([str(a) for a in ANOS_NUM], rotation=45, ha="right", fontsize=8.5)
    
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

axes[1].legend(bbox_to_anchor=(1.02, 1), loc="upper left", frameon=False, fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(PASTA_SAIDA, "Figura1_Series_Temporais_2010_2024.png"), dpi=300, bbox_inches="tight")
plt.close()

# FIGURA 2: Forest Plot comparando as APCs (2010-2024)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=300, sharey=True)

for ax, df_tend, titulo in [
    (axes[0], tend_ep[tend_ep["Período"] == "2010-2024 (Total)"], "A) Epilepsia — APC (2010–2024)"),
    (axes[1], tend_avc[tend_avc["Período"] == "2010-2024 (Total)"], "B) Doenças Cerebrovasculares — APC (2010–2024)")
]:
    df_plot = df_tend.iloc[::-1].reset_index(drop=True)
    y_pos = np.arange(len(df_plot))
    labels = [r.split(" ", 1)[1] for r in df_plot["Região"]]
    
    ax.axvline(0, color="#dc2626", linestyle="--", linewidth=1.1, alpha=0.85)
    
    for idx, row in df_plot.iterrows():
        cor_ponto = "#0f3d5e" if row["Valor_p"] < 0.05 else "#64748b"
        ax.errorbar(
            row["APC (%)"], idx,
            xerr=[[row["APC (%)"] - row["IC95%_Inf"]], [row["IC95%_Sup"] - row["APC (%)"]]],
            fmt="o", color=cor_ponto, ecolor=cor_ponto, elinewidth=1.8, capsize=4, markersize=6.5
        )
        ax.text(row["IC95%_Sup"] + 0.15, idx, f"{row['APC (%)']:.2f}%", va="center", fontsize=8.5, color=cor_ponto, fontweight="bold")
        
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=9.5)
    ax.set_xlabel("Variação Percentual Anual - APC (%)", fontsize=9.5)
    ax.set_title(titulo, fontsize=10.5, fontweight="bold", loc="left")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_xlim(min(df_plot["IC95%_Inf"]) - 0.8, max(df_plot["IC95%_Sup"]) + 1.5)

plt.tight_layout()
plt.savefig(os.path.join(PASTA_SAIDA, "Figura2_ForestPlot_APC.png"), dpi=300, bbox_inches="tight")
plt.close()

print("\n" + "="*70)
print("ANÁLISE CONCLUÍDA COM SUCESSO!")
print("="*70)
print("\n--- RESUMO TENDÊNCIA EPILEPSIA (2010-2024) ---")
print(tend_ep[tend_ep["Período"] == "2010-2024 (Total)"][["Região", "Taxa_Inicial", "Taxa_Final", "IC95% Formatado", "Valor_p", "Interpretação"]].to_string(index=False))

print("\n--- RESUMO TENDÊNCIA DOENÇAS CEREBROVASCULARES (2010-2024) ---")
print(tend_avc[tend_avc["Período"] == "2010-2024 (Total)"][["Região", "Taxa_Inicial", "Taxa_Final", "IC95% Formatado", "Valor_p", "Interpretação"]].to_string(index=False))