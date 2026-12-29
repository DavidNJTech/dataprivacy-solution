"""Teste de anonimato (k-anonimato).

Tirar nomes e números não chega: a combinação de data de nascimento, município e profissão pode
apontar para uma só pessoa. Este módulo mede quantas pessoas ficam sozinhas no seu grupo e procura
a menor perda de detalhe que as volta a misturar com outras.
"""
from __future__ import annotations

import csv
import io
import re
from collections import Counter
from itertools import islice, product
from pathlib import Path

from .ficheiros import _coluna, _descodifica, _limpo

K = 5              # tamanho mínimo de grupo usado como referência
TOLERANCIA = 0.05  # parte das pessoas que pode ficar abaixo de K, para ser retirada da cópia
MAX_LINHAS = 50_000

_QUASE = re.compile(
    r"\b(nasc\w*|nascimento|idade|sexo|genero|municipio|provincia|bairro|comuna|distrito|cidade|localidade|"
    r"profissao|ocupacao|cargo|funcao|estado civil|nacionalidade|naturalidade|escolaridade|habilitac\w*|"
    r"agencia|balcao|departamento|empregador)\b")
_DATA = re.compile(r"^\s*(?:(\d{4})[/\-.]\d{1,2}[/\-.]\d{1,2}|\d{1,2}[/\-.]\d{1,2}[/\-.](\d{4}))")
NIVEIS = {
    "data": ["Data completa", "Só o ano", "Década", "Retirar"],
    "idade": ["Idade exacta", "Faixa de 10 anos", "Retirar"],
    "categoria": ["Manter", "Retirar"],
}


def ler_tabela(nome: str, conteudo: bytes) -> tuple[list[str], list[list[str]]]:
    ext = Path(nome).suffix.lower()
    if ext == ".csv":
        t = _descodifica(conteudo)
        try:
            sep = csv.Sniffer().sniff(t[:5000], delimiters=",;\t|").delimiter
        except csv.Error:
            sep = ";" if t[:5000].count(";") > t[:5000].count(",") else ","
        linhas = list(csv.reader(io.StringIO(t), delimiter=sep))
    elif ext == ".xlsx":
        from openpyxl import load_workbook
        ws = load_workbook(io.BytesIO(conteudo), read_only=True, data_only=True).worksheets[0]
        linhas = [["" if c is None else str(c) for c in l] for l in ws.iter_rows(values_only=True)]
    else:
        raise ValueError("O teste de anonimato precisa de uma tabela em CSV ou Excel.")
    linhas = [l for l in linhas if any(str(c).strip() for c in l)]
    if len(linhas) < 3:
        raise ValueError("A tabela precisa de um cabeçalho e de pelo menos duas pessoas.")
    if len(linhas) - 1 > MAX_LINHAS:
        raise ValueError(f"O teste aceita até {MAX_LINHAS} linhas.")
    n = len(linhas[0])
    cab, vistos = [], Counter()
    for i, c in enumerate(linhas[0]):
        c = c.strip() or f"Coluna {i + 1}"
        vistos[c] += 1
        cab.append(c if vistos[c] == 1 else f"{c} ({vistos[c]})")
    return cab, [(l + [""] * n)[:n] for l in linhas[1:]]


def generalizar(tipo: str, nivel: int, v: str) -> str:
    v = v.strip()
    if nivel == 0 or not v:
        return v
    if nivel == len(NIVEIS[tipo]) - 1:
        return "*"
    if tipo == "data":
        m = _DATA.match(v)
        if not m:
            return "*"  # data ilegível: não a deixa passar inteira
        ano = m[1] or m[2]
        return ano if nivel == 1 else f"{ano[:3]}0-{ano[:3]}9"
    d = int(float(v.replace(",", "."))) // 10 * 10
    return f"{d}-{d + 9}"


