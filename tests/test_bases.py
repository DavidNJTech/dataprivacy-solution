import os
from pathlib import Path

import pytest

from dataprivacy import bases, relatorio
from dataprivacy.__main__ import main

EX = Path(__file__).parents[1] / "exemplos"


class Falsa:
    """Imita o SQL Server ao nível do driver, para testar o fluxo sem servidor."""
    tabelas = {
        ("dbo", "Clientes"): ([("NomeCompleto", "nvarchar"), ("DataNascimento", "date"), ("Telemovel", "bigint"), ("Foto", "varbinary")],
                              [("Weza Lufukisa", "1990-03-12", 923456789), ("Ivone Sakala", "1985-01-02", 912345678)], 1000),
        ("dbo", "Produtos"): ([("Nome", "nvarchar"), ("Preco", "bigint")], [("Conta à Ordem", 923456789)], 5),
        ("rh", "Segredo"): ([("Email", "varchar")], None, 10),
    }

    def __init__(self):
        self.sql = []

    def cursor(self):
        return self

    def close(self):
        pass

    def execute(self, sql):
        self.sql.append(sql)
        if "sys.tables" in sql:
            self.r = [(e, t, n) for (e, t), (_, _, n) in self.tabelas.items()]
        elif "INFORMATION_SCHEMA" in sql:
            self.r = [(e, t, *c) for (e, t), (cs, _, _) in self.tabelas.items() for c in cs]
        elif sql.startswith("SELECT TOP"):
            (_, d, _), = [v for (e, t), v in self.tabelas.items() if f"[{e}].[{t}]" in sql]
            if d is None:
                raise PermissionError("SELECT negado a 'segredo'")
            self.r = d

    def fetchall(self):
        return self.r


@pytest.fixture
def rel():
    f = Falsa()
    r = bases.raiox(f, bases.SqlServer())
    r["_sql"] = f.sql
    return r


def test_fluxo_sqlserver(rel):
    t, = rel["tabelas"]
    assert t["tabela"] == "Clientes" and {c["nome"]: (c["entidade"], c["estimativa"]) for c in t["colunas"]} == {
        "NomeCompleto": ("PERSON", 1000), "DataNascimento": ("DATA_NASCIMENTO", 1000), "Telemovel": ("AO_TELEFONE", 1000)}
    assert rel["nao_lidas"] == ["rh.Segredo: PermissionError"]
    assert rel["colunas_nao_analisadas"] == ["dbo.Clientes.Foto (varbinary)"]


def test_so_executa_leituras(rel):
    assert all(s.startswith(("SELECT ", "SET ")) for s in rel["_sql"])


def test_relatorio_nao_tem_valores(rel):
    tudo = relatorio.html(rel, "<b>x</b>", "hoje") + str(rel["tabelas"]) + bases.script_mascaramento(rel)
    for v in ("Lufukisa", "Sakala", "923456789", "912345678", "1990-03-12", "<b>x"):
        assert v not in tudo


def test_tsql_valido(rel):
    sqlglot = pytest.importorskip("sqlglot")
    for s in [bases.COLUNAS, bases.SqlServer.linhas, bases.SqlServer().amostra("d]bo", "a b", ["x]y"], 10)]:
        sqlglot.parse_one(s, read="tsql")
    assert "[d]]bo].[a b]" in bases.SqlServer().amostra("d]bo", "a b", ["c"], 1)
    s = bases.script_mascaramento(rel)
    assert "ALTER COLUMN [NomeCompleto] ADD MASKED WITH (FUNCTION = 'partial(1,\"***\",0)');" in s
    assert "[Telemovel] ADD MASKED WITH (FUNCTION = 'default()')" in s  # partial() não aceita números


def test_cadeia_de_ligacao_protegida(monkeypatch):
    m = pytest.importorskip("mssql_python")
    vista = []
    monkeypatch.setattr(m, "connect", lambda s, **k: vista.append(s))
    bases.ligar_sqlserver("s", "b;Encrypt=no", "u", "p};UID=sa")
    assert "Database={b;Encrypt=no};Encrypt=yes;TrustServerCertificate=no" in vista[0] and "PWD={p}};UID=sa}" in vista[0]


@pytest.mark.skipif("DATAPRIVACY_TESTE_PG" not in os.environ, reason="precisa da base demo em PostgreSQL")
def test_postgres_real(tmp_path, monkeypatch):
    monkeypatch.setenv("DATAPRIVACY_BD_SENHA", "x")
    assert main(["base", "--tipo", "postgres", "--servidor", "127.0.0.1", "--base", "demo", "--utilizador", "postgres", "--esquema", "public", "--saida", str(tmp_path)]) == 0
    import json
    r = json.loads((tmp_path / "relatorio.json").read_text())
    c = {(t["tabela"], k["nome"], k["entidade"]) for t in r["tabelas"] for k in t["colunas"]}
    assert c == {("clientes", "nomecompleto", "PERSON"), ("clientes", "numdocumento", "AO_BI"), ("clientes", "datanascimento", "DATA_NASCIMENTO"),
                 ("clientes", "telemovel", "AO_TELEFONE"), ("clientes", "email", "EMAIL_ADDRESS"), ("clientes", "morada", "MORADA"),
                 ("contas", "ref01", "AO_IBAN"), ("reclamacoes", "descricao", "PERSON"), ("reclamacoes", "descricao", "AO_TELEFONE"),
                 ("reclamacoes", "descricao", "AO_IBAN")}


def test_sem_escrita_no_postgres_real():
    if "DATAPRIVACY_TESTE_PG" not in os.environ:
        pytest.skip("precisa da base demo em PostgreSQL")
    lig = bases.ligar_postgres("127.0.0.1", "demo", "postgres", "x")
    bases.raiox(lig, bases.PostgreSQL(), 5)
    with pytest.raises(Exception, match="read-only"):
        lig.execute("CREATE TABLE z(a int)")
