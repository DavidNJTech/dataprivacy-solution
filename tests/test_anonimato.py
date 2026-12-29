import csv
import io
import json

import pytest
from fastapi.testclient import TestClient

from dataprivacy.anonimato import Teste, generalizar
from dataprivacy.api import app
from dataprivacy.detectores import iban_ao_valido
from dataprivacy.ficheiros import processar
from dataprivacy.motor import Mascarador


def tabela(linhas):
    f = io.StringIO()
    csv.writer(f, delimiter=";").writerows(linhas)
    return f.getvalue().encode()


CAB = ["Nome", "Sexo", "Data de Nascimento", "Município", "Nota"]
BASE = tabela([CAB] + [[f"Pessoa Teste{'abcdefghijklmnopqrst'[i]}", "FM"[i % 2], f"{i + 1:02d}/01/19{80 + i % 3}", "Viana", "5"] for i in range(20)])


def test_conta_unicas_e_ignora_identificadores():
    r = Teste("a.csv", BASE).relatorio()
    assert (r["pessoas"], r["unicas"], r["directas"]) == (20, 20, ["Nome"])
    assert {c["nome"]: c["nivel"] for c in r["colunas"]} == {"Sexo": 0, "Data de Nascimento": 0, "Município": 0, "Nota": None}


def test_grupos_contados_a_mao():
    t = Teste("a.csv", tabela([["Sexo", "Município"]] + [["F", "Viana"]] * 5 + [["M", "Viana"]] * 2 + [["M", "Belas"]]))
    m = t.medir()
    assert m["grupos"] == [5] * 5 + [2, 2, 1] and (m["unicas"], m["expostas"]) == (1, 3)


def test_generalizar():
    assert [generalizar("data", n, "12/03/1990") for n in range(4)] == ["12/03/1990", "1990", "1990-1999", "*"]
    assert generalizar("data", 1, "1990-03-12 00:00:00") == "1990" and generalizar("data", 1, "março") == "*"
    assert generalizar("idade", 1, "37") == "30-39"


def test_sugestao_cumpre_o_que_promete_e_copia_nao_expoe():
    t = Teste("a.csv", BASE)
    s = t.sugerir()
    t.definir(s)
    assert t.medir()["expostas"] <= 1
    saida, retiradas = t.copia()
    linhas = list(csv.reader(io.StringIO(saida.decode("utf-8-sig")), delimiter=";"))
    assert "Nome" not in linhas[0] and len(linhas) - 1 + retiradas == 20 and "Pessoa" not in saida.decode()


def test_api_anonimato():
    c = TestClient(app)
    env = lambda **d: c.post("/api/anonimato", files={"ficheiro": ("a.csv", BASE)}, data=d)
    assert env().json()["unicas"] == 20
    assert env(niveis=json.dumps({"Data de Nascimento": 3})).json()["expostas"] == 0
    assert env(niveis="{").status_code == 400 and env(niveis='{"Sexo": 99, "x": 1}').status_code == 200
    assert "Nome" not in env(copia="true").json()["nome"]
    assert c.post("/api/anonimato", files={"ficheiro": ("a.txt", b"x")}).status_code == 400


def test_ficticio_consistente_e_seguro():
    m = Mascarador("ficticio")
    a = m.texto("A Nzinga Mbala ligou. O IBAN de Nzinga Mbala é AO06004000007312458910140 e o telefone +244 923 456 789.")
    nome = m.valor("PERSON", "Nzinga Mbala")
    assert a.count(nome) == 2 and "Mbala" not in a and "+244 900 " in a
    i = m.valor("AO_IBAN", "AO06 0040 0000 7312 4589 1014 0")
    assert iban_ao_valido(i) and i[5:9] == "9999" and i.replace(" ", "") in a
    assert "ZZ" in m.valor("AO_BI", "004567890LA041")
    assert Mascarador("ficticio").valor("AO_BI", "004567890LA041") != m.valor("AO_BI", "004567890LA041")


def test_ficticio_cruza_tabelas():
    linhas = [["Nome", "Telemóvel"], ["Weza Lufukisa", "923456789"], ["Weza Lufukisa", "+244 923 456 789"]]
    s = processar("c.csv", tabela(linhas), Mascarador("ficticio"))[2].decode("utf-8-sig").splitlines()
    (n1, t1), (n2, t2) = (l.split(";") for l in s[1:])
    assert n1 == n2 and t2.replace(" ", "") == "+244" + t1
