import pandas as pd
import requests
from urllib.parse import urlparse
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

ARQUIVO_ENTRADA = "referencias_GERAL.xlsx"
ARQUIVO_SAIDA = "Links das Referencias dos Componentes.xlsx"
ARQUIVO_REMOVIDOS = "Links das Referencias Removidas dos Componentes.xlsx"

TIMEOUT = 10
MAX_THREADS = 15

EXTENSOES_DOCUMENTO = ['.pdf', '.epub', '.mobi', '.doc', '.docx']
EXTENSOES_WEB = ['.html', '.htm', '.aspx', '.php', '.jsp', '.asp']

DOMINIOS_BLOQUEADOS = [
    'youtube.com', 'youtu.be', 'vimeo.com',
    'shutterstock.com', 'istockphoto.com', 'gettyimages.com', 
    'unsplash.com', 'pexels.com', 'pixabay.com', 'freepik.com',
    'pinterest.com', 'pinterest.com.br',
    'instagram.com', 'facebook.com', 'twitter.com', 'x.com',
    'linkedin.com', 'tiktok.com',
    'miro.com', 'figma.com', 'canva.com', 'trello.com', 
    'notion.so', 'whimsical.com', 'lucidchart.com',
    'amazon.com.br', 'amazon.com', 'mercadolivre.com.br',
]


def tem_extensao_documento(url):
    url_lower = url.lower()
    for ext in EXTENSOES_DOCUMENTO:
        if ext in url_lower:
            return True
    return False


def tem_extensao_web(url):
    url_lower = url.lower()
    path = urlparse(url_lower).path
    for ext in EXTENSOES_WEB:
        if path.endswith(ext):
            return True
    return False


def dominio_bloqueado(url):
    url_lower = url.lower()
    for dominio in DOMINIOS_BLOQUEADOS:
        if dominio in url_lower:
            return True, dominio
    return False, ""


def verificar_content_type(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        response = requests.head(url, headers=headers, timeout=TIMEOUT, allow_redirects=True)
        content_type = response.headers.get('Content-Type', '').lower()
        
        if not content_type:
            response = requests.get(url, headers=headers, timeout=TIMEOUT, 
                                   allow_redirects=True, stream=True)
            content_type = response.headers.get('Content-Type', '').lower()
            response.close()
        
        if 'application/pdf' in content_type:
            return True, 'PDF', None
        elif 'application/epub' in content_type:
            return True, 'EPUB', None
        elif 'application/msword' in content_type or 'application/vnd.openxmlformats' in content_type:
            return True, 'DOC', None
        elif 'application/octet-stream' in content_type:
            if tem_extensao_documento(url):
                return True, 'documento', None
            return False, content_type, None
        else:
            return False, content_type, None
            
    except requests.exceptions.Timeout:
        return None, "", "Timeout"
    except requests.exceptions.ConnectionError:
        return None, "", "Conexão falhou"
    except Exception as e:
        return None, "", str(e)[:30]


def main():
    print("=" * 60)
    print("FILTRO DE LINKS - APENAS PDFs E DOCUMENTOS")
    print("=" * 60)
    
    if not os.path.exists(ARQUIVO_ENTRADA):
        print(f"Arquivo não encontrado: {ARQUIVO_ENTRADA}")
        return
    
    df = pd.read_excel(ARQUIVO_ENTRADA)
    total = len(df)
    print(f"\nCarregados {total} links")
    
    coluna_link = 'Link' if 'Link' in df.columns else 'link'
    if coluna_link not in df.columns:
        for col in df.columns:
            if 'link' in col.lower() or 'url' in col.lower():
                coluna_link = col
                break
    
    links_unicos = df[coluna_link].dropna().unique().tolist()
    print(f"Links únicos: {len(links_unicos)}")
    
    resultados = {}
    
    print("\nFase 1: Filtro rápido...")
    links_para_http = []
    
    for url in links_unicos:
        bloqueado, dominio = dominio_bloqueado(url)
        if bloqueado:
            resultados[url] = ('REMOVER', f'Domínio bloqueado: {dominio}', '')
            continue
        
        if tem_extensao_documento(url):
            resultados[url] = ('PDF', 'Extensão documento', '')
            continue
        
        if tem_extensao_web(url):
            resultados[url] = ('REMOVER', 'Página web', '')
            continue
        
        links_para_http.append(url)
    
    pdfs_fase1 = sum(1 for r in resultados.values() if r[0] == 'PDF')
    removidos_fase1 = sum(1 for r in resultados.values() if r[0] == 'REMOVER')
    print(f"   PDFs identificados: {pdfs_fase1}")
    print(f"   Removidos: {removidos_fase1}")
    print(f"   Para verificar HTTP: {len(links_para_http)}")
    
    print(f"\nFase 2: Verificando Content-Type ({len(links_para_http)} links)...")
    
    pdfs_http = 0
    removidos_http = 0
    erros = 0
    
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        futures = {executor.submit(verificar_content_type, url): url for url in links_para_http}
        
        for i, future in enumerate(as_completed(futures), 1):
            url = futures[future]
            try:
                eh_pdf, content_type, erro = future.result()
                
                if erro:
                    resultados[url] = ('ERRO', erro, '')
                    erros += 1
                elif eh_pdf:
                    resultados[url] = ('PDF', f'Content-Type: {content_type}', content_type)
                    pdfs_http += 1
                else:
                    resultados[url] = ('REMOVER', 'Não é PDF/documento', content_type)
                    removidos_http += 1
                
                if i % 50 == 0 or i == len(links_para_http):
                    elapsed = time.time() - start_time
                    print(f"   Progresso: {i}/{len(links_para_http)} ({elapsed:.1f}s)")
                    
            except Exception as e:
                resultados[url] = ('ERRO', str(e)[:30], '')
                erros += 1
    
    print(f"\n   PDFs encontrados: {pdfs_http}")
    print(f"   Removidos: {removidos_http}")
    print(f"   Erros: {erros}")
    
    df['_status'] = df[coluna_link].map(lambda x: resultados.get(x, ('ERRO', 'Não processado', ''))[0])
    df['_motivo'] = df[coluna_link].map(lambda x: resultados.get(x, ('ERRO', 'Não processado', ''))[1])
    
    df_pdf = df[df['_status'] == 'PDF'].drop(columns=['_status', '_motivo'])
    df_removidos = df[df['_status'] != 'PDF']
    
    df_pdf.to_excel(ARQUIVO_SAIDA, index=False)
    df_removidos.to_excel(ARQUIVO_REMOVIDOS, index=False)
    
    total_pdfs = pdfs_fase1 + pdfs_http
    
    print("\n" + "=" * 60)
    print("RESULTADO FINAL")
    print("=" * 60)
    print(f"Total de linhas originais: {total}")
    print(f"Links únicos analisados: {len(links_unicos)}")
    print(f"Links PDF/documento: {total_pdfs} únicos")
    print(f"Linhas finais: {len(df_pdf)}")
    print(f"Linhas removidas: {len(df_removidos)}")
    print(f"\nArquivo final: {ARQUIVO_SAIDA}")
    print(f"Removidos: {ARQUIVO_REMOVIDOS}")
    print("=" * 60)


if __name__ == "__main__":
    main()
