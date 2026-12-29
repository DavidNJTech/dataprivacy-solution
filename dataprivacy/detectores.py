"""Detectores de dados pessoais angolanos para o Presidio."""
from __future__ import annotations

import re

from presidio_analyzer import EntityRecognizer, Pattern, PatternRecognizer, RecognizerResult

LINGUA = "pt"


def so_digitos(v: str) -> str:
    return re.sub(r"\D", "", v)


def nba_valido(nba: str) -> bool:
    """NBA (21 algarismos): os 2 últimos são controlo Módulo 97-10 (Aviso BNA 6/15)."""
    return len(nba) == 21 and nba.isdigit() and int(nba) % 97 == 1


def iban_ao_valido(iban: str) -> bool:
    v = re.sub(r"[\s.\-]", "", iban).upper()
    if not re.fullmatch(r"AO\d{23}", v):
        return False
    # ISO 13616: A=10, O=24
    return int(v[4:] + "1024" + v[2:4]) % 97 == 1 and nba_valido(v[4:])


class BIAngola(PatternRecognizer):
    """Bilhete de Identidade (e NIF de cidadão): 9 algarismos + 2 letras + 3 algarismos.

    Não há dígito de controlo público, por isso a confiança vem do formato, que é raro.
    """

    def __init__(self):
        super().__init__(
            supported_entity="AO_BI",
            supported_language=LINGUA,
            patterns=[
                Pattern("bi", r"\b\d{9}[A-Z]{2}\d{3}\b", 0.85),
                Pattern("bi_espacos", r"\b\d{3}[ .]?\d{3}[ .]?\d{3}[ .\-]?[A-Z]{2}[ .\-]?\d{3}\b", 0.6),
            ],
            context=["bi", "bilhete", "identidade", "nif", "contribuinte"],
        )


class NIFAngola(PatternRecognizer):
    """NIF de 10 algarismos: empresas (observado a começar por 5) e estrangeiros.

    Sem dígito de controlo público: precisa de contexto para passar o limiar.
    """

    def __init__(self):
        super().__init__(
            supported_entity="AO_NIF",
            supported_language=LINGUA,
            patterns=[
                Pattern("nif_empresa", r"(?<![\d+])5\d{9}(?!\d)", 0.3),
                Pattern("nif_outro", r"(?<![\d+])\d{10}(?!\d)", 0.1),
            ],
            context=["nif", "contribuinte", "fiscal"],
        )


class IBANAngola(PatternRecognizer):
    def __init__(self):
        super().__init__(
            supported_entity="AO_IBAN",
            supported_language=LINGUA,
            patterns=[Pattern("iban", r"\bAO\d{2}(?:[ .\-]?\d){21}(?!\d)", 0.45)],
            context=["iban", "conta", "transferência"],
        )

    def validate_result(self, pattern_text: str):
        # Um IBAN com erro de digitação continua a ser dado pessoal:
        # não o descarta, apenas não lhe dá confiança máxima.
        return True if iban_ao_valido(pattern_text) else None


class NBAAngola(PatternRecognizer):
    """Número Bancário Angolano (21 algarismos), só quando o controlo está certo."""

    def __init__(self):
        super().__init__(
            supported_entity="AO_NBA",
            supported_language=LINGUA,
            patterns=[Pattern("nba", r"(?<![\dA-Za-z])\d(?:[ .\-]?\d){20}(?!\d)", 0.3)],
            context=["nba", "nib", "conta"],
        )

    def validate_result(self, pattern_text: str):
        return nba_valido(so_digitos(pattern_text))


