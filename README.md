<p align="center"><img src="docs/branding/logotipo.png" alt="DataPrivacy Solution: encontrar, proteger e testar dados pessoais" width="520"/></p>

# DataPrivacy Solution

> ⚠️ **Aviso:** Este é um **projecto pessoal e educacional**, construído de forma
> independente por David Ngonde João como peça de portfólio. **Não tem ligação a
> nenhuma empresa nem usa dados reais.** Todas as pessoas, contas e documentos dos
> exemplos e das imagens são **inventados**. É um protótipo: não substitui uma
> avaliação de protecção de dados nem garante o cumprimento da lei.

## O problema (contexto)

As organizações guardam dados pessoais em folhas de cálculo, actas, reclamações e
bases de dados, muitas vezes sem saber ao certo onde. Daí nascem três riscos:

1. **Não se protege o que não se encontra.** Um IBAN pode estar numa coluna chamada
   `ref01` ou no meio de uma observação.
2. **Tirar os nomes não chega.** A combinação de data de nascimento, município e
   profissão pode apontar para uma só pessoa.
3. **Os pedidos a assistentes de IA levam dados pessoais** para fora da organização.

Este projecto responde aos três numa só ferramenta, que corre no próprio computador.

## Arquitectura

![Arquitectura: das fontes de dados à cópia segura](docs/arquitectura.png)

```
Texto, ficheiros, bases --> Motor de detecção --> Pontuação --> Relatório
                                             |--> Protecção --> Cópia protegida
Tabela (CSV, Excel) ------> Teste de anonimato --> Sugestão --> Cópia anonimizada
```

Fluxo detalhado e razões de cada escolha em
[`docs/arquitectura.md`](docs/arquitectura.md).

## Stack

Python 3.10 a 3.13 · Presidio · spaCy (português) · FastAPI · HTML, CSS e JavaScript sem
frameworks · SQL Server (`mssql-python`) · PostgreSQL (`psycopg`) · openpyxl ·
python-docx · pypdf · pytest

## Dados que reconhece

| Grupo | Dados | Como confirma |
|---|---|---|
| **Identificação** | Bilhete de Identidade, NIF | formato e palavras próximas |
| **Contas** | IBAN, número de conta, cartão | dígitos de controlo |
| **Contactos** | telefone, e-mail, morada | formato e contexto |
| **Pessoa** | nome, data de nascimento | modelo de português, lista de nomes e contexto |
| **Técnicos** | endereço IP | formato |

Os formatos de documentos, contas e telefones são os de Angola. Ver o detalhe em
[`docs/dicionario-de-dados.md`](docs/dicionario-de-dados.md).

## Como correr localmente

Pré-requisito: Python 3.10 a 3.13.

```bash
git clone https://github.com/DavidNJTech/dataprivacy-solution.git
cd dataprivacy-solution
python -m venv .venv
.venv\Scripts\activate          # Linux e macOS: source .venv/bin/activate
pip install -r requirements.txt

python -m dataprivacy web
```

| Serviço | URL |
|---|---|
| Interface | http://127.0.0.1:8000 |
| API (Swagger) | http://127.0.0.1:8000/docs (esta página carrega recursos da internet) |

**No VS Code:** abre a pasta, aceita as extensões recomendadas, escolhe o ambiente
`.venv` e carrega em **F5**.

**Na linha de comandos:**

| Para | Comando |
|---|---|
| Analisar uma frase | `python -m dataprivacy texto "Ligar a Nzinga Mbala, 923 456 789"` |
| Medir uma pasta, sem alterar nada | `python -m dataprivacy raiox exemplos` |
| Criar uma cópia protegida | `python -m dataprivacy mascarar exemplos/clientes_ficticios.csv --saida resultado` |
| Trocar por dados fictícios | `python -m dataprivacy mascarar exemplos/clientes_ficticios.csv --modo ficticio` |
| Testar se uma tabela é anónima | `python -m dataprivacy anonimato exemplos/inquerito_ficticio.csv` |
| Analisar uma base de dados | `python -m dataprivacy base --servidor localhost --base NOME` |

## A interface, ecrã a ecrã

O menu lateral tem cinco áreas. A interface adapta-se ao telemóvel e segue o modo claro
ou escuro do sistema.

### 1. Texto: o que está exposto

![Texto com os dados pessoais assinalados a amarelo](docs/ecras/texto-exposto.png)

Abre com uma reclamação inventada já analisada. Cada dado pessoal aparece a amarelo.

| Elemento | O que faz |
|---|---|
| **Exposto / Protegido** | alterna entre o texto original e a versão protegida |
| **Editar texto** | permite colar outro texto; depois carrega-se em **Analisar texto** |
| **Copiar protegido** | copia a versão sem dados pessoais |
| **Exposição** | pontuação de 0 a 100 e nível: baixa, média, alta ou crítica |
| **Proteger** | tipos de dados encontrados e quantos há; desmarcar um tipo deixa-o visível |
| **Forma de proteger** | esconder parte, dados fictícios, etiqueta ou código fixo |

