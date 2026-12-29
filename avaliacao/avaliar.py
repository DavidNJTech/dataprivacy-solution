"""Compara a DataPrivacy Solution com o Presidio de origem em frases sintéticas anotadas.

Os nomes marcados "fora da lista" não existem nas listas do detector, para medir generalização.
Uma detecção conta como certa quando tem o tipo certo e cobre pelo menos 80% do valor.
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry  # noqa: E402

from dataprivacy import detectores as d  # noqa: E402
from dataprivacy.motor import analisador, analisar  # noqa: E402

rnd = random.Random(2026)
NOVOS_N = "Edmilson Yuri Ariclene Neide Edna Hélder Leandro Ivone Cláudio Zinga Weza Aníbal".split()
NOVOS_A = "Kaquarta Camuenho Tchikuteny Luvualu Muhongo Sakala Cafussa Kitoko Chimuco Lufukisa".split()
assert not (set(NOVOS_N) & d.NOMES or set(NOVOS_A) & d.APELIDOS)
dig = lambda n: "".join(rnd.choice("0123456789") for _ in range(n))


def iban():
    corpo = f"{rnd.randint(1, 70):04d}{dig(4)}{dig(11)}"
    nba = corpo + f"{98 - int(corpo + '00') % 97:02d}"
    v = f"AO{98 - int(nba + '102400') % 97:02d}{nba}"
    assert d.iban_ao_valido(v)
    return " ".join(v[i:i + 4] for i in range(0, 25, 4)) if rnd.random() < .5 else v


GER = {
    "NOME": lambda: f"{rnd.choice(sorted(d.NOMES))} {rnd.choice(sorted(d.APELIDOS))}",
    "NOME_NOVO": lambda: f"{rnd.choice(NOVOS_N)} {rnd.choice(NOVOS_A)}",
    "BI": lambda: f"{dig(9)}{rnd.choice(['LA', 'BA', 'HA', 'UE', 'CA'])}{dig(3)}",
    "NIF": lambda: "5" + dig(9),
    "IBAN": iban,
    "TELEFONE": lambda: rnd.choice(["+244 {} {} {}", "{} {} {}", "{}{}{}"]).format("9" + rnd.choice("1234") + dig(1), dig(3), dig(3)),
    "EMAIL": lambda: f"user{dig(3)}@exemplo.ao",
}
TIPO = {"PERSON": "NOME", "AO_BI": "BI", "AO_NIF": "NIF", "AO_IBAN": "IBAN", "IBAN_CODE": "IBAN", "AO_NBA": "IBAN",
        "AO_TELEFONE": "TELEFONE", "PHONE_NUMBER": "TELEFONE", "EMAIL_ADDRESS": "EMAIL"}
MODELOS = [
    "O cliente {NOME}, portador do BI {BI}, pediu a actualização dos dados.",
    "Contactar {NOME_NOVO} pelo {TELEFONE} antes de sexta-feira.",
    "Transferir para o IBAN {IBAN} em nome de {NOME}.",
    "A empresa com o NIF {NIF} enviou a factura para {EMAIL}.",
    "{NOME_NOVO} reclamou de um débito na conta {IBAN}.",
    "Reunião com {NOME} e {NOME_NOVO} às 10h na sede.",
    "Bilhete n.º {BI}, telemóvel {TELEFONE}, e-mail {EMAIL}.",
    # frases sem dados pessoais, para medir falsos positivos
    "O pagamento de 5000000000 Kz foi feito ao Hospital Josina Machel.",
    "A reunião é na Avenida Deolinda Rodrigues, em Luanda.",
    "A referência da encomenda é 2026123456 e o lote 912345.",
    "O Banco Nacional de Angola publicou o Aviso 6/15 em Abril de 2015.",
    "O voo para o Aeroporto António Agostinho Neto sai às 14h.",
]


def gerar(n):
    for i in range(n):
        m, txt, ouro = MODELOS[i % len(MODELOS)], "", []
        while "{" in m:
            a, r = m.split("{", 1)
            k, m = r.split("}", 1)
            v = GER[k]()
            txt += a
            ouro.append((k, len(txt), len(txt) + len(v)))
            txt += v
        yield txt + m, ouro


def base():
    reg = RecognizerRegistry(supported_languages=["pt"])
    reg.load_predefined_recognizers(languages=["pt"], nlp_engine=analisador().nlp_engine)
    # evita o acesso à rede do detector de e-mail de origem; o resultado é equivalente
    reg.remove_recognizer("EmailRecognizer")
    reg.add_recognizer(d.Email())
    e = AnalyzerEngine(registry=reg, nlp_engine=analisador().nlp_engine, supported_languages=["pt"])
    return lambda t: [(r.entity_type, r.start, r.end) for r in e.analyze(t, language="pt", score_threshold=.4)]


def medir(det, dados):
    vp, fn, fp = defaultdict(int), defaultdict(int), defaultdict(int)
    for t, ouro in dados:
        pred = [(TIPO[e], a, b) for e, a, b in det(t) if e in TIPO]
        usados = set()
        for k, a, b in ouro:
            hit = [i for i, (e, x, y) in enumerate(pred)
                   if e == k.split("_")[0] and min(b, y) - max(a, x) >= .8 * (b - a)]
            (vp if hit else fn)[k] += 1
            usados.update(hit)
        for i, (e, x, y) in enumerate(pred):
            if i not in usados:
                fp[e] += 1
    return vp, fn, fp


if __name__ == "__main__":
    dados = list(gerar(1200))
    res = {}
    for nome, det in (("Presidio de origem", base()),
                      ("DataPrivacy Solution", lambda t: [(a.entidade, a.inicio, a.fim) for a in analisar(t)])):
        vp, fn, fp = medir(det, dados)
        res[nome] = {k: round(vp[k] / (vp[k] + fn[k]), 3) for k in GER}
        tv, tp = sum(vp.values()), sum(fp.values())
        res[nome] |= {"COBERTURA": round(tv / (tv + sum(fn.values())), 3), "PRECISAO": round(tv / (tv + tp), 3),
                      "falsos_positivos": dict(fp)}
    print(json.dumps(res, ensure_ascii=False, indent=2))
    Path(__file__).with_name("resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