def _tipo(cab: str, valores: list[str]) -> str:
    am = [v for v in valores[:500] if v.strip()]
    if am and sum(bool(_DATA.match(v)) for v in am) >= 0.8 * len(am):
        return "data"
    if am and "idade" in _limpo(cab).split() and all(re.fullmatch(r"\s*\d{1,3}([.,]0+)?\s*", v) for v in valores if v.strip()):
        return "idade"
    return "categoria"


class Teste:
    def __init__(self, nome: str, conteudo: bytes):
        self.cab, self.linhas = ler_tabela(nome, conteudo)
        self.directas, self.tipos, self.niveis = [], {}, {}
        for i, c in enumerate(self.cab):
            col = [l[i] for l in self.linhas]
            ent = _coluna(c, col)
            distintos = len({v.strip() for v in col if v.strip()})
            tipo = _tipo(c, col)
            # um código diferente em cada linha identifica a pessoa, tenha o nome que tiver
            codigo = distintos == len(self.linhas) and len(self.linhas) >= 10 and tipo == "categoria" and not _QUASE.search(_limpo(c))
            if (ent and ent != "DATA_NASCIMENTO") or codigo:
                self.directas.append(c)
                continue
            self.tipos[c] = tipo
            self.niveis[c] = 0 if _QUASE.search(_limpo(c)) else None  # None: não entra na conta

    def definir(self, niveis: dict) -> None:
        for c, n in niveis.items():
            if c in self.tipos and (n is None or (isinstance(n, int) and 0 <= n < len(NIVEIS[self.tipos[c]]))):
                self.niveis[c] = n

    def _activas(self):
        return [c for c in self.tipos if self.niveis[c] is not None]

    def _tamanhos(self, activas, niveis) -> list[int]:
        cols = []
        for c in activas:
            i, cache = self.cab.index(c), {}
            for l in self.linhas:
                if l[i] not in cache:
                    cache[l[i]] = generalizar(self.tipos[c], niveis[c], l[i])
            cols.append([cache[l[i]] for l in self.linhas])
        chaves = list(zip(*cols)) if cols else [()] * len(self.linhas)
        cont = Counter(chaves)
        return [cont[k] for k in chaves]

    def medir(self, niveis=None) -> dict:
        t = self._tamanhos(self._activas(), niveis or self.niveis)
        return {"pessoas": len(t), "unicas": sum(x == 1 for x in t), "expostas": sum(x < K for x in t), "grupos": t}

    def sugerir(self) -> dict | None:
        """A combinação com menos perda de detalhe em que quase todos ficam em grupos de K ou mais."""
        act = self._activas()
        if not act:
            return None
        opcoes = [range(len(NIVEIS[self.tipos[c]])) for c in act]
        perda = lambda comb: sum(n / (len(o) - 1) for n, o in zip(comb, opcoes))
        for comb in islice(sorted(islice(product(*opcoes), 20_000), key=perda), 600):
            t = self._tamanhos(act, dict(zip(act, comb)))
            if sum(x < K for x in t) <= TOLERANCIA * len(t):
                return dict(zip(act, comb))
        return None

    def relatorio(self) -> dict:
        m, s = self.medir(), self.sugerir()
        return {
            **m, "k": K, "directas": self.directas,
            "colunas": [{"nome": c, "niveis": NIVEIS[t], "nivel": self.niveis[c]} for c, t in self.tipos.items()],
            "sugestao": s and {"niveis": s, "expostas": self.medir({**self.niveis, **s})["expostas"]},
        }

    def copia(self) -> tuple[bytes, int]:
        """CSV sem identificadores, generalizado e sem as pessoas em grupos menores que K."""
        t = self._tamanhos(self._activas(), self.niveis)
        ficam = [c for c in self.tipos if self.niveis[c] is None or self.niveis[c] < len(NIVEIS[self.tipos[c]]) - 1]
        f = io.StringIO()
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(ficam)
        for l, n in zip(self.linhas, t):
            if n >= K:
                w.writerow([generalizar(self.tipos[c], self.niveis[c] or 0, l[self.cab.index(c)]) for c in ficam])
        return f.getvalue().encode("utf-8-sig"), sum(n < K for n in t)
