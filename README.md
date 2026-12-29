# DataPrivacy Solution

Encontra e mascara **dados pessoais angolanos** em textos e ficheiros, sem os enviar para fora do computador.
Construído sobre o [Presidio](https://github.com/data-privacy-stack/presidio) (MIT).

*English: detects and masks Angolan personal data (national ID, tax ID, IBAN, phones, names) in text, CSV, Excel, Word and PDF. Runs fully offline, built on Presidio.*

![Interface](docs/interface.png)

## O problema

O Presidio não traz detectores para Angola. Em 1200 frases sintéticas:

| | Presidio de origem | DataPrivacy Solution |
|---|---|---|
| Bilhete de Identidade | 0% | 100% |
| NIF de empresa | 0% | 100% |
| IBAN AO | 0% | 100% |
| Telefone | 32% | 100% |
| Nomes das listas internas | 92% | 100% |
| Nomes fora das listas | 79% | 88% |
| **Cobertura total** | **52%** | **98%** |
| **Precisão** | **79%** | **99%** |

**Como ler:** as frases são geradas por modelos e seguem os formatos que os detectores conhecem. Em documentos reais o resultado será mais baixo. O número mais honesto é o dos nomes fora das listas (88%). Reproduz com `python avaliacao/avaliar.py`.

## Instalar e usar

Python 3.10 a 3.13.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python -m dataprivacy web                                   # http://127.0.0.1:8000
python -m dataprivacy raiox exemplos                        # mede a exposição de uma pasta
python -m dataprivacy mascarar exemplos/clientes_ficticios.csv --saida resultado
python -m dataprivacy texto "Ligar a Nzinga Mbala, 923 456 789"
```

Com Docker: `docker build -t dataprivacy . && docker run --rm -p 127.0.0.1:8000:8000 dataprivacy`

No VS Code: abre a pasta, aceita as extensões recomendadas e carrega em F5.

A interface não tem login e só responde em `localhost`. Não a exponhas numa rede sem um proxy com autenticação.

## Raio-X de uma base de dados

Lê uma amostra de cada tabela de SQL Server ou PostgreSQL e diz onde estão os dados pessoais, incluindo os que se escondem em texto livre.

```bash
pip install -r requirements-bases.txt

# base de demonstração, com pessoas inventadas
sqlcmd -S localhost -E -C -i exemplos/demo_sqlserver.sql

# conta do Windows; com login SQL, junta --utilizador NOME
python -m dataprivacy base --servidor localhost --base DataPrivacyDemo --confiar-certificado
```

![Raio-X](docs/raiox_base.png)

Cria em `raiox/`:
- `relatorio.html` e `relatorio.json`, só com exemplos mascarados;
- `mascaramento_proposto.sql` (SQL Server), com Dynamic Data Masking **para rever**. A ferramenta nunca o executa.

**Segurança:** só executa `SELECT`. Mesmo assim, usa um login que só tenha `db_datareader`. A palavra-passe é pedida no terminal ou lida de `DATAPRIVACY_BD_SENHA`. Usa `--confiar-certificado` só em servidores locais.

**A saber:** as quantidades são estimativas a partir das primeiras 200 linhas (`--amostra` muda isto). Tabelas a que o login não tem acesso podem nem aparecer. Vistas, XML, JSON e binários não são analisados. Em colunas numéricas, só o nome da coluna permite reconhecer um telefone ou NIF.

**Estado:** testado contra um PostgreSQL 16 real. Em SQL Server, foram testados o fluxo com um servidor simulado e a sintaxe T-SQL.

## O que detecta

| Dado | Como confirma |
|---|---|
| Bilhete de Identidade / NIF de cidadão | formato 9 algarismos + 2 letras + 3 algarismos |
| NIF de 10 algarismos | formato e palavras próximas ("NIF", "contribuinte") |
| IBAN AO e NBA | controlo Módulo 97-10 (Aviso BNA n.º 6/15) e ISO 13616 |
| Telefone | indicativo +244 ou formato móvel, com contexto |
| Nome | modelo de português + lista de nomes angolanos |
| E-mail, cartão, IP, IBAN estrangeiro, morada, data de nascimento | padrões e validação |

## Modos de mascaramento

| Modo | Resultado | Para que serve |
|---|---|---|
| `parcial` | `N*** M***` | leitura humana |
| `etiqueta` | `<NOME>` | partilha e publicação |
| `pseudonimo` | `NOME_a1b2c3d4e5` | cruzar tabelas sem ver os dados (HMAC-SHA256) |
| `cofre` | `<NOME_1>` | usar um assistente de IA e repor os valores no fim |

O modo `pseudonimo` lê a chave de `DATAPRIVACY_CHAVE` (mínimo 16 caracteres).
Dados mascarados em `parcial`, `pseudonimo` ou `cofre` podem continuar a ser dados pessoais.

## Pontuação de exposição

`sensibilidade do dado mais grave (até 60) + variedade de tipos (até 20) + volume (até 20)`

É uma heurística para decidir por onde começar, não uma avaliação legal. Os pesos estão em `dataprivacy/risco.py`.

## Limitações

- Não garante encontrar tudo: revê o resultado antes de partilhar.
- PDF digitalizado não é lido (sem OCR), e o resultado de um PDF é um ficheiro de texto.
- Em Word, a formatação dentro dos parágrafos mascarados perde-se. Caixas de texto e notas não são analisadas.
- Em Excel, comentários, fórmulas com dados escritos dentro e nomes de folhas não são tratados.
- Uma avenida citada como lugar público é marcada como morada.
- O BI e o NIF não têm dígito de controlo público, por isso só o formato é verificado.

## Estrutura

```
dataprivacy/detectores.py   detectores angolanos
dataprivacy/motor.py        análise e modos de mascaramento
dataprivacy/ficheiros.py    csv, xlsx, docx, txt, pdf
dataprivacy/bases.py        raio-X de SQL Server e PostgreSQL
dataprivacy/relatorio.py    relatório HTML
dataprivacy/risco.py        pontuação
dataprivacy/api.py, web/    API e interface
avaliacao/                  comparação com o Presidio de origem
tests/                      pip install -r requirements-dev.txt && python -m pytest
```

Todos os dados de exemplo são inventados. Tipo de letra: Archivo (SIL OFL 1.1), incluído em `dataprivacy/web/fontes`.

## Autor

David Ngonde João, [@DavidNJTech](https://github.com/DavidNJTech). Licença MIT.
