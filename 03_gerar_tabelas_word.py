import os
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

# Caso não tenha python-docx instalado, rode no terminal: pip install python-docx

PASTA_SAIDA = "resultados"
doc = Document()

# Estilo global do documento
style = doc.styles["Normal"]
style.font.name = "Arial"
style.font.size = Pt(9.5)

def fmt_int(val):
    return f"{int(round(float(val))):,}".replace(",", ".")

def fmt_dec(val, casas=2):
    return f"{float(val):.{casas}f}".replace(".", ",")

def fmt_p(val):
    v = float(val)
    return "<0,001" if v < 0.001 else f"{v:.3f}".replace(".", ",")

def fmt_ic(inf, sup):
    return f"{fmt_dec(inf)}; {fmt_dec(sup)}"

def estilizar_tabela_ress(table, alinhamentos):
    # Remove todas as bordas internas e verticais, deixando apenas topo, cabeçalho e rodapé (padrão RESS)
    tblPr = table._tbl.tblPr
    borders = parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>
            <w:insideH w:val="none"/>
            <w:left w:val="none"/>
            <w:right w:val="none"/>
            <w:insideV w:val="none"/>
        </w:tblBorders>
    """)
    tblPr.append(borders)

    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.vertical_alignment = 1
            tcPr = cell._tc.get_or_add_tcPr()
            # Margens internas enxutas
            tcMar = parse_xml(f"""
                <w:tcMar {nsdecls("w")}>
                    <w:top w:w="55" w:type="dxa"/>
                    <w:bottom w:w="55" w:type="dxa"/>
                    <w:left w:w="80" w:type="dxa"/>
                    <w:right w:w="80" w:type="dxa"/>
                </w:tcMar>
            """)
            tcPr.append(tcMar)

            # Linha inferior no cabeçalho
            if r_idx == 0:
                tcBorders = parse_xml(f"""
                    <w:tcBorders {nsdecls("w")}>
                        <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>
                    </w:tcBorders>
                """)
                tcPr.append(tcBorders)

            for p in cell.paragraphs:
                p.alignment = alinhamentos[c_idx]
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.name = "Arial"
                    run.font.size = Pt(8.5)
                    if r_idx == 0:
                        run.bold = True

def adicionar_titulo(texto):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    partes = texto.split(".", 1)
    r1 = p.add_run(partes[0] + ".")
    r1.bold = True
    r1.font.size = Pt(9.5)
    r2 = p.add_run(partes[1])
    r2.font.size = Pt(9.5)

def adicionar_nota(texto):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run(texto)
    r.font.size = Pt(8)
    r.italic = True

# ==============================================================================
# TABELA 1: PERFIL DESCRITIVO LADO A LADO
# ==============================================================================
df1 = pd.read_csv(os.path.join(PASTA_SAIDA, "Tabela1_Perfil_Descritivo.csv"), sep=";", decimal=",")
ep = df1[df1["Grupo"].str.contains("Epilepsia")].set_index("Variável")
avc = df1[df1["Grupo"].str.contains("Cerebrovasculares")].set_index("Variável")

adicionar_titulo("Tabela 1. Distribuição das internações hospitalares por epilepsia e doenças cerebrovasculares, segundo características sociodemográficas e macrorregião de residência. Brasil, 2010–2024")

linhas_t1 = [
    ("Sexo", None),
    ("Masculino", "Sexo: Masc"),
    ("Feminino", "Sexo: Fem"),
    ("Faixa etária (anos)", None),
    ("0–19", "Faixa Etária: 0 a 19 anos"),
    ("20–59", "Faixa Etária: 20 a 59 anos"),
    ("≥ 60", "Faixa Etária: 60 anos e mais"),
    ("Macrorregião", None),
    ("Norte", "Região: 1 Região Norte"),
    ("Nordeste", "Região: 2 Região Nordeste"),
    ("Sudeste", "Região: 3 Região Sudeste"),
    ("Sul", "Região: 4 Região Sul"),
    ("Centro-Oeste", "Região: 5 Região Centro-Oeste"),
    ("Total", "Total Brasil (2010-2024)")
]

t1 = doc.add_table(rows=1 + len(linhas_t1), cols=5)
cab1 = ["Variáveis", "Epilepsia (n)", "%", "Doenças cerebrovasculares (n)", "%"]
for i, h in enumerate(cab1):
    t1.rows[0].cells[i].text = h

for r_i, (rotulo, chave) in enumerate(linhas_t1, start=1):
    row_cells = t1.rows[r_i].cells
    row_cells[0].text = rotulo if chave is None or rotulo == "Total" else f"   {rotulo}"
    if chave is None:
        row_cells[0].paragraphs[0].runs[0].bold = True
    else:
        row_cells[1].text = fmt_int(ep.loc[chave, "N"])
        row_cells[2].text = fmt_dec(ep.loc[chave, "%"], 1)
        row_cells[3].text = fmt_int(avc.loc[chave, "N"])
        row_cells[4].text = fmt_dec(avc.loc[chave, "%"], 1)
        if rotulo == "Total":
            for c in row_cells:
                c.paragraphs[0].runs[0].bold = True

estilizar_tabela_ress(t1, [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT])
adicionar_nota("Nota: Epilepsia corresponde aos códigos G40–G41 e Doenças cerebrovasculares aos códigos G45, I63–I69 da CID-10. Fonte: Sistema de Informações Hospitalares do Sistema Único de Saúde (SIH/SUS).")

# ==============================================================================
# TABELAS 2 E 3: TENDÊNCIA TEMPORAL (PRAIS-WINSTEN)
# ==============================================================================
def criar_tabela_tendencia(arquivo_csv, titulo_tabela):
    df = pd.read_csv(os.path.join(PASTA_SAIDA, arquivo_csv), sep=";", decimal=",")
    adicionar_titulo(titulo_tabela)
    
    t = doc.add_table(rows=1 + len(df), cols=7)
    cab = ["Abrangência / Período", "Taxa inicial*", "Taxa final*", "APC (%)", "IC95%", "p-valor", "Tendência"]
    for i, h in enumerate(cab):
        t.rows[0].cells[i].text = h
        
    for idx, row in df.iterrows():
        reg = row["Região"].split(" ", 1)[1] if " " in row["Região"] else row["Região"]
        per = row["Período"].replace(" (Total)", " (total)").replace(" (Pré-pandemia)", " (pré-pandemia)").replace(" (Pandemia/Pós)", " (pandemia/pós)")
        cells = t.rows[idx + 1].cells
        cells[0].text = f"{reg} — {per}"
        cells[1].text = fmt_dec(row["Taxa_Inicial"], 2)
        cells[2].text = fmt_dec(row["Taxa_Final"], 2)
        cells[3].text = fmt_dec(row["APC (%)"], 2)
        cells[4].text = fmt_ic(row["IC95%_Inf"], row["IC95%_Sup"])
        cells[5].text = fmt_p(row["Valor_p"])
        cells[6].text = row["Interpretação"]
        
    estilizar_tabela_ress(t, [
        WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT,
        WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.LEFT
    ])
    adicionar_nota("*Taxas de internação por 100 mil habitantes. APC: variação percentual anual (Annual Percent Change); IC95%: intervalo de confiança de 95%.")

criar_tabela_tendencia(
    "Tabela_Tendencia_Epilepsia.csv",
    "Tabela 2. Taxas de internação e tendência temporal por epilepsia (CID-10: G40–G41), segundo abrangência geográfica e período. Brasil, 2010–2024"
)

criar_tabela_tendencia(
    "Tabela_Tendencia_Doencas_Cerebrovasculares.csv",
    "Tabela 3. Taxas de internação e tendência temporal por doenças cerebrovasculares (CID-10: G45, I63–I69), segundo abrangência geográfica e período. Brasil, 2010–2024"
)

saida_docx = os.path.join(PASTA_SAIDA, "Tabelas_Manuscrito_RESS.docx")
doc.save(saida_docx)
print(f"Arquivo Word gerado com sucesso em: {saida_docx}")