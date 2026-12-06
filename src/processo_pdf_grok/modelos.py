
"""Modelos da análise de um processo integral em PDF."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Pagina:
    """Uma página do PDF, com o texto e os identificadores do PJe."""

    pagina_pdf: int
    texto: str
    texto_sem_rodape: str
    id_documento: str | None = None
    pagina_documento: int | None = None
    folha: int | None = None
    pagina_de: tuple[int, int] | None = None
    assinado: str | None = None
    rotulo_pje: str | None = None
    caracteres_uteis: int = 0
    origem: str = "pypdf"
    em_branco: bool = False
    ilegivel: bool = False

    def citacao(self) -> str:
        """Citação no formato do escritório: «ID …, p. …, PDF p. …»."""
        return formatar_citacao(
            self.id_documento, self.pagina_documento, self.pagina_pdf
        )


def formatar_citacao(
    id_documento: str | None,
    pagina_documento: int | None,
    pagina_pdf: int,
) -> str:
    """Monta a citação usada na análise do escritório.

    Exemplos: ``ID 88001001, p. 2, PDF p. 6`` ou, sem ID, ``PDF p. 2``.
    """
    partes: list[str] = []
    if id_documento:
        partes.append(f"ID {id_documento}")
    if id_documento and pagina_documento is not None:
        partes.append(f"p. {pagina_documento}")
    partes.append(f"PDF p. {pagina_pdf}")
    return ", ".join(partes)


@dataclass
class AchadoVerificacao:
    """Um problema ou alerta encontrado na conferência das folhas."""

    tipo: str
    mensagem: str
    paginas_pdf: list[int] = field(default_factory=list)
    id_documento: str | None = None
    paginas_documento: list[int] = field(default_factory=list)

    def para_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Peca:
    """Uma peça do índice, identificada pelo ID do PJe e pelas páginas do PDF."""

    tipo: str
    titulo: str
    id_documento: str | None
    pagina_pdf_inicio: int
    pagina_pdf_fim: int
    pagina_documento_inicio: int | None = None
    pagina_documento_fim: int | None = None
    assinado: str | None = None
    confianca: float = 0.0
    rotulo_pje: str | None = None

    def citacao(self) -> str:
        if self.pagina_pdf_inicio == self.pagina_pdf_fim:
            pdf = f"PDF p. {self.pagina_pdf_inicio}"
        else:
            pdf = f"PDF pp. {self.pagina_pdf_inicio}-{self.pagina_pdf_fim}"
        partes: list[str] = []
        if self.id_documento:
            partes.append(f"ID {self.id_documento}")
            if (
                self.pagina_documento_inicio is not None
                and self.pagina_documento_fim is not None
            ):
                if self.pagina_documento_inicio == self.pagina_documento_fim:
                    partes.append(f"p. {self.pagina_documento_inicio}")
                else:
                    partes.append(
                        f"pp. {self.pagina_documento_inicio}-{self.pagina_documento_fim}"
                    )
        partes.append(pdf)
        return ", ".join(partes)

    def para_dict(self) -> dict[str, Any]:
        dados = asdict(self)
        dados["citacao"] = self.citacao()
        return dados


@dataclass
class Relatorio:
    """Resultado completo da análise."""

    arquivo: str
    total_paginas: int
    paginas: list[Pagina]
    verificacao: list[AchadoVerificacao]
    indice: list[Peca]
    resumo: dict[str, Any] | None = None
    avisos: list[str] = field(default_factory=list)

    def para_dict(self, *, incluir_texto: bool = False) -> dict[str, Any]:
        paginas_out: list[dict[str, Any]] = []
        for pagina in self.paginas:
            item = {
                "pagina_pdf": pagina.pagina_pdf,
                "id_documento": pagina.id_documento,
                "pagina_documento": pagina.pagina_documento,
                "folha": pagina.folha,
                "pagina_de": list(pagina.pagina_de) if pagina.pagina_de else None,
                "assinado": pagina.assinado,
                "rotulo_pje": pagina.rotulo_pje,
                "caracteres_uteis": pagina.caracteres_uteis,
                "origem": pagina.origem,
                "em_branco": pagina.em_branco,
                "ilegivel": pagina.ilegivel,
                "citacao": pagina.citacao(),
            }
            if incluir_texto:
                item["texto_sem_rodape"] = pagina.texto_sem_rodape
            paginas_out.append(item)
        return {
            "arquivo": self.arquivo,
            "total_paginas": self.total_paginas,
            "paginas": paginas_out,
            "verificacao": [item.para_dict() for item in self.verificacao],
            "indice": [peca.para_dict() for peca in self.indice],
            "resumo": self.resumo,
            "avisos": list(self.avisos),
        }
