# Internações por condições sensíveis à atenção primária de causas neurológicas (Brasil, 2010–2024)

Repositório de dados agregados e scripts em Python utilizados na análise de série temporal das internações por epilepsia (CID-10: G40–G41) e doenças cerebrovasculares (CID-10: G45, I63–I69) no Sistema Único de Saúde (SIH/SUS).

## Estrutura do repositório
- `dados_brutos/`: arquivos CSV extraídos via TabNet/DATASUS (SIH/SUS e projeções populacionais IBGE).
- `resultados/`: tabelas consolidadas em CSV (`Tabela1_Perfil_Descritivo.csv`, `Tabela_Tendencia_Epilepsia.csv`, `Tabela_Tendencia_Doencas_Cerebrovasculares.csv`) e figuras em alta resolução (300 dpi).
- `01_inspecao_datasus.py`: validação estrutural e inspeção dos arquivos brutos.
- `02_analise_completa_ress.py`: cálculo de taxas brutas, padronização direta pela OMS, regressão de Prais-Winsten (APC e IC95%) e geração das figuras.
- `03_gerar_tabelas_word.py`: exportação das tabelas formatadas.

## Como reproduzir
```bash
pip install pandas numpy scipy statsmodels matplotlib python-docx
python 02_analise_completa_ress.py