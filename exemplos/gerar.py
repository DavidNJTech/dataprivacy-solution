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

# inquérito "anónimo": sem nomes, mas com atributos que podem identificar
with open(aqui / "inquerito_ficticio.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Resposta", "Sexo", "Data de Nascimento", "Município", "Profissão", "Satisfação"])
    for i in range(1, 1201):
        w.writerow([f"R{i:04d}", r.choice(["F", "M"]), f"{r.randint(1, 28):02d}/{r.randint(1, 12):02d}/{int(r.triangular(1958, 2005, 1994))}",
                    r.choices(["Viana", "Belas", "Cazenga", "Cacuaco", "Talatona", "Ícolo e Bengo"], [30, 22, 18, 15, 12, 3])[0],
                    r.choices(["Comerciante", "Professor", "Estudante", "Motorista", "Enfermeiro", "Engenheiro", "Piloto"], [28, 20, 20, 14, 10, 7, 1])[0],
                    r.randint(1, 5)])
