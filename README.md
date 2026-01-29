# 📚 Extrator e Filtro de Links de Referências Bibliográficas

Ferramenta para extrair links de referências bibliográficas de arquivos PDF e filtrar automaticamente apenas os que são documentos baixáveis (PDF, EPUB, DOC).

## 🎯 Objetivo

Automatizar a extração de URLs das seções de referências bibliográficas de documentos PDF e filtrar apenas os links que apontam para **livros e documentos digitais**, removendo:

- Páginas web (.html, .htm)
- Vídeos (YouTube, Vimeo)
- Imagens (Shutterstock, Pinterest)
- Redes sociais
- Blogs e artigos online
- Sites de software/ferramentas

## 🚀 Funcionalidades

### 1. Extração de Links (`extrair_links.py`)

- Lê PDFs de múltiplas pastas/eixos
- Extrai URLs das últimas páginas (seção de referências)
- Identifica padrão "Disponível em: [URL] Acesso"
- Exporta para planilha Excel organizada por eixo e componente

### 2. Filtro de Links (`filtrar_links.py`)

- **Fase 1:** Filtro rápido por padrões de URL
  - Identifica extensões de documento (.pdf, .epub, .doc)
  - Remove extensões web (.html, .htm, .php)
  - Bloqueia domínios de vídeo/imagem/redes sociais

- **Fase 2:** Verificação HTTP
  - Requisição HEAD para verificar Content-Type real
  - Identifica PDFs mesmo sem extensão na URL
  - Processamento paralelo para velocidade

## 📋 Pré-requisitos

```bash
pip install pdfplumber pandas requests openpyxl
```

## 💻 Como Usar

### Passo 1: Extrair links dos PDFs

1. Edite `extrair_links.py` e configure as pastas dos seus PDFs:

```python
PASTAS_EIXOS = {
    "EIXO_1": r"caminho/para/pasta/eixo1",
    "EIXO_2": r"caminho/para/pasta/eixo2",
}
```

2. Execute:

```bash
python extrair_links.py
```

3. Será gerado o arquivo `referencias_GERAL.xlsx`

### Passo 2: Filtrar apenas PDFs/documentos

1. Execute:

```bash
python filtrar_links.py
```

2. Serão gerados:
   - `Links das Referencias dos Componentes.xlsx` - Links válidos (PDFs)
   - `Links das Referencias Removidas dos Componentes.xlsx` - Links removidos

## 📊 Exemplo de Resultado

| Métrica | Quantidade |
|---------|------------|
| Links originais | 1974 |
| Links únicos | 854 |
| PDFs/documentos válidos | 104 |
| Links removidos | 750 |

## 🔧 Configurações

### Domínios Bloqueados

O filtro remove automaticamente links de:

- **Vídeos:** youtube.com, vimeo.com
- **Imagens:** shutterstock.com, pinterest.com, freepik.com
- **Redes Sociais:** instagram.com, facebook.com, linkedin.com
- **Ferramentas:** miro.com, figma.com, canva.com, notion.so

### Extensões Aceitas

- `.pdf` - Documentos PDF
- `.epub` - Livros digitais
- `.doc` / `.docx` - Documentos Word
- `.mobi` - Kindle

## 📁 Estrutura do Projeto

```
extractLinks/
├── extrair_links.py      # Extrai URLs dos PDFs
├── filtrar_links.py      # Filtra apenas documentos
└── README.md
```

## ⚙️ Tecnologias

- **Python 3.x**
- **pdfplumber** - Extração de texto de PDFs
- **pandas** - Manipulação de dados
- **requests** - Verificação HTTP
- **openpyxl** - Exportação Excel

## 📝 Licença

MIT License

## 👤 Autor

Desenvolvido para automatizar a curadoria de referências bibliográficas em projetos educacionais.
