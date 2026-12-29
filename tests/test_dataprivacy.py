import csv
import io
import socket

import pytest
from fastapi.testclient import TestClient

from dataprivacy import detectores as d
from dataprivacy.api import app
from dataprivacy.ficheiros import processar
from dataprivacy.motor import Mascarador, analisar, repor

CHAVE = "chave-de-teste-com-32-caracteres"


def nba(corpo="0040000073124589101"):
    return corpo + f"{98 - int(corpo + '00') % 97:02d}"


IBAN = "AO06" + nba()


def tipos(t):
    return {a.entidade: t[a.inicio:a.fim] for a in analisar(t)}


def test_validacao_iban():
    assert d.iban_ao_valido(IBAN)
    assert not d.iban_ao_valido(IBAN[:-1] + str((int(IBAN[-1]) + 1) % 10))
    assert not d.iban_ao_valido("PT50" + nba())


@pytest.mark.parametrize("texto,ent,valor", [
    ("BI 004567890LA041 emitido", "AO_BI", "004567890LA041"),
    ("bilhete 004567890la041", "AO_BI", "004567890la041"),
    ("O NIF é 5417082931.", "AO_NIF", "5417082931"),
    (f"IBAN {IBAN}", "AO_IBAN", IBAN),
    ("Ligar para +244 923 456 789", "AO_TELEFONE", "+244 923 456 789"),
    ("Ligar para 923456789", "AO_TELEFONE", "923456789"),
    ("escreva para ana.neto@exemplo.co.ao", "EMAIL_ADDRESS", "ana.neto@exemplo.co.ao"),
    ("nascida em 12/03/1990 em Luanda", "DATA_NASCIMENTO", "12/03/1990"),
    ("Falei com Nzinga Mbala ontem", "PERSON", "Nzinga Mbala"),
])
def test_detecta(texto, ent, valor):
    assert tipos(texto).get(ent) == valor


@pytest.mark.parametrize("texto", [
    "O pagamento foi de 5000000000 Kz.",
    "Encomenda 2026123456, lote 912345.",
    "Foi ao Hospital Josina Machel.",
    "Reunião a 12/03/2026.",
])
def test_nao_inventa(texto):
    assert not tipos(texto)


@pytest.mark.parametrize("texto,nomes", [
    ("Presentes: Ivone Sakala e Pedro Malungo.", ["Ivone Sakala", "Pedro Malungo"]),
    ("Reunião com Pedro Malungo e Weza Lufukisa às 10h.", ["Pedro Malungo", "Weza Lufukisa"]),
    ("O contrato de Pedro Neto e Silva foi assinado.", ["Pedro Neto e Silva"]),
])
def test_separa_pessoas(texto, nomes):
    assert [texto[a.inicio:a.fim] for a in analisar(texto) if a.entidade == "PERSON"] == nomes


def test_iban_com_erro_continua_protegido():
    assert "AO_IBAN" in tipos("IBAN AO06" + nba()[:-1] + "0")


def test_modos():
    t = "Nzinga Mbala, BI 004567890LA041"
    assert Mascarador("parcial").texto(t) == "N*** M***, BI ***********041"
    assert Mascarador("etiqueta").texto(t) == "<NOME>, BI <BI>"
    a, b = (Mascarador("pseudonimo", k).texto(t) for k in (CHAVE, CHAVE[::-1]))
    assert a == Mascarador("pseudonimo", CHAVE).texto(t) != b
    with pytest.raises(ValueError):
        Mascarador("pseudonimo", "curta")


def test_pseudonimo_junta_formatos_do_mesmo_telefone():
    m = Mascarador("pseudonimo", CHAVE)
    assert m.valor("AO_TELEFONE", "+244 923 456 789") == m.valor("AO_TELEFONE", "923456789")


def test_cofre_ida_e_volta():
    t = "Escreve a Nzinga Mbala e a Pedro Malungo. Nzinga Mbala usa o 923 456 789."
    m = Mascarador("cofre")
    s = m.texto(t)
    assert s.startswith("Escreve a <NOME_1> e a <NOME_2>. <NOME_1>")
    assert repor(s, m.cofre) == t


def test_csv_mantem_estrutura_e_nao_deixa_valores():
    linhas = [["Nome", "NIF", "Telemóvel", "Saldo", "Obs"],
              ["Weza Lufukisa", "004567890LA041", "923456789", "1500,00", "Falar com Nzinga Mbala"],
              ["Ivone Sakala", "009567890BA042", "912456789", "20,00", ""]]
    f = io.StringIO(); csv.writer(f, delimiter=";").writerows(linhas)
    rel, nome, s = processar("c.csv", f.getvalue().encode(), Mascarador())
    out = list(csv.reader(io.StringIO(s.decode("utf-8-sig")), delimiter=";"))
    assert nome == "c_mascarado.csv" and out[0] == linhas[0] and [l[3] for l in out[1:]] == ["1500,00", "20,00"]
    for v in ("Lufukisa", "004567890", "923456789", "Mbala", "Sakala"):
        assert v not in s.decode() and v not in str(rel)
    assert rel["contagens"] == {"PERSON": 3, "AO_BI": 2, "AO_TELEFONE": 2}


def test_xlsx_telefone_numerico():
    from openpyxl import Workbook, load_workbook
    wb = Workbook(); wb.active.append(["Telefone", "Total"]); wb.active.append([923456789, 5]); wb.active["C1"] = "Dobro"; wb.active["C2"] = "=B2*2"
    b = io.BytesIO(); wb.save(b)
    ws = load_workbook(io.BytesIO(processar("a.xlsx", b.getvalue(), Mascarador())[2])).active
    assert ws["A2"].value == "923******" and ws["B2"].value == 5 and ws["C2"].value == "=B2*2"


def test_docx_incluindo_tabelas():
    from docx import Document
    doc = Document(); doc.add_paragraph("Cliente Nzinga Mbala"); doc.add_table(1, 1).cell(0, 0).text = "BI 004567890LA041"
    b = io.BytesIO(); doc.save(b)
    out = Document(io.BytesIO(processar("a.docx", b.getvalue(), Mascarador())[2]))
    assert out.paragraphs[0].text == "Cliente N*** M***" or "Mbala" not in out.paragraphs[0].text
    assert "004567890" not in out.tables[0].cell(0, 0).text


def test_nao_usa_a_rede(monkeypatch):
    def bloqueia(*a, **k):
        raise AssertionError("tentativa de ligação à rede")
    analisar("aquecer")
    monkeypatch.setattr(socket.socket, "connect", bloqueia)
    monkeypatch.setattr(socket, "getaddrinfo", bloqueia)
    assert "EMAIL_ADDRESS" in tipos("ana@exemplo.ao, IBAN PT50000201231234567890154, 4111 1111 1111 1111")


def test_api():
    c = TestClient(app)
    assert c.get("/").status_code == 200
    j = c.post("/api/texto", json={"texto": "BI 004567890LA041"}).json()
    assert j["risco"]["pontos"] > 0 and "004567890" not in j["mascarado"]
    assert c.post("/api/texto", json={"texto": "x", "modo": "zzz"}).status_code == 400
    assert c.post("/api/ficheiro", files={"ficheiro": ("a.exe", b"x")}).status_code == 400
    assert c.post("/api/ficheiro", files={"ficheiro": ("a.pdf", b"lixo")}).status_code == 400