### 2. Texto: a versão protegida

![O mesmo texto com os dados cobertos por tarjas](docs/ecras/texto-protegido.png)

Os dados ficam cobertos por tarjas e o texto continua a fazer sentido: percebe-se que uma
cliente pede uma devolução para um IBAN, mas não quem é.

### 3. Texto: dados fictícios

![O mesmo texto com dados inventados](docs/ecras/texto-ficticio.png)

Cada dado é trocado por outro inventado com o mesmo formato, útil para testes, formação e
demonstrações. Dentro da mesma operação, a mesma pessoa recebe sempre o mesmo substituto.
Os números evitam corresponder a contas ou documentos reais: o IBAN tem dígitos de
controlo certos, mas usa o código de banco 9999.

### 4. Ficheiros: por onde começar

![Ficheiros ordenados pela exposição](docs/ecras/ficheiros.png)

| Elemento | O que faz |
|---|---|
| **Zona de largar** | recebe vários ficheiros CSV, Excel, Word, TXT ou PDF, até 10 MB cada |
| **Cópia protegida** | escolhe a forma de proteger, antes de juntar os ficheiros |
| **Lista** | ordena os ficheiros do mais exposto para o menos |
| **+ / −** | mostra em que coluna ou secção está cada dado, com um exemplo mascarado |
| **Descarregar cópia protegida** | cria um ficheiro novo; o original não é alterado |

No exemplo, a ferramenta encontra também nomes e telefones escondidos na coluna
*Observações*.

### 5. Teste de anonimato: sem nomes, ainda dá para saber quem é?

![Antes: quase todas as pessoas são únicas](docs/ecras/anonimato-antes.png)

Num inquérito inventado e já sem nomes, **1198 de 1200 pessoas são únicas** pela
combinação de sexo, data de nascimento, município e profissão. Cada quadrado é uma pessoa.

| Cor | Significado |
|---|---|
| 🟥 Vermelho | única: ninguém tem a mesma combinação |
| 🟨 Amarelo | está num grupo de 2 a 4 pessoas |
| ⬜ Cinzento | está num grupo de 5 ou mais |

![Depois: quase todas se misturam](docs/ecras/anonimato-depois.png)

| Elemento | O que faz |
|---|---|
| **O que se sabe da pessoa** | define o detalhe de cada coluna: manter, só o ano, década, retirar ou *não identifica* |
| **Aplicar sugestão** | procura a menor perda de detalhe que mistura as pessoas entre si |
| **Descarregar cópia anonimizada** | cria um CSV sem identificadores e sem quem ainda se destaca |

Aqui, retirar a data de nascimento baixa as pessoas únicas de 1198 para **8**. A cópia
deixa de fora as 37 que ficam em grupos com menos de 5.

### 6. Bases de dados: o raio-X

![Tabelas com dados pessoais](docs/ecras/bases-de-dados.png)

| Elemento | O que faz |
|---|---|
| **Comando** | o raio-X corre no terminal, para a palavra-passe nunca passar pelo browser |
| **Abrir relatório** | lê o `relatorio.json` criado pelo comando, sem o enviar para lado nenhum |
| **Ver um exemplo** | mostra o relatório da base de demonstração |
| **Tabelas** | por ordem de exposição, com colunas, tipo de dado, exemplo mascarado e estimativa |

No exemplo, o IBAN é encontrado na coluna `ref01`, cujo nome não dava pistas.

### 7. Filtro para IA

![Os quatro passos do filtro](docs/ecras/filtro-ia.png)

1. Escreve-se o pedido normalmente.
2. A aplicação troca os dados por etiquetas, como `<NOME_1>`. É esta versão que se copia
   para o assistente de IA.
3. Cola-se a resposta da IA.
4. A aplicação repõe os dados verdadeiros.

A ligação entre etiquetas e dados fica só na página aberta e perde-se ao fechá-la.

### Modo escuro e telemóvel

<p>
<img src="docs/ecras/modo-escuro.png" alt="Interface em modo escuro" width="70%">
<img src="docs/ecras/telemovel.png" alt="Interface no telemóvel" width="24%">
</p>

## Raio-X de uma base de dados

```bash
pip install -r requirements-bases.txt

# base de demonstração, com pessoas inventadas
sqlcmd -S localhost -E -C -i exemplos/demo_sqlserver.sql

# usa a conta do Windows; com login SQL, junta --utilizador NOME
python -m dataprivacy base --servidor localhost --base DataPrivacyDemo --confiar-certificado
```

