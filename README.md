# processo-pdf-grok

Analisa um **processo integral em PDF**: confere a sequência das folhas e os IDs do PJe (`Num.`/`ID`), monta o índice das peças e pede à API do Grok um resumo que cita página e ID.

*A Python 3 CLI and library that checks page order and PJe document IDs in a full Brazilian case-file PDF, builds a pleading index, and optionally summarizes the file with the Grok API, citing IDs and pages.*

**Feito com Grok.**

O método espelha o modo como o escritório analisa processos integrais em PDF (texto por página, rodapé do PJe com `Num.`/`ID` e `Pág.`, conferência da sequência, índice das peças e citações no formato «ID …, p. …, PDF p. …»). Nenhum dado de cliente ou de processo real é publicado neste repositório. O PDF de exemplo é inteiramente fictício.

**O advogado sempre confere** o PDF original e este relatório. A ferramenta auxilia a conferência; não substitui a leitura dos autos.

## O que ela faz

1. **Extrai o texto de cada página** com `pypdf`. Se a página vier quase vazia e o `pdftotext` (poppler) estiver instalado, tenta essa alternativa. Páginas sem texto ou com pouco texto são marcadas como em branco ou ilegíveis, com sugestão de OCR.
2. **Confere a paginação e os IDs do PJe.** Lê o rodapé típico `Num. 12345678 - Pág. 2` (o número é o ID do documento), além de `Documento id`, `Número do documento`, `ID 12345678`, `fls. 123` e `Página 3 de 10`. Aponta:
   - páginas em branco ou ilegíveis;
   - páginas sem identificação PJe (`Num.`/`ID`);
   - lacunas, duplicatas e folhas fora de ordem **dentro de cada ID**;
   - conteúdo exatamente repetido entre páginas.
