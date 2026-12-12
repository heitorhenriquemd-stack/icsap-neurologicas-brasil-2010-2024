import pandas as pd
import os

pasta_dados = "dados_brutos"
arquivos = [f for f in os.listdir(pasta_dados) if f.endswith(".csv")]

if not arquivos:
    print("Nenhum arquivo CSV encontrado na pasta 'dados_brutos'.")

else:
    for arquivo in arquivos:
        caminho_arquivo = os.path.join(pasta_dados, arquivo)
        print(f"\n--- Inspecionando: {arquivo} ---")


    with open(caminho_arquivo, "r", encoding="latin1") as f:
        for i in range(10):
            linha = f.readline()
            if linha:
                print(f"Linha {i}: {linha.strip()}")