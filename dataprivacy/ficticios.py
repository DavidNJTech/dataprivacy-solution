"""Troca dados reais por dados inventados com o mesmo formato.

Os valores são escolhidos para não pertencerem a ninguém: banco 9999 no IBAN, série ZZ no BI,
domínio reservado example.com, prefixo 900 no telefone e o número de cartão público de teste.
"""
from __future__ import annotations

import hashlib
import hmac
import random
import re

from .detectores import APELIDOS, NOMES

_N, _A = sorted(NOMES), sorted(APELIDOS)


def _nas_posicoes(modelo: str, novos: str) -> str:
    """Põe os caracteres novos no lugar dos antigos, mantendo espaços, pontos e traços."""
    it = iter(novos)
    return "".join(next(it, "0") if c.isalnum() else c for c in modelo)


class Ficticios:
    """O mesmo valor recebe sempre o mesmo substituto, para as tabelas continuarem a cruzar."""

    def __init__(self, chave: bytes):
        self.chave = chave
        self._feitos: dict[tuple[str, str], str] = {}
        self._usados: set[str] = set()

    def valor(self, entidade: str, normal: str, original: str) -> str:
        k = (entidade, normal)
        if k not in self._feitos:
            for tentativa in range(50):
                semente = hmac.new(self.chave, f"{entidade}|{normal}|{tentativa}".encode(), hashlib.sha256).digest()
                novo = self._gerar(entidade, random.Random(semente), original)
                if novo.lower() != original.lower() and novo not in self._usados:
                    break
            self._usados.add(novo)
            self._feitos[k] = novo
        base = self._feitos[k]
        if entidade in ("AO_TELEFONE", "AO_IBAN", "AO_BI", "AO_NIF", "AO_NBA"):
            return self._formatar(entidade, base, original)
        return base

    @staticmethod
    def _formatar(entidade, base, original):
        if entidade == "AO_TELEFONE":
            d = re.sub(r"\D", "", original)
            prefixo = d[:-9]  # 244 ou 00244
            return _nas_posicoes(original, prefixo + base)
        return _nas_posicoes(original, base)

    @staticmethod
    def _gerar(entidade, r: random.Random, original: str) -> str:
        dig = lambda n: "".join(r.choice("0123456789") for _ in range(n))
        if entidade == "PERSON":
            partes = {p.lower() for p in original.split()}
            esc = lambda l: r.choice([x for x in l if x.lower() not in partes])
            # aproximação ao género pela terminação, para o texto continuar a concordar
            fem = original.split()[0].lower().endswith("a")
            return f"{esc([n for n in _N if n.endswith('a') == fem])} {esc(_A)}"
        if entidade == "AO_BI":
            return dig(9) + "ZZ" + dig(3)
        if entidade == "AO_NIF":
            return "5000" + dig(6)
        if entidade in ("AO_IBAN", "AO_NBA"):
            corpo = "9999" + dig(15)
            nba = corpo + f"{98 - int(corpo + '00') % 97:02d}"
            return nba if entidade == "AO_NBA" else f"AO{98 - int(nba + '102400') % 97:02d}{nba}"
        if entidade == "AO_TELEFONE":
            return "900" + dig(6)
        if entidade == "EMAIL_ADDRESS":
            return f"{r.choice(_N)}.{r.choice(_A)}{dig(2)}@example.com".lower().translate(
                str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc"))
        if entidade == "DATA_NASCIMENTO":
            dia, mes, desvio = f"{r.randint(1, 28):02d}", f"{r.randint(1, 12):02d}", r.choice([-3, -2, -1, 1, 2, 3])
            ano = lambda a: str(int(a) + desvio)
            if m := re.match(r"(\d{4})([/\-.])\d{1,2}[/\-.]\d{1,2}(.*)", original, re.S):
                return f"{ano(m[1])}{m[2]}{mes}{m[2]}{dia}{m[3]}"
            if m := re.match(r"\d{1,2}([/\-.])\d{1,2}[/\-.](\d{4})(.*)", original, re.S):
                return f"{dia}{m[1]}{mes}{m[1]}{ano(m[2])}{m[3]}"
            return f"{dia}/{mes}/{r.randint(1955, 2005)}"
        if entidade == "MORADA":
            return f"Rua Fictícia, n.º {r.randint(1, 999)}"
        if entidade == "CREDIT_CARD":
            return "4111 1111 1111 1111"
        if entidade == "IP_ADDRESS":
            return f"203.0.113.{r.randint(1, 254)}"  # gama reservada a documentação
        return "FICTICIO" + dig(8)