3. **Monta o índice das peças** por heurística (petição inicial, contestação, réplica, decisão, sentença, acórdão, intimação, certidão, procuração), com o ID do PJe e o intervalo de páginas do PDF e do documento.
4. **Resume com a API do Grok** (opcional), em [saídas estruturadas](https://docs.x.ai/docs/guides/structured-outputs) (`response_format` com JSON Schema), citando ID e página em cada ponto. Há modo offline `--mock`, que não chama a API.

A citação segue o padrão do escritório, por exemplo: `ID 88001001, p. 2, PDF p. 4` (ID do documento no PJe, página interna da peça e página do PDF).

## Início rápido

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Gera e analisa o processo fictício (sem chamar a API)
processo-pdf-grok --gerar-amostra examples/processo-ficticio.pdf
processo-pdf-grok examples/processo-ficticio.pdf --mock
processo-pdf-grok examples/processo-ficticio.pdf --json --mock
```

Já há uma amostra em [`examples/processo-ficticio.pdf`](examples/processo-ficticio.pdf) (18 páginas, com capa sem ID, lacuna na contestação, página em branco e sentença duplicada).

Para o resumo com a API do Grok:

```bash
export XAI_API_KEY="sua-chave"          # nunca grave a chave no código
export XAI_MODEL="grok-4.7"             # opcional; este é o padrão
processo-pdf-grok autos.pdf --resumo
```

A chave é lida só de `XAI_API_KEY` (ou do parâmetro `api_key` na biblioteca). O modelo vem de `XAI_MODEL` e o endereço-base, se preciso, de `XAI_API_BASE` (padrão `https://api.x.ai/v1`).

## Exemplo de saída

Trecho do relatório do PDF fictício (`--mock`):

```
ANÁLISE DE PROCESSO INTEGRAL EM PDF
Arquivo: examples/processo-ficticio.pdf
Páginas do PDF: 18

1. VERIFICAÇÃO DE PÁGINAS
- [sem_id] PDF p. 1 não traz identificação PJe (Num./ID).
- [sem_id] PDF p. 2 não traz identificação PJe (Num./ID).
- [em_branco] ID 88001000, p. 1, PDF p. 9 parece em branco …
- [lacuna] ID 88001002: lacuna na paginação do documento (p. 3 ausente entre p. 1 e p. 4).
- [duplicata_numeracao] ID 88001006, p. 1 aparece mais de uma vez (PDF p. 14, PDF p. 15).
- [conteudo_duplicado] Conteúdo exatamente repetido em ID 88001006, p. 1, PDF p. 14, …

2. ÍNDICE DAS PEÇAS
- Certidão — sem Num./ID; PDF pp. 1-2
- Petição inicial — Num. 88001001; ID 88001001, pp. 1-3, PDF pp. 3-5
- Contestação — Num. 88001002; ID 88001002, pp. 1-4, PDF pp. 6-8
- Réplica — Num. 88001003; ID 88001003, pp. 1-2, PDF pp. 10-11
- Procuração — Num. 88001004; ID 88001004, p. 1, PDF p. 12
- Decisão — Num. 88001005; ID 88001005, p. 1, PDF p. 13
- Sentença — Num. 88001006; ID 88001006, p. 1, PDF pp. 14-15
- Acórdão — Num. 88001007; ID 88001007, p. 1, PDF p. 16
- Intimação — Num. 88001008; ID 88001008, p. 1, PDF p. 17
- Certidão — Num. 88001009; ID 88001009, p. 1, PDF p. 18

3. RESUMO (Grok)
…
```

Com `--json`, o mesmo conteúdo vem estruturado (páginas, verificação, índice, resumo e avisos).

## Arquitetura

```
PDF  →  extração (pypdf, com pdftotext se faltar texto)
     →  identificadores PJe (Num./ID, Pág., fls., Página X de Y, assinatura)
     →  verificação (lacunas, duplicatas, ordem, páginas em branco, conteúdo repetido)
     →  índice heurístico das peças (um ID do PJe = uma peça)
     →  relatório em texto ou JSON
     →  [opcional] API do Grok (POST /v1/chat/completions,
         response_format json_schema, modelo XAI_MODEL)
```

O modo `--mock` percorre o mesmo caminho e devolve um JSON no mesmo schema, sem rede. A biblioteca expõe `analisar()`, `extrair_paginas()`, `verificar_paginas()` e `montar_indice()`.

Tratamento da API: tempo limite, novas tentativas em HTTP 429 e 5xx, erros claros (`GrokConfigError`, `GrokTimeoutError`, `GrokAPIError`) e redação da chave em qualquer mensagem de erro.

## Limites

- PDFs só digitalizados (imagem, sem camada de texto) exigem OCR externo; a ferramenta apenas aponta a página e sugere o OCR.
- A classificação das peças é heurística e pode errar o tipo; o ID e as páginas, quando o rodapé está legível, são os dados mais confiáveis.
- O resumo do Grok pode falhar ou inventar detalhes: o prompt e o schema pedem citação de ID e página e proíbem inventar fatos, mas **o advogado sempre confere**.
- Processos muito longos não são enviados página a página à API: vai um inventário das peças, os achados da conferência e trechos das páginas principais.
- Não há garantia de que todo export do PJe use o mesmo rodapé; padrões adicionais (`Documento id`, `fls.`, `Página X de Y`) são reconhecidos, mas layouts diferentes podem ficar sem ID.

## LGPD e uso responsável

Um processo integral contém dados pessoais, às vezes sensíveis. Use a ferramenta em ambiente controlado, evite publicar autos e só envie trechos à API do Grok (`--resumo`) se houver base legal, minimização e um contrato adequado com o provedor. A amostra deste repositório é fictícia de propósito. Este software é oferecido “como está”, nos termos da licença MIT; não é aconselhamento jurídico.

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest -q
```

Os testes rodam offline, sem chave da API. O arquivo `.github/workflows/ci.yml` (pytest em Python 3.11 e 3.13) está pronto no código local; publicá-lo no GitHub exige o escopo `workflow` na autorização do `gh`.

Licença: [MIT](LICENSE). Autor: Rafael Carvalho-Alves.