class TelefoneAngola(PatternRecognizer):
    def __init__(self):
        s = r"[ .\-]?"
        super().__init__(
            supported_entity="AO_TELEFONE",
            supported_language=LINGUA,
            patterns=[
                Pattern("com_244", rf"(?<!\d)(?:\+|00)244{s}[29]\d{{2}}{s}\d{{3}}{s}\d{{3}}(?!\d)", 0.9),
                Pattern("movel_sep", r"(?<![\d+])9\d{2}[ .\-]\d{3}[ .\-]\d{3}(?![\d])", 0.6),
                Pattern("movel", r"(?<![\d+A-Za-z])9[1-9]\d{7}(?![\dA-Za-z])", 0.4),
                Pattern("fixo", r"(?<![\d+A-Za-z])2\d{2}[ .\-]?\d{3}[ .\-]?\d{3}(?![\dA-Za-z])", 0.1),
            ],
            context=["telefone", "telemóvel", "tel", "contacto", "whatsapp", "ligar", "número", "terminal"],
        )


class Email(PatternRecognizer):
    """O detector de origem do Presidio descarrega uma lista de domínios da internet.
    Este funciona sem rede, para que a ferramenta corra isolada."""

    def __init__(self):
        super().__init__(
            supported_entity="EMAIL_ADDRESS",
            supported_language=LINGUA,
            patterns=[Pattern("email", r"\b[\w.%+\-]+@(?:[\w\-]+\.)+[A-Za-z]{2,24}\b", 0.95)],
        )


class DataNascimento(PatternRecognizer):
    """Só datas ligadas a nascimento; as outras datas não interessam aqui."""

    def __init__(self):
        super().__init__(
            supported_entity="DATA_NASCIMENTO",
            supported_language=LINGUA,
            patterns=[
                Pattern(
                    "nasc",
                    r"(?:(?<=nascimento: )|(?<=nascimento )|(?<=nascido a )|(?<=nascida a )|(?<=nascido em )|(?<=nascida em ))"
                    r"\d{1,2}[/\-.]\d{1,2}[/\-.]\d{4}\b",
                    0.85,
                )
            ],
        )


class MoradaAngola(PatternRecognizer):
    def __init__(self):
        super().__init__(
            supported_entity="MORADA",
            supported_language=LINGUA,
            patterns=[
                Pattern(
                    "via",
                    r"\b(?:Rua|Avenida|Av\.|Travessa|Largo|Bairro|Urbanização|Condomínio)\s+"
                    r"(?:d[aeo]s?\s+)?[A-ZÀ-Ý0-9][\wÀ-ÿ]*(?:\s+(?:d[aeo]s?\s+)?[A-ZÀ-Ý][\wÀ-ÿ]*){0,4}"
                    r"(?:,?\s*(?:n\.?\s?[ºo°]\.?|casa|prédio|apto\.?)\s*\d+\w?)*",
                    0.6,
                )
            ],
            global_regex_flags=re.MULTILINE,  # as maiúsculas contam
        )


# Nomes próprios e apelidos frequentes em Angola. Lista curta e editável:
# serve para apanhar nomes que o modelo de português confunde com lugares.
NOMES = set(
    """
Adão Afonso Alberto Alexandre Amélia Ana Anacleto André Ângela António Armando Artur Augusto Bento Bernardo
Carlos Catarina Celeste Celestino Conceição Cristina Daniel David Delfina Deolinda Desidério Domingas Domingos
Eduardo Elisa Elsa Emília Engrácia Ernesto Esperança Eugénia Eva Fátima Feliciano Fernando Filomena Filipe Francisca
Francisco Gaspar Graça Guilhermina Helena Henrique Inês Isabel Isaías Jacinto Joana João Joaquim Jorge José Josefa
Josina Júlia Júlio Kiluanji Laurinda Lourenço Lúcia Luís Luísa Luzia Madalena Manuel Marcelina Margarida Maria
Mariana Mário Marta Mateus Miguel Moisés Nádia Nelson Njinga Nzinga Osvaldo Paulina Paulo Pedro Rita Rosa Rui
Samuel Sara Sebastião Simão Sofia Suzana Teresa Tomás Valentina Vasco Victorino Vitória Yola Zacarias
""".split()
)
APELIDOS = set(
    """
Bumba Cassoma Cassule Catumbela Chilala Chipenda Chitunda Chivukuvuku Dembo Dala Epalanga Gaspar Hossi Kalandula
Kalunga Kambundo Kapita Kassanje Katumbo Kiala Kianda Kilamba Kimbamba Kissanga Lukamba Lukoki Lussati Mabiala
Makiese Malungo Mavinga Mbala Mbumba Mbemba Miguel Muanza Mulemba Mussunda Ndala Ndongala Ndombele Neto Ngola
Ngonga Ngunza Nsimba Nzau Nzuzi Paím Pacavira Quissanga Sacaia Samba Sambongo Sapalo Savimbi Sayovo Sebastião
Tchissola Tchivinda Tchiyaka Tyova Vunge Vunda Wassuka Zau Zola Zongo
""".split()
)
# Antes de um nome destes, trata-se de lugar ou instituição.
_NAO_PESSOA = {
    "rua", "avenida", "av", "travessa", "largo", "bairro", "hospital", "escola", "aeroporto", "município",
    "província", "estádio", "universidade", "instituto", "banco", "empresa", "praça", "colégio", "clínica",
    "maternidade", "igreja", "centro", "complexo", "ponte", "distrito", "comuna", "fundação",
}
_LIGACAO = {"de", "da", "do", "dos", "das", "e"}


