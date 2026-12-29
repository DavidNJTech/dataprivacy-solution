"""Motor de análise e mascaramento."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass
from functools import lru_cache

from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import (
    CreditCardRecognizer, IbanRecognizer, IpRecognizer, SpacyRecognizer,
)
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig, RecognizerResult as Trecho

from . import detectores
from .ficticios import Ficticios

LIMIAR = 0.4
MODOS = ("parcial", "etiqueta", "ficticio", "pseudonimo", "cofre")

ROTULOS = {
    "PERSON": "Nome", "AO_BI": "Bilhete de Identidade", "AO_NIF": "NIF", "AO_IBAN": "IBAN",
    "AO_NBA": "Conta bancária", "AO_TELEFONE": "Telefone", "EMAIL_ADDRESS": "E-mail",
    "CREDIT_CARD": "Cartão", "IBAN_CODE": "IBAN estrangeiro", "IP_ADDRESS": "Endereço IP",
    "DATA_NASCIMENTO": "Data de nascimento", "MORADA": "Morada",
}
ETIQUETAS = {
    "PERSON": "NOME", "AO_BI": "BI", "AO_NIF": "NIF", "AO_IBAN": "IBAN", "AO_NBA": "CONTA",
    "AO_TELEFONE": "TELEFONE", "EMAIL_ADDRESS": "EMAIL", "CREDIT_CARD": "CARTAO", "IBAN_CODE": "IBAN",
    "IP_ADDRESS": "IP", "DATA_NASCIMENTO": "NASCIMENTO", "MORADA": "MORADA",
}


@dataclass(frozen=True)
class Achado:
    entidade: str
    inicio: int
    fim: int
    confianca: float


@lru_cache(maxsize=1)
def analisador() -> AnalyzerEngine:
    nlp = NlpEngineProvider(
        nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "pt", "model_name": "pt_core_news_md"}],
            "ner_model_configuration": {
                "model_to_presidio_entity_mapping": {"PER": "PERSON"},
                "labels_to_ignore": ["LOC", "ORG", "MISC"],
                "default_score": 0.6,
            },
        }
    ).create_engine()
    reg = RecognizerRegistry(supported_languages=["pt"])
    for r in detectores.todos():
        reg.add_recognizer(r)
    reg.add_recognizer(SpacyRecognizer(supported_language="pt", supported_entities=["PERSON"]))
    for cls in (CreditCardRecognizer, IbanRecognizer, IpRecognizer):
        reg.add_recognizer(cls(supported_language="pt"))
    return AnalyzerEngine(registry=reg, nlp_engine=nlp, supported_languages=["pt"])


# "A Nzinga Mbala", "IBAN de Nzinga Mbala": estas palavras não fazem parte do nome
_ANTES_DO_NOME = re.compile(
    r"(?:(?:[AO]s?|IBAN|NBA|NIF|BI|ATM|Clientes?|Senhora?|Sra?\.?|Dra?\.?)\s+(?:d[aeo]\s+)?)+(?=\S+\s+\S)")


def _palavra_solta(texto: str, r) -> bool:
    """O modelo toma muitas vezes a primeira palavra da frase por um nome ("Atraso na resposta").

    Descarta só quando é uma única palavra, abre a frase e não está na lista de nomes.
    """
    v = texto[r.start:r.end].strip()
    return (r.entity_type == "PERSON" and " " not in v and v not in detectores.NOMES | detectores.APELIDOS
            and re.search(r"(^|[.!?:\n])\s*$", texto[:r.start]) is not None and texto[r.end:].strip(" .") != "")


def analisar(texto: str, limiar: float = LIMIAR, contexto: list[str] | None = None) -> list[Achado]:
    """Devolve achados sem sobreposições, por ordem de posição."""
    if not texto or not texto.strip():
        return []
    brutos = analisador().analyze(texto, language="pt", score_threshold=limiar, context=contexto)
    brutos = [r for r in brutos if not _palavra_solta(texto, r)]
    for r in brutos:
        if r.entity_type == "PERSON" and (m := _ANTES_DO_NOME.match(texto[r.start:r.end])):
            r.start += m.end()
    # ganha a maior confiança; em empate, o detector angolano e depois o trecho maior
    brutos.sort(key=lambda r: (-r.score, not r.entity_type.startswith("AO_"), -(r.end - r.start)))
    aceites: list[Achado] = []
    for r in brutos:
        if all(r.end <= a.inicio or r.start >= a.fim for a in aceites):
            aceites.append(Achado(r.entity_type, r.start, r.end, round(r.score, 2)))
    return sorted(aceites, key=lambda a: a.inicio)


# --- mascaramento -----------------------------------------------------------

def _estrelas(v: str, manter_ini: int, manter_fim: int) -> str:
    """Mascara letras e algarismos, mantendo separadores e as pontas pedidas."""
    pos = [i for i, c in enumerate(v) if c.isalnum()]
    if len(pos) <= manter_ini + manter_fim:
        return "*" * len(v)
    ver = set(pos[:manter_ini]) | set(pos[len(pos) - manter_fim:] if manter_fim else [])
    return "".join(c if i in ver or not c.isalnum() else "*" for i, c in enumerate(v))


def mascara_parcial(entidade: str, v: str) -> str:
    if entidade == "PERSON":
        return re.sub(r"[^\W\d_]+", lambda m: m.group() if m.group().lower() in {"de", "da", "do", "dos", "das", "e"}
                      else m.group()[0] + "***", v)
    if entidade == "EMAIL_ADDRESS" and "@" in v:
        u, d = v.rsplit("@", 1)
        return f"{u[0]}***@{d}"
    if entidade == "AO_TELEFONE":
        n = len(detectores.so_digitos(v))
        return _estrelas(v, n - 6 if n >= 9 else 0, 0)
    if entidade in ("AO_IBAN", "AO_NBA", "IBAN_CODE", "CREDIT_CARD"):
        return _estrelas(v, 4 if entidade.endswith(("IBAN", "CODE")) else 0, 4)
    if entidade in ("AO_BI", "AO_NIF"):
        return _estrelas(v, 0, 3)
    if entidade == "DATA_NASCIMENTO":
        ano = re.search(r"\d{4}", v)
        return f"**/**/{ano.group()}" if ano else "**/**/****"
    return f"<{ETIQUETAS.get(entidade, entidade)}>"


def _normalizar(entidade: str, v: str) -> str:
    if entidade == "AO_TELEFONE":
        return detectores.so_digitos(v)[-9:]
    if entidade in ("PERSON", "MORADA"):
        return " ".join(v.lower().split())
    return re.sub(r"[\s.\-]", "", v).upper() if entidade != "EMAIL_ADDRESS" else v.lower()


class Mascarador:
    """Aplica um modo a valores e textos.

    parcial     J*** S***          legível, irreversível na prática mas ainda dado pessoal
    etiqueta    <NOME>             remove o valor
    ficticio    Ana Zau            troca por dados inventados com o mesmo formato
    pseudonimo  NOME_a1b2c3d4e5    HMAC com chave: o mesmo valor dá sempre o mesmo código
    cofre       <NOME_1>           reversível com o mapa em `cofre`
    """

    def __init__(self, modo: str = "parcial", chave: str | None = None):
        if modo not in MODOS:
            raise ValueError(f"Modo desconhecido: {modo}. Usa um de {', '.join(MODOS)}.")
        if modo == "pseudonimo" and (not chave or len(chave) < 16):
            raise ValueError("O modo pseudonimo precisa de uma chave com pelo menos 16 caracteres.")
        self.modo, self.chave = modo, (chave or "").encode()
        self.cofre: dict[str, str] = {}
        self._vistos: dict[tuple[str, str], str] = {}
        self._n: dict[str, int] = {}
        # sem chave, os substitutos mudam a cada utilização e não podem ser recalculados
        self._ficticios = Ficticios(self.chave or secrets.token_bytes(32))

    def valor(self, entidade: str, v: str) -> str:
        et = ETIQUETAS.get(entidade, entidade)
        if self.modo == "parcial":
            return mascara_parcial(entidade, v)
        if self.modo == "etiqueta":
            return f"<{et}>"
        if self.modo == "ficticio":
            return self._ficticios.valor(entidade, _normalizar(entidade, v), v)
        if self.modo == "pseudonimo":
            msg = f"{et}|{_normalizar(entidade, v)}".encode()
            return f"{et}_{hmac.new(self.chave, msg, hashlib.sha256).hexdigest()[:10]}"
        k = (et, v)
        if k not in self._vistos:
            self._n[et] = self._n.get(et, 0) + 1
            self._vistos[k] = f"<{et}_{self._n[et]}>"
            self.cofre[self._vistos[k]] = v
        return self._vistos[k]

    def texto(self, texto: str, achados: list[Achado] | None = None) -> str:
        achados = analisar(texto) if achados is None else achados
        if not achados:
            return texto
        if self.modo == "cofre":  # numera pela ordem de leitura
            for a in achados:
                self.valor(a.entidade, texto[a.inicio:a.fim])
        ops = {
            e: OperatorConfig("custom", {"lambda": lambda v, e=e: self.valor(e, v)})
            for e in {a.entidade for a in achados}
        }
        trechos = [Trecho(a.entidade, a.inicio, a.fim, a.confianca) for a in achados]
        return _anonimizador().anonymize(texto, trechos, ops).text


@lru_cache(maxsize=1)
def _anonimizador() -> AnonymizerEngine:
    return AnonymizerEngine()


def repor(texto: str, cofre: dict[str, str]) -> str:
    """Repõe os valores originais numa resposta que use as etiquetas do cofre."""
    if not cofre:
        return texto
    return re.sub("|".join(re.escape(k) for k in sorted(cofre, key=len, reverse=True)), lambda m: cofre[m.group()], texto)
