"""Pontuação de exposição (0 a 100). É uma heurística para ordenar prioridades, não um parecer legal."""
from math import log10

PESOS = {
    "CREDIT_CARD": 60, "AO_BI": 55, "AO_IBAN": 50, "AO_NBA": 50, "IBAN_CODE": 50, "DATA_NASCIMENTO": 35,
    "MORADA": 35, "AO_TELEFONE": 30, "EMAIL_ADDRESS": 30, "PERSON": 25, "AO_NIF": 20, "IP_ADDRESS": 15,
}


def pontuar(contagens: dict[str, int]) -> dict:
    c = {k: v for k, v in contagens.items() if v}
    if not c:
        return {"pontos": 0, "nivel": "Sem dados pessoais", "partes": {}}
    sensibilidade = max(PESOS.get(k, 20) for k in c)
    combinacao = min(20, 5 * (len(c) - 1))       # tipos diferentes juntos identificam melhor
    volume = min(20, round(5 * log10(sum(c.values()))))  # 10 000 ocorrências = máximo
    p = min(100, sensibilidade + combinacao + volume)
    nivel = "Crítico" if p >= 80 else "Alto" if p >= 60 else "Médio" if p >= 35 else "Baixo"
    return {"pontos": p, "nivel": nivel,
            "partes": {"sensibilidade": sensibilidade, "combinacao": combinacao, "volume": volume}}