class NomeAngola(EntityRecognizer):
    """Sequências de 2 a 6 palavras com maiúscula que incluam um nome conhecido."""

    _token = re.compile(r"[A-Za-zÀ-ÿ'’]+")

    def __init__(self):
        super().__init__(supported_entities=["PERSON"], supported_language=LINGUA, name="NomeAngola")

    def load(self):
        pass

    def analyze(self, text, entities, nlp_artifacts=None):
        toks = [(m.group(), m.start(), m.end()) for m in self._token.finditer(text)]
        res, i = [], 0
        while i < len(toks):
            if not toks[i][0][0].isupper() or toks[i][0].lower() in _NAO_PESSOA:
                # salta a sequência que vem depois de "Rua", "Hospital", etc.
                if toks[i][0].lower() in _NAO_PESSOA:
                    i = self._fim(text, toks, i + 1)
                else:
                    i += 1
                continue
            j = self._fim(text, toks, i)
            grupo = [t for t in toks[i:j] if t[0].lower() not in _LIGACAO]
            formas = {t[0].capitalize() for t in grupo}
            conhecidos = len([f for f in formas if f in NOMES or f in APELIDOS])
            if 2 <= len(grupo) <= 6 and conhecidos:
                for p in self._pessoas(toks[i:j]):
                    res.append(RecognizerResult("PERSON", p[0][1], p[-1][2], 0.9 if conhecidos > 1 else 0.7))
            i = max(j, i + 1)
        return res

    @staticmethod
    def _fim(text, toks, i):
        """Índice a seguir à última palavra da sequência de maiúsculas que começa em i."""
        j, ultimo = i, i
        while j < len(toks):
            if j > i and text[toks[j - 1][2]:toks[j][1]].strip(" ") != "":
                break
            if toks[j][0][0].isupper():
                ultimo = j + 1
            elif toks[j][0].lower() not in _LIGACAO:
                break
            j += 1
        return ultimo

    @staticmethod
    def _pessoas(toks):
        """"Ana Neto e Rui Zau" são duas pessoas; "Rui Costa e Silva" é uma.

        Basta uma ser conhecida para ambas contarem: descartar a outra seria deixá-la exposta.
        """
        partes = [[]]
        for t in toks:
            if t[0].lower() == "e":
                partes.append([])
            else:
                partes[-1].append(t)
        if all(sum(t[0][0].isupper() for t in p) >= 2 for p in partes):
            return partes
        return [toks]


def todos():
    return [
        BIAngola(), NIFAngola(), IBANAngola(), NBAAngola(), TelefoneAngola(),
        Email(), DataNascimento(), MoradaAngola(), NomeAngola(),
    ]
