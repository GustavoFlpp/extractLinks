import pdfplumber
import pandas as pd
import re
import os
from datetime import datetime

PASTAS_EIXOS = {
    "EIXO_1": r"caminho/para/pasta/eixo1",
    "EIXO_2": r"caminho/para/pasta/eixo2",
    "EIXO_3": r"caminho/para/pasta/eixo3",
}

PASTAS_IGNORAR = ["termos", "termo"]
EIXO_PROCESSAR = None
PAGINAS_FINAIS = 10


def processar_nome_arquivo(nome_arquivo):
    nome = nome_arquivo.replace(".pdf", "")
    nome = nome.split("_")[0]
    tipo = "N/I"
    nome_upper = nome_arquivo.upper()
    
    if "(LE)" in nome_arquivo or "_LE" in nome_upper or " LE." in nome_upper or " LE)" in nome_upper:
        tipo = "LE"
        nome = nome.replace("(LE)", "").replace("(le)", "")
    elif "(LP)" in nome_arquivo or "_LP" in nome_upper or " LP." in nome_upper or " LP)" in nome_upper:
        tipo = "LP"
        nome = nome.replace("(LP)", "").replace("(lp)", "")

    return nome.strip(), tipo


def extrair_links_pdf(caminho_pdf, componente, tipo, paginas_finais=PAGINAS_FINAIS):
    resultados = []

    try:
        with pdfplumber.open(caminho_pdf) as pdf:
            total_paginas = len(pdf.pages)
            inicio = max(0, total_paginas - paginas_finais)
            paginas = pdf.pages[inicio:]
            texto_completo = ""
            for pagina in paginas:
                texto = pagina.extract_text()
                if texto:
                    texto_completo += texto + "\n"
    except Exception:
        return resultados

    texto_completo = texto_completo.replace('\n', ' ')
    texto_completo = re.sub(r'\s+', ' ', texto_completo)
    blocos = re.findall(r'Disponível em:\s*(.*?)\s*Acesso', texto_completo, re.IGNORECASE)

    urls_limpas = []
    for bloco in blocos:
        if not bloco:
            continue
        url = bloco.replace(' ', '')
        url = re.sub(r'[.,;]+$', '', url)
        if not url.startswith('http'):
            continue
        if len(url) < 15:
            continue
        urls_limpas.append(url)

    urls_unicas = []
    for url in urls_limpas:
        if url not in urls_unicas:
            urls_unicas.append(url)

    for url in urls_unicas:
        resultados.append({
            "componente": componente,
            "tipo": tipo,
            "link": url
        })

    return resultados


def buscar_pdfs_recursivo(pasta_base):
    pdfs_encontrados = []
    for root, dirs, files in os.walk(pasta_base):
        dirs[:] = [d for d in dirs if d.lower() not in PASTAS_IGNORAR]
        for arquivo in files:
            if arquivo.lower().endswith(".pdf"):
                caminho_completo = os.path.join(root, arquivo)
                pdfs_encontrados.append(caminho_completo)
    return pdfs_encontrados


def processar_eixo(eixo_nome, pasta_eixo):
    links_eixo = []
    
    if not os.path.exists(pasta_eixo):
        print(f"Pasta não encontrada: {pasta_eixo}")
        return links_eixo
    
    pdfs = buscar_pdfs_recursivo(pasta_eixo)
    print(f"\n{eixo_nome}: {len(pdfs)} PDFs encontrados")
    print("-" * 50)
    
    for i, caminho_pdf in enumerate(pdfs, 1):
        arquivo = os.path.basename(caminho_pdf)
        componente, tipo = processar_nome_arquivo(arquivo)
        print(f"   [{i}/{len(pdfs)}] {arquivo[:45]}...", end=" ", flush=True)
        inicio = datetime.now()
        
        try:
            links_pdf = extrair_links_pdf(
                caminho_pdf=caminho_pdf,
                componente=componente,
                tipo=tipo
            )
            for link in links_pdf:
                link["eixo"] = eixo_nome
            links_eixo.extend(links_pdf)
            tempo = (datetime.now() - inicio).total_seconds()
            print(f"{len(links_pdf)} links ({tempo:.1f}s)")
        except Exception as e:
            print(f"Erro: {str(e)[:40]}")
    
    return links_eixo


if __name__ == "__main__":
    print("=" * 60)
    print("EXTRAÇÃO DE LINKS DE REFERÊNCIAS DOS PDFs")
    print(f"Início: {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 60)
    
    if EIXO_PROCESSAR:
        eixos_a_processar = {EIXO_PROCESSAR: PASTAS_EIXOS[EIXO_PROCESSAR]}
        print(f"Processando apenas: {EIXO_PROCESSAR}")
    else:
        eixos_a_processar = PASTAS_EIXOS
        print(f"Processando todos os {len(PASTAS_EIXOS)} eixos")
    
    todos_links = []
    
    for eixo_nome, pasta_eixo in eixos_a_processar.items():
        try:
            links_eixo = processar_eixo(eixo_nome, pasta_eixo)
            if links_eixo:
                df_eixo = pd.DataFrame(links_eixo)
                df_eixo = df_eixo[["eixo", "componente", "tipo", "link"]]
                nome_arquivo = f"referencias_{eixo_nome}.xlsx"
                df_eixo.to_excel(nome_arquivo, index=False)
                print(f"\nSalvo: {nome_arquivo} ({len(df_eixo)} links)")
            todos_links.extend(links_eixo)
        except KeyboardInterrupt:
            print("\nInterrompido pelo usuário")
            if links_eixo:
                df_parcial = pd.DataFrame(links_eixo)
                df_parcial = df_parcial[["eixo", "componente", "tipo", "link"]]
                df_parcial.to_excel(f"referencias_{eixo_nome}_PARCIAL.xlsx", index=False)
            break
    
    print("\n" + "=" * 60)
    print(f"Fim: {datetime.now().strftime('%H:%M:%S')}")
    
    if todos_links:
        df_geral = pd.DataFrame(todos_links)
        df_geral = df_geral[["eixo", "componente", "tipo", "link"]]
        df_geral.to_excel("referencias_GERAL.xlsx", index=False)
        print(f"Planilha GERAL gerada: referencias_GERAL.xlsx")
        print(f"Total de links extraídos: {len(df_geral)}")
    else:
        print("Nenhum link foi encontrado.")
    
    print("=" * 60)
