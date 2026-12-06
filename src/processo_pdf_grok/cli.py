
"""Interface de linha de comando."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .client import GrokConfigError, GrokError
from .relatorio import analisar, formatar_json, formatar_texto


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="processo-pdf-grok",
        description=(
            "Analisa um processo integral em PDF: confere folhas e IDs do PJe, "
            "monta o índice das peças e, se pedido, resume com a API do Grok."
        ),
    )
    parser.add_argument(
        "pdf",
        nargs="?",
        help="Caminho do PDF do processo integral.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emite o relatório em JSON.",
    )
    parser.add_argument(
        "--incluir-texto",
        action="store_true",
        help="No JSON, inclui o texto extraído de cada página (sem rodapé).",
    )
    parser.add_argument(
        "--resumo",
        action="store_true",
        help="Pede à API do Grok um resumo e um índice em JSON Schema.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Gera o resumo offline, sem chamar a API (útil para testes).",
    )
    parser.add_argument(
        "--gerar-amostra",
        metavar="ARQUIVO",
        help="Gera um PDF de processo fictício (com lacuna e duplicata) e sai.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.gerar_amostra:
        from .amostra import gerar_amostra

        destino = gerar_amostra(args.gerar_amostra)
        print(f"Amostra fictícia gravada em {destino}")
        return 0
    if not args.pdf:
        _parser().print_help()
        return 2
    caminho = Path(args.pdf)
    try:
        relatorio = analisar(
            caminho,
            resumo=args.resumo or args.mock,
            mock=args.mock,
        )
    except FileNotFoundError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    except GrokConfigError as exc:
        print(f"erro de configuração: {exc}", file=sys.stderr)
        return 2
    except GrokError as exc:
        print(f"erro na API do Grok: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(formatar_json(relatorio, incluir_texto=args.incluir_texto))
    else:
        print(formatar_texto(relatorio), end="")
    return 0
