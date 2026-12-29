"""Raio-X de bases de dados SQL Server e PostgreSQL.

Só executa SELECT. Lê uma amostra por tabela e nunca guarda valores: o relatório
tem apenas exemplos mascarados. As contagens são estimativas a partir da amostra.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from .ficheiros import _coluna, _limpo, _precisa_analise
from .motor import ROTULOS, analisar, mascara_parcial
from .risco import pontuar

TEXTO = {"char", "varchar", "nchar", "nvarchar", "text", "ntext", "character", "character varying", "sysname"}
NUMERO = {"int", "bigint", "integer", "numeric", "decimal"}
DATA = {"date", "datetime", "datetime2", "smalldatetime", "timestamp without time zone", "timestamp with time zone"}
IGNORADOS = {"xml", "json", "jsonb", "sql_variant", "image", "varbinary", "binary", "bytea", "hstore"}


class SqlServer:
    nome = "SQL Server"
    # não espera por bloqueios nem os provoca: uma amostra pode ler dados por confirmar
    preparar = ("SET LOCK_TIMEOUT 5000", "SET DEADLOCK_PRIORITY LOW",
                "SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED")
    linhas = (
        "SELECT s.name, t.name, SUM(p.rows) FROM sys.tables t "
        "JOIN sys.schemas s ON s.schema_id = t.schema_id "
        "JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1) "
        "WHERE t.is_ms_shipped = 0 GROUP BY s.name, t.name"
    )

    @staticmethod
    def q(n: str) -> str:
        return "[" + n.replace("]", "]]") + "]"

    def amostra(self, esquema, tabela, colunas, n):
        return f"SELECT TOP ({int(n)}) {', '.join(map(self.q, colunas))} FROM {self.q(esquema)}.{self.q(tabela)}"


class PostgreSQL:
    nome = "PostgreSQL"
    preparar = ("SET default_transaction_read_only = on", "SET lock_timeout = '5s'", "SET statement_timeout = '60s'")
    linhas = (
        "SELECT n.nspname, c.relname, c.reltuples::bigint FROM pg_class c "
        "JOIN pg_namespace n ON n.oid = c.relnamespace "
        "WHERE c.relkind IN ('r', 'p') AND n.nspname NOT IN ('pg_catalog', 'information_schema')"
    )

    @staticmethod
    def q(n: str) -> str:
        return '"' + n.replace('"', '""') + '"'

    def amostra(self, esquema, tabela, colunas, n):
        return f"SELECT {', '.join(map(self.q, colunas))} FROM {self.q(esquema)}.{self.q(tabela)} LIMIT {int(n)}"


COLUNAS = (
    "SELECT c.TABLE_SCHEMA, c.TABLE_NAME, c.COLUMN_NAME, c.DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS c "
    "JOIN INFORMATION_SCHEMA.TABLES t ON t.TABLE_SCHEMA = c.TABLE_SCHEMA AND t.TABLE_NAME = c.TABLE_NAME "
    "WHERE t.TABLE_TYPE = 'BASE TABLE' AND c.TABLE_SCHEMA NOT IN ('pg_catalog', 'information_schema', 'sys') "
    "ORDER BY c.TABLE_SCHEMA, c.TABLE_NAME, c.ORDINAL_POSITION"
)


def _chaveta(v: str) -> str:
    """Protege um valor de uma cadeia de ligação, para que ; e } não acrescentem opções."""
    return "{" + v.replace("}", "}}") + "}"


def ligar_sqlserver(servidor, base, utilizador=None, senha=None, confiar_certificado=False):
    import mssql_python
    partes = [f"Server={_chaveta(servidor)}", f"Database={_chaveta(base)}", "Encrypt=yes",
              f"TrustServerCertificate={'yes' if confiar_certificado else 'no'}"]
    partes += [f"UID={_chaveta(utilizador)}", f"PWD={_chaveta(senha or '')}"] if utilizador else ["Trusted_Connection=yes"]
    return mssql_python.connect(";".join(partes), autocommit=True, timeout=60)


def ligar_postgres(servidor, base, utilizador=None, senha=None, porta=5432):
    import psycopg
    return psycopg.connect(host=servidor, port=porta, dbname=base, user=utilizador, password=senha,
                           autocommit=True, connect_timeout=15)


@dataclass
class Coluna:
    nome: str
    tipo: str
    entidade: str
    percentagem: float  # dos valores preenchidos da amostra
    estimativa: int
    exemplo: str
    coluna_inteira: bool  # False: dados pessoais perdidos no meio de texto livre


def _ler(lig, sql):
    cur = lig.cursor()
    try:
        cur.execute(sql)
        return [tuple(r) for r in cur.fetchall()]
    finally:
        cur.close()


def _analisar_coluna(tabela, nome, tipo, valores, total, lidas) -> list[Coluna]:
    vals = [str(v).strip() for v in valores if v is not None and str(v).strip()]
    if not vals:
        return []
    preenchidas = len(vals) / lidas
    def faz(ent, n, exemplo, inteira):
        pct = n / len(vals)
        return Coluna(nome, tipo, ent, round(100 * pct, 1), max(n, round(total * preenchidas * pct)),
                      mascara_parcial(ent, exemplo), inteira)
    ent = _coluna(nome, vals, tabela)
    if ent:
        if ent == "AO_NIF" and sum(bool(re.search("[A-Za-z]", v)) for v in vals) > len(vals) / 2:
            ent = "AO_BI"  # o NIF de um cidadão é o número do BI
        return [faz(ent, len(vals), vals[0], True)]
    if tipo not in TEXTO:
        return []  # um número ou uma data sem nome que o explique não prova nada
    hits, exemplos, inteiros = Counter(), {}, Counter()
    ctx = _limpo(nome).split()
    for v, n in Counter(vals).items():
        if not _precisa_analise(v):
            continue
        achados = analisar(v[:5000], contexto=ctx)
        for e in {a.entidade for a in achados}:
            a = next(a for a in achados if a.entidade == e)
            hits[e] += n
            exemplos.setdefault(e, v[a.inicio:a.fim])
            if a.fim - a.inicio >= 0.9 * len(v):
                inteiros[e] += n
    return [faz(e, n, exemplos[e], inteiros[e] >= 0.8 * len(vals)) for e, n in hits.most_common()]


def raiox(lig, dialecto, amostra: int = 200, esquemas: list[str] | None = None, progresso=lambda s: None) -> dict:
    for s in dialecto.preparar:
        cur = lig.cursor(); cur.execute(s); cur.close()
    linhas = {(e, t): max(0, int(n or 0)) for e, t, n in _ler(lig, dialecto.linhas)}
    tabelas, por_analisar = defaultdict(list), []
    for e, t, c, tipo in _ler(lig, COLUNAS):
        tipo = tipo.lower()
        if esquemas and e not in esquemas:
            continue
        tabelas[e, t]  # regista a tabela mesmo que não tenha colunas analisáveis
        if tipo in TEXTO | NUMERO | DATA:
            tabelas[e, t].append((c, tipo))
        elif tipo in IGNORADOS:
            por_analisar.append(f"{e}.{t}.{c} ({tipo})")
    res, falhas = [], []
    for (e, t), cols in tabelas.items():
        progresso(f"{e}.{t}")
        if not cols:
            continue
        try:
            dados = _ler(lig, dialecto.amostra(e, t, [c for c, _ in cols], amostra))
        except Exception as x:  # sem permissão ou tabela bloqueada: segue e diz
            falhas.append(f"{e}.{t}: {type(x).__name__}")
            continue
        if not dados:
            continue
        total = max(linhas.get((e, t), 0), len(dados))
        achadas = [k for i, (c, tipo) in enumerate(cols)
                   for k in _analisar_coluna(t, c, tipo, [l[i] for l in dados], total, len(dados))]
        if achadas:
            cont = Counter()
            for k in achadas:
                cont[k.entidade] += k.estimativa
            res.append({"esquema": e, "tabela": t, "linhas": total, "amostra": len(dados),
                        "risco": pontuar(cont), "colunas": [k.__dict__ | {"rotulo": ROTULOS.get(k.entidade, k.entidade)} for k in achadas]})
    res.sort(key=lambda r: (-r["risco"]["pontos"], -r["linhas"]))
    return {"motor": dialecto.nome, "tabelas_vistas": len(tabelas), "amostra": amostra, "tabelas": res,
            "nao_lidas": falhas, "colunas_nao_analisadas": por_analisar}


# --- script de mascaramento para SQL Server ----------------------------------

_FUNCAO = {
    "EMAIL_ADDRESS": "email()", "PERSON": 'partial(1,"***",0)', "AO_BI": 'partial(0,"***********",3)',
    "AO_NIF": 'partial(0,"*******",3)', "AO_IBAN": 'partial(4,"*****************",4)',
    "AO_NBA": 'partial(0,"*****************",4)', "AO_TELEFONE": 'partial(0,"******",3)',
    "CREDIT_CARD": 'partial(0,"************",4)', "IBAN_CODE": 'partial(4,"************",4)',
}


def script_mascaramento(rel: dict) -> str:
    """Propõe Dynamic Data Masking. Não é executado: é para rever e aplicar à mão."""
    if rel["motor"] != SqlServer.nome:
        raise ValueError("O script de mascaramento só existe para SQL Server.")
    q = SqlServer.q
    out = ["-- Proposta gerada pela DataPrivacy Solution. Rever antes de executar e testar primeiro fora de produção.",
           "-- Dynamic Data Masking esconde o valor na consulta, mas não o cifra nem o altera na tabela:",
           "-- quem tem UNMASK, db_owner ou sysadmin continua a ver tudo, e filtros WHERE podem revelar valores.",
           "-- Não se aplica a colunas calculadas ou com Always Encrypted.", ""]
    for t in rel["tabelas"]:
        por_col = {}
        for c in t["colunas"]:
            por_col.setdefault(c["nome"], []).append(c)
        for nome, cs in por_col.items():
            c = cs[0]
            simples = len(cs) == 1 and c["coluna_inteira"] and c["tipo"] in TEXTO - {"text", "ntext"}
            f = _FUNCAO.get(c["entidade"], "default()") if simples else "default()"
            out.append(f"ALTER TABLE {q(t['esquema'])}.{q(t['tabela'])} ALTER COLUMN {q(nome)} "
                       f"ADD MASKED WITH (FUNCTION = '{f}');")
    return "\n".join(out) + "\n"