Para PostgreSQL, junta `--tipo postgres --utilizador NOME`. O comando cria a pasta
`raiox/` com:

| Ficheiro | Conteúdo |
|---|---|
| `relatorio.html` | relatório para ler ou imprimir |
| `relatorio.json` | o mesmo, para abrir no ecrã Bases de dados |
| `mascaramento_proposto.sql` | proposta de Dynamic Data Masking (SQL Server), **para rever**; nunca é executada |

## Resultados e validação

Comparação em 1200 frases sintéticas, com o mesmo modelo de português:

| | Presidio de origem | DataPrivacy Solution |
|---|---|---|
| Bilhete de Identidade, NIF e IBAN | 0% | 100% |
| Telefone | 32% | 100% |
| Nomes das listas internas | 92% | 100% |
| Nomes fora das listas | 79% | 88% |
| **Cobertura total** | **52%** | **98%** |
| **Precisão** | **79%** | **99%** |

**Como ler estes números:** as frases seguem formatos que os detectores conhecem, por isso
em documentos reais o resultado será mais baixo. O valor mais representativo é o dos nomes
fora das listas (88%).

| O que foi testado | Estado |
|---|---|
| Testes automáticos em Windows e Linux | ✅ |
| Raio-X num PostgreSQL 16 real | ✅ |
| Raio-X em SQL Server | ⚠️ só com servidor simulado e validação da sintaxe T-SQL |
| Imagem Docker | ⚠️ incluída, por testar |

Para repetir:

```bash
pip install -r requirements-bases.txt -r requirements-dev.txt
python -m pytest
python avaliacao/avaliar.py
```

## Segurança

- **Sem rede:** depois de instalada, a análise não faz ligações à internet. Há um teste que
  falha se isso mudar.
- **Nada fica guardado:** a interface web não grava textos nem ficheiros em disco.
- **Só neste computador:** responde apenas em `localhost`. Não tem login, por isso não deve
  ser exposta numa rede sem um proxy com autenticação.
- **Bases de dados:** só executa consultas de leitura. Mesmo assim, usa um login limitado a
  `db_datareader`.
- **Relatórios:** contêm apenas exemplos mascarados.

## Limitações

É um protótipo e não garante encontrar todos os dados pessoais. Ver a lista completa e
honesta em [`LIMITATIONS.md`](LIMITATIONS.md).

## Estrutura do repositório

```
dataprivacy-solution/
├── README.md
├── LICENSE
├── LIMITATIONS.md
├── Dockerfile
├── dataprivacy/
│   ├── detectores.py    # documentos, contas, telefones, nomes e moradas
│   ├── motor.py         # análise e formas de proteger
│   ├── ficticios.py     # dados inventados com o mesmo formato
│   ├── anonimato.py     # teste de k-anonimato e sugestão
│   ├── ficheiros.py     # CSV, Excel, Word, TXT e PDF
│   ├── bases.py         # raio-X de SQL Server e PostgreSQL
│   ├── risco.py         # pontuação de exposição
│   ├── relatorio.py     # relatório HTML
│   ├── api.py           # FastAPI
│   └── web/             # interface
├── avaliacao/           # comparação com o Presidio de origem
├── exemplos/            # dados inventados e scripts das bases de demonstração
├── tests/               # testes automáticos
└── docs/                # arquitectura, dicionário de dados, imagens e logótipo
```

## Autor e posicionamento

**David Ngonde João** ([@DavidNJTech](https://github.com/DavidNJTech)): analista de dados,
com certificações ISO/IEC 27001 e ISO/IEC 27701 Lead Auditor. Este projecto junta as três
áreas em que trabalho: dados, privacidade e cibersegurança.

---

## English summary

**DataPrivacy Solution** is a personal, educational portfolio project that finds personal
data in text, files and databases, protects it, and tests whether the result is really
anonymous. **It is not affiliated with any company and uses no real data**: every person,
account and document shown is fictional.

It extends [Presidio](https://github.com/data-privacy-stack/presidio) and spaCy with custom
recognizers for Angolan IDs, tax numbers, bank accounts and phone numbers. It offers partial
masking, labels, keyed pseudonyms and realistic fictional data, a k-anonymity test with
suggested generalisation, read-only scanning of SQL Server and PostgreSQL, and a filter that
masks prompts before they reach an AI assistant. Analysis runs locally.

On 1,200 synthetic sentences, coverage rose from 52% (stock Presidio) to 98%; expect lower
figures on real documents. Run it with `python -m dataprivacy web`. See
[`docs/arquitectura.md`](docs/arquitectura.md) for the design and
[`LIMITATIONS.md`](LIMITATIONS.md) for what it does not do.

## License

MIT, ver [`LICENSE`](LICENSE). O tipo de letra Archivo tem licença SIL OFL 1.1, incluída em
`dataprivacy/web/fontes`.
