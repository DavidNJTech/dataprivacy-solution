"""Análise e mascaramento de ficheiros: csv, xlsx, docx, txt e pdf."""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from collections import Counter
from pathlib import Path

from .detectores import so_digitos
from .motor import Mascarador, analisar, mascara_parcial
from .risco import pontuar

EXTENSOES = {".csv", ".xlsx", ".docx", ".txt", ".pdf"}
AMOSTRA = 200


def _limpo(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    s = re.sub(r"([a-z0-9])([A-Z])|([A-Z])([A-Z][a-z])", r"\1\3 \2\4", s)  # DataNascimento -> Data Nascimento
    return " ".join(re.split(r"[^a-z0-9]+", s.lower())).strip()


# cabeçalho -> (entidade, forma que os valores devem ter)
_REGRAS = [
    (r"\b(data ?(de ?)?nasc\w*|dt ?nasc\w*|nascimento)\b", "DATA_NASCIMENTO", r"\d{1,4}[/\-.]\d{1,2}[/\-.]\d{1,4}.*"),
    (r"\b(e ?mail|correio electronico)\b", "EMAIL_ADDRESS", r"\S+@\S+"),
    (r"\b(telefone|telemovel|telef|tel|contacto|whatsapp)\b", "AO_TELEFONE", r"\+?[\d .\-]{9,18}"),
    (r"\b(bi|bilhete|n bi)\b", "AO_BI", r"(?i)\d{9}[a-z]{2}\d{3}"),
    (r"\b(iban)\b", "AO_IBAN", r"(?i)AO[\d .\-]{23,35}"),
    (r"\b(nba|nib)\b", "AO_NBA", r"[\d .\-]{21,30}"),
    (r"\b(nif|contribuinte)\b", "AO_NIF", r"(?i)\d{10}|\d{9}[a-z]{2}\d{3}"),
    (r"\b(morada|endereco|residencia)\b", "MORADA", r".*[A-Za-z].*"),
    (r"\b(nome ?completo|nome|titular|cliente|funcionario|colaborador|gestor)\b", "PERSON", r"[^\W\d_]+(?:[ '\-][^\W\d_]+)+"),
]
_NAO_NOME = re.compile(r"\b(produto|empresa|entidade|conta|ficheiro|agencia|balcao|servico|curso|id|cod\w*|tipo|"
                       r"categoria|provincia|municipio|pais|marca|artigo)\b")
# numa tabela destas, a coluna "Nome" não é o nome de uma pessoa
_TABELA_NAO_PESSOA = re.compile(r"\b(produto|empresa|agencia|balcao|servico|curso|categoria|provincia|municipio|pais|"
                                r"marca|artigo|fornecedor|moeda|departamento)(s|es)?\b")


def _coluna(cab: str, valores: list[str], tabela: str = "") -> str | None:
    """Classifica a coluna inteira pelo cabeçalho, confirmado pela forma dos valores."""
    c = _limpo(cab)
    am = [v for v in dict.fromkeys(valores) if v][:AMOSTRA]
    if not am:
        return None
    for rx, ent, forma in _REGRAS:
        if re.search(rx, c) and not (ent == "PERSON" and (
                _NAO_NOME.search(c) or _TABELA_NAO_PESSOA.search(_limpo(tabela)))):
            if sum(bool(re.fullmatch(forma, v.strip())) for v in am) >= 0.5 * len(am):
                return ent
    return None


def _precisa_analise(v: str) -> bool:
    """Evita correr o modelo em valores que não podem conter dados pessoais (montantes, sim/não)."""
    return len(v) > 4 and (bool(re.search(r"[^\W\d_]{2}", v)) or len(so_digitos(v)) >= 9)


class _Registo:
    def __init__(self):
        self.contagens: Counter = Counter()
        self.locais: dict[tuple[str, str], dict] = {}

    def junta(self, local, ent, valor):
        self.contagens[ent] += 1
        d = self.locais.setdefault((local, ent), {"local": local, "entidade": ent, "ocorrencias": 0,
                                                  "exemplo": mascara_parcial(ent, valor)})
        d["ocorrencias"] += 1


def _tabela(linhas: list[list], m: Mascarador, reg: _Registo, prefixo="") -> list[list]:
    """Mascara uma tabela com cabeçalho na primeira linha."""
    if not linhas:
        return linhas
    cab = [str(x or "") for x in linhas[0]]
    ncol = max(len(l) for l in linhas)
    txt = lambda x: "" if x is None else str(x)
    tipos = [_coluna(cab[i] if i < len(cab) else "", [txt(l[i]) for l in linhas[1:] if i < len(l)]) for i in range(ncol)]
    saida = [list(linhas[0])]
    cache: dict[tuple[int, str], tuple] = {}
    for l in linhas[1:]:
        nova = []
        for i, x in enumerate(l):
            v = txt(x)
            nome = prefixo + (cab[i] if i < len(cab) and cab[i] else f"Coluna {i + 1}")
            if not v.strip():
                nova.append(x)
            elif tipos[i]:
                ent = tipos[i]
                # o NIF de um cidadão é o número do BI
                if ent == "AO_NIF" and re.search(r"[A-Za-z]", v):
                    ent = "AO_BI"
                reg.junta(nome, ent, v)
                nova.append(m.valor(ent, v))
            elif _precisa_analise(v):
                if (i, v) not in cache:
                    ach = analisar(v, contexto=_limpo(cab[i]).split() if i < len(cab) else None)
                    cache[i, v] = (ach, m.texto(v, ach) if ach else x)
                ach, novo = cache[i, v]
                for a in ach:
                    reg.junta(nome, a.entidade, v[a.inicio:a.fim])
                nova.append(novo)
            else:
                nova.append(x)
        saida.append(nova)
    return saida


def _descodifica(b: bytes) -> str:
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252", errors="replace")


def _texto(t: str, local: str, m: Mascarador, reg: _Registo) -> str:
    ach = analisar(t)
    for a in ach:
        reg.junta(local, a.entidade, t[a.inicio:a.fim])
    return m.texto(t, ach)


def processar(nome: str, conteudo: bytes, m: Mascarador) -> tuple[dict, str, bytes]:
    """Devolve (relatório, nome do ficheiro mascarado, conteúdo mascarado)."""
    ext, reg = Path(nome).suffix.lower(), _Registo()
    base = Path(nome).stem + "_mascarado"
    avisos: list[str] = []
    if ext == ".csv":
        t = _descodifica(conteudo)
        try:
            sep = csv.Sniffer().sniff(t[:5000], delimiters=",;\t|").delimiter
        except csv.Error:
            sep = ";" if t[:5000].count(";") > t[:5000].count(",") else ","
        f = io.StringIO()
        csv.writer(f, delimiter=sep, lineterminator="\n").writerows(
            _tabela(list(csv.reader(io.StringIO(t), delimiter=sep)), m, reg))
        saida = f.getvalue().encode("utf-8-sig")
    elif ext == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(conteudo))
        for ws in wb.worksheets:
            linhas = [[c.value for c in r] for r in ws.iter_rows()]
            novas = _tabela(linhas, m, reg, f"{ws.title} / " if len(wb.worksheets) > 1 else "")
            for r, nl, ol in zip(ws.iter_rows(), novas, linhas):
                for c, n, o in zip(r, nl, ol):
                    if n is not o:
                        c.value = n
            if any(c.comment for r in ws.iter_rows() for c in r):
                avisos.append(f"A folha {ws.title} tem comentários, que não são analisados.")
        b = io.BytesIO(); wb.save(b); saida = b.getvalue()
    elif ext == ".docx":
        from docx import Document
        d = Document(io.BytesIO(conteudo))
        def pars(cont):
            yield from cont.paragraphs
            for tb in cont.tables:
                for row in tb.rows:
                    for cel in row.cells:
                        yield from pars(cel)
        partes = [("Corpo", d)] + [(n, p) for s in d.sections for n, p in (("Cabeçalho", s.header), ("Rodapé", s.footer))]
        feitos = set()
        for local, cont in partes:
            for p in pars(cont):
                if id(p._p) in feitos or not p.text.strip():
                    continue
                feitos.add(id(p._p))
                novo = _texto(p.text, local, m, reg)
                if novo != p.text:
                    p.text = novo
        avisos.append("Em parágrafos mascarados, a formatação dentro da linha (negrito, links) perde-se.")
        b = io.BytesIO(); d.save(b); saida = b.getvalue()
    elif ext in (".txt", ".pdf"):
        if ext == ".pdf":
            from pypdf import PdfReader
            pags = [p.extract_text() or "" for p in PdfReader(io.BytesIO(conteudo)).pages]
            vazias = sum(not p.strip() for p in pags)
            if vazias:
                avisos.append(f"{vazias} página(s) sem texto, provavelmente digitalizadas. Não foram analisadas (sem OCR).")
            avisos.append("O resultado de um PDF é um ficheiro de texto.")
            saida = "\n\n".join(_texto(p, f"Página {i}", m, reg) for i, p in enumerate(pags, 1)).encode()
        else:
            saida = _texto(_descodifica(conteudo), "Texto", m, reg).encode()
        ext = ".txt"
    else:
        raise ValueError(f"Formato não suportado: {ext or 'sem extensão'}. Usa {', '.join(sorted(EXTENSOES))}.")
    rel = {
        "ficheiro": nome, "risco": pontuar(reg.contagens), "contagens": dict(reg.contagens.most_common()),
        "locais": sorted(reg.locais.values(), key=lambda d: -d["ocorrencias"]), "avisos": avisos,
    }
    return rel, base + ext, saida
