"""Cria os scripts da base de demonstração, só com pessoas inventadas."""
import random
import sys
from pathlib import Path

aqui = Path(__file__).parent
sys.path[:0] = [str(aqui.parent), str(aqui.parent / "avaliacao")]
import avaliar as A  # noqa: E402

A.rnd = r = random.Random(11)
s = lambda v: "NULL" if v is None else str(v) if isinstance(v, int) else "'" + v.replace("'", "''") + "'"
nome = lambda: A.GER[r.choice(["NOME", "NOME_NOVO"])]()
data = lambda a, b: f"{r.randint(a, b)}-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}"

tabelas = {
    "Clientes": ("ClienteID INT PRIMARY KEY, NomeCompleto {N}(100), NumDocumento {N}(20), DataNascimento DATE, Telemovel BIGINT, Email {N}(100), Morada {N}(200)",
        [(i, nome(), A.GER["BI"](), data(1955, 2004), int("9" + r.choice("1234") + A.dig(7)), f"cliente{i}@exemplo.ao",
          f"Rua {r.choice(['da Missão', 'Amílcar Cabral', 'do Sol'])}, n.º {r.randint(1, 200)}") for i in range(1, 301)]),
    "Contas": ("ContaID INT PRIMARY KEY, ClienteID INT, Ref01 {N}(40), Saldo DECIMAL(18,2)",
        [(i, r.randint(1, 300), A.iban(), r.randint(1000, 9999999)) for i in range(1, 351)]),
    "Reclamacoes": ("ReclamacaoID INT PRIMARY KEY, DataRegisto DATE, Descricao {N}(1000)",
        [(i, data(2025, 2026), r.choice(["Cartão retido no ATM.", "Atraso na resposta.", f"O cliente {A.GER['NOME']()} pede contacto pelo {A.GER['TELEFONE']()}.",
          f"Débito em duplicado na conta {A.iban()}."])) for i in range(1, 121)]),
    "Produtos": ("ProdutoID INT PRIMARY KEY, Nome {N}(100), Preco DECIMAL(18,2)",
        [(i, n, i * 1500) for i, n in enumerate(["Conta à Ordem", "Cartão de Débito", "Depósito a Prazo", "Crédito Automóvel"], 1)]),
    "Movimentos": ("MovimentoID INT PRIMARY KEY, ContaID INT, Montante BIGINT, DataMovimento DATE",
        [(i, r.randint(1, 350), r.randint(910000000, 949999999), data(2025, 2026)) for i in range(1, 401)]),
}


def script(sqlserver):
    if sqlserver:
        out = ["IF DB_ID(N'DataPrivacyDemo') IS NULL CREATE DATABASE DataPrivacyDemo;", "GO", "USE DataPrivacyDemo;", "GO", "SET NOCOUNT ON;"]
    else:
        out = []
    for t, (cols, linhas) in tabelas.items():
        esq = "dbo." if sqlserver else ""
        out += [f"DROP TABLE IF EXISTS {esq}{t};", f"CREATE TABLE {esq}{t} ({cols.format(N='NVARCHAR' if sqlserver else 'VARCHAR')});"]
        for i in range(0, len(linhas), 200):
            vals = ",\n".join("(" + ", ".join(("N" if sqlserver and isinstance(v, str) else "") + s(v) for v in l) + ")" for l in linhas[i:i + 200])
            out.append(f"INSERT INTO {esq}{t} VALUES\n{vals};")
        if sqlserver:
            out.append("GO")
    return "\n".join(out) + ("\n" if sqlserver else "\nANALYZE;\n")


(aqui / "demo_sqlserver.sql").write_text(script(True), encoding="utf-8-sig")
(aqui / "demo_postgres.sql").write_text(script(False), encoding="utf-8")
