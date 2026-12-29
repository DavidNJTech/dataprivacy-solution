"""Cria ficheiros de exemplo com pessoas inventadas."""
import csv
import random
import sys
from pathlib import Path

aqui = Path(__file__).parent
sys.path[:0] = [str(aqui.parent), str(aqui.parent / "avaliacao")]
import avaliar as A  # noqa: E402

r = random.Random(7)
A.rnd = r
with open(aqui / "clientes_ficticios.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Código", "Nome", "NIF", "Data de Nascimento", "Telemóvel", "E-mail", "IBAN", "Saldo", "Observações"])
    for i in range(1, 51):
        n = A.GER[r.choice(["NOME", "NOME_NOVO"])]()
        obs = r.choice(["", "", "Cliente desde 2019", f"Ligar à esposa, {A.GER['NOME']()}, {A.GER['TELEFONE']()}"])
        w.writerow([f"C{i:04d}", n, A.GER["BI"](), f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/{r.randint(1955, 2004)}",
                    A.GER["TELEFONE"](), f"cliente{i}@exemplo.ao", A.iban(), f"{r.randint(10, 9000) * 1000},00", obs])
