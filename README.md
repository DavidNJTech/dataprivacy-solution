# DataPrivacy Solution

**Encontra dados pessoais angolanos em textos, ficheiros e bases de dados, protege-os e testa se a cópia ficou mesmo anónima. Tudo no próprio computador.**

Python 3.10 a 3.13, Presidio, spaCy, FastAPI, SQL Server e PostgreSQL. Licença MIT.

![Texto com os dados pessoais cobertos por tarjas](docs/ecras/texto-protegido.png)

> **In English:** DataPrivacy Solution detects and masks Angolan personal data (national ID, tax ID, IBAN, phone numbers, names) in text, CSV, Excel, Word, PDF, SQL Server and PostgreSQL. It also measures re-identification risk (k-anonymity) and can replace real data with realistic fictional data. It extends [Presidio](https://github.com/data-privacy-stack/presidio) with recognizers it does not ship for Angola and processes everything locally.

## Índice

1. [O problema](#o-problema)
2. [Resultados](#resultados)
3. [Os ecrãs](#os-ecrãs)
4. [Instalar e usar](#instalar-e-usar)
5. [Raio-X de uma base de dados](#raio-x-de-uma-base-de-dados)
6. [Como funciona](#como-funciona)
7. [Segurança](#segurança)
8. [Limitações](#limitações)
9. [Estrutura do projecto](#estrutura-do-projecto)

## O problema

As empresas angolanas guardam BI, NIF, IBAN e telefones em folhas de cálculo, actas, reclamações e bases de dados. A Lei n.º 22/11 regula o tratamento desses dados, mas primeiro é preciso saber **onde estão**.

As ferramentas internacionais ajudam pouco: o Presidio, uma das mais usadas em código aberto, não reconhece o Bilhete de Identidade, o NIF nem o IBAN de Angola. Este projecto acrescenta essa parte.

## Resultados

Comparação em 1200 frases sintéticas, com o mesmo modelo de português:

| | Presidio de origem | DataPrivacy Solution |
|---|---|---|
| Bilhete de Identidade | 0% | 100% |
| NIF de empresa | 0% | 100% |
| IBAN de Angola | 0% | 100% |
| Telefone | 32% | 100% |
| Nomes das listas internas | 92% | 100% |
| Nomes fora das listas | 79% | 88% |
| **Cobertura total** | **52%** | **98%** |
| **Precisão** | **79%** | **99%** |

**Como ler estes números:** as frases seguem formatos que os detectores conhecem, por isso em documentos reais o resultado será mais baixo. O valor mais representativo é o dos nomes fora das listas (88%). Para repetir a medição: `python avaliacao/avaliar.py`.

## Os ecrãs

Todas as pessoas e números das imagens são inventados.

### 1. Texto: ver o que está exposto

![Dados pessoais assinalados a amarelo](docs/ecras/texto-exposto.png)

Cola-se um texto e a aplicação assinala a amarelo cada dado pessoal. À direita:

- **Exposição:** pontuação de 0 a 100, com o nível (baixa, média, alta ou crítica).
- **Proteger:** os tipos de dados encontrados e quantos há de cada. Desmarcar um tipo deixa-o visível.
- **Forma de proteger:** esconder parte, trocar por dados fictícios, por etiqueta ou por um código fixo.

### 2. Texto: a versão protegida

![Os mesmos dados cobertos por tarjas](docs/ecras/texto-protegido.png)

O botão **Protegido** cobre os dados com tarjas e **Copiar protegido** copia essa versão. O texto continua legível: sabe-se que há um cliente e um IBAN, mas não de quem.

### 3. Dados fictícios: um texto que parece real

![O mesmo texto com dados inventados](docs/ecras/texto-ficticio.png)

Em vez de tarjas, cada dado é trocado por outro inventado com o mesmo formato. Serve para testes, formação e demonstrações. Na mesma operação, a mesma pessoa recebe sempre o mesmo substituto, por isso as linhas continuam a cruzar entre si.

Os números são escolhidos para não corresponderem a contas ou documentos reais: o IBAN tem dígitos de controlo certos mas usa o código de banco 9999, o BI usa a série ZZ, o e-mail usa o domínio reservado `example.com` e o telefone usa o prefixo 900.

### 4. Ficheiros: por onde começar

![Ficheiros ordenados pela exposição](docs/ecras/ficheiros.png)

Aceita vários ficheiros CSV, Excel, Word, TXT e PDF, e ordena-os do mais exposto para o menos. Ao abrir um deles, vê-se em que coluna ou secção está cada dado, incluindo os que estão perdidos no meio de observações. **Descarregar cópia protegida** cria um ficheiro novo e não altera o original.

### 5. Teste de anonimato: sem nomes, ainda dá para saber quem é?

![Quase todas as pessoas são únicas](docs/ecras/anonimato-antes.png)

Tirar os nomes não torna uma tabela anónima. Neste inquérito inventado, já sem nomes, 1198 de 1200 pessoas são as únicas com aquela combinação de sexo, data de nascimento, município e profissão. Cada quadrado é uma pessoa: vermelho quando é única, amarelo em grupos de 2 a 4 e cinzento em grupos de 5 ou mais.

![Depois da sugestão, quase todas se misturam](docs/ecras/anonimato-depois.png)

**Aplicar sugestão** procura a menor perda de detalhe que mistura as pessoas entre si. Também se pode ajustar à mão, por exemplo trocando a data completa pela década, e o quadro muda logo. **Descarregar cópia anonimizada** cria um CSV sem identificadores e sem quem ainda se destacaria.

A técnica chama-se k-anonimato. O valor 5 é uma referência comum, não um limite legal, e o teste só conhece as colunas da tabela: não sabe que outra informação alguém pode ter.

### 6. Bases de dados: o raio-X

![Tabelas com dados pessoais](docs/ecras/bases-de-dados.png)

Mostra o relatório criado pelo comando `base`: que tabelas têm dados pessoais, em que colunas e quantas linhas se estima que afectem. No exemplo, o IBAN foi encontrado numa coluna chamada `ref01`, cujo nome não dava pistas. O raio-X corre no terminal para a palavra-passe nunca passar pelo browser.

### 7. Filtro para IA

![Os quatro passos do filtro](docs/ecras/filtro-ia.png)

Permite usar um assistente de IA sem lhe entregar dados pessoais:

1. Escreve-se o pedido normalmente.
2. A aplicação troca os dados por etiquetas como `<NOME_1>`, e é essa versão que se copia para a IA.
3. Cola-se a resposta da IA.
4. A aplicação repõe os valores verdadeiros.

A correspondência entre etiquetas e valores fica só na página aberta e perde-se ao fechá-la.

### Modo escuro e telemóvel

<img src="docs/ecras/modo-escuro.png" alt="Interface em modo escuro" width="70%"> <img src="docs/ecras/telemovel.png" alt="Interface em ecrã de telemóvel" width="24%">

O modo escuro segue a definição do sistema. As cores e a faixa lateral inspiram-se nos panos samakaka, do sul de Angola.

## Instalar e usar

É preciso Python 3.10 a 3.13.

```bash
git clone https://github.com/DavidNJTech/dataprivacy-solution.git
cd dataprivacy-solution
python -m venv .venv
.venv\Scripts\activate          # Linux e macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m dataprivacy web       # abre em http://127.0.0.1:8000
```

**No VS Code:** abre a pasta, aceita as extensões recomendadas, escolhe o ambiente `.venv` e carrega em F5.

**Na linha de comandos:**

| Para | Comando |
|---|---|
| Analisar uma frase | `python -m dataprivacy texto "Ligar a Nzinga Mbala, 923 456 789"` |
| Medir uma pasta, sem alterar nada | `python -m dataprivacy raiox exemplos` |
| Criar uma cópia protegida | `python -m dataprivacy mascarar exemplos/clientes_ficticios.csv --saida resultado` |
| Testar se uma tabela é anónima | `python -m dataprivacy anonimato exemplos/inquerito_ficticio.csv` |
| Trocar por dados fictícios | `python -m dataprivacy mascarar exemplos/clientes_ficticios.csv --modo ficticio` |
| Analisar uma base de dados | `python -m dataprivacy base --servidor localhost --base NOME` |

**Com Docker** (ainda não testado):

```bash
docker build -t dataprivacy .
docker run --rm -p 127.0.0.1:8000:8000 dataprivacy
```

## Raio-X de uma base de dados

```bash
pip install -r requirements-bases.txt

# base de demonstração, com pessoas inventadas
sqlcmd -S localhost -E -C -i exemplos/demo_sqlserver.sql

# usa a conta do Windows; com login SQL, junta --utilizador NOME
python -m dataprivacy base --servidor localhost --base DataPrivacyDemo --confiar-certificado
```

Para PostgreSQL, junta `--tipo postgres --utilizador NOME`.

Cria na pasta `raiox/`:

| Ficheiro | Conteúdo |
|---|---|
| `relatorio.html` | relatório para ler ou imprimir, só com exemplos mascarados |
| `relatorio.json` | o mesmo, para abrir no ecrã Bases de dados |
| `mascaramento_proposto.sql` | proposta de Dynamic Data Masking para SQL Server, **para rever**; a ferramenta nunca a executa |

As quantidades são estimativas a partir das primeiras 200 linhas de cada tabela (`--amostra` muda isto).

**Estado:** testado num PostgreSQL 16 real. Em SQL Server foram testados o fluxo, com um servidor simulado, e a sintaxe T-SQL. Falta o teste num servidor verdadeiro.

## Como funciona

```mermaid
flowchart LR
    A[Texto, ficheiro<br>ou base de dados] --> B[Detectores angolanos<br>e modelo de português]
    B --> C[Escolha do melhor<br>resultado por trecho]
    C --> D[Pontuação<br>de exposição]
    C --> E[Mascaramento]
    D --> F[Relatório]
    E --> G[Cópia protegida]
```

### O que detecta e como confirma

| Dado | Confirmação |
|---|---|
| Bilhete de Identidade e NIF de cidadão | formato: 9 algarismos, 2 letras, 3 algarismos |
| NIF de 10 algarismos | formato e palavras próximas, como "NIF" ou "contribuinte" |
| IBAN e número de conta | dígitos de controlo Módulo 97-10 (Aviso do BNA n.º 6/15) e ISO 13616 |
| Telefone | indicativo +244 ou formato móvel, com contexto |
| Nome | modelo de português e lista de nomes angolanos |
| E-mail, cartão, IP, IBAN estrangeiro, morada, data de nascimento | padrões e, quando existe, validação |

Em tabelas, junta-se o nome da coluna à forma dos valores. Assim, a coluna `Nome` de uma tabela de produtos não é tomada por nomes de pessoas.

### Formas de proteger

| Modo | Resultado | Para que serve |
|---|---|---|
| `parcial` | `N*** M***` | leitura humana |
| `etiqueta` | `<NOME>` | partilha e publicação |
| `ficticio` | `Catarina Lukamba` | testes, formação e demonstrações |
| `pseudonimo` | `NOME_a1b2c3d4e5` | cruzar tabelas sem ver os dados (HMAC-SHA256) |
| `cofre` | `<NOME_1>` | trabalhar com IA e repor os valores no fim |

O modo `pseudonimo` precisa de uma chave de pelo menos 16 caracteres na variável `DATAPRIVACY_CHAVE`.

### Pontuação de exposição

`dado mais sensível (até 60) + variedade de tipos (até 20) + volume (até 20)`

| Pontos | Nível |
|---|---|
| 0 a 34 | Baixa |
| 35 a 59 | Média |
| 60 a 79 | Alta |
| 80 a 100 | Crítica |

É uma heurística para decidir por onde começar, não uma avaliação legal. Os pesos estão em `dataprivacy/risco.py`.

## Segurança

- **Sem rede:** depois da instalação, a análise não faz ligações à internet. Há um teste que falha se isso mudar.
- **Nada fica guardado:** a interface web não grava textos nem ficheiros em disco.
- **Só neste computador:** responde apenas em `localhost`. Não tem login, por isso não deve ser exposta numa rede sem um proxy com autenticação.
- **Bases de dados:** só executa `SELECT`. Mesmo assim, usa um login limitado a `db_datareader`. A palavra-passe é pedida no terminal ou lida de `DATAPRIVACY_BD_SENHA`.
- **Relatórios:** contêm apenas exemplos mascarados.
- **Cofre na linha de comandos:** o modo `cofre` cria um ficheiro `.cofre.json` com os valores originais, que deve ficar em local seguro.

## Limitações

- O teste de anonimato não mede se um grupo inteiro partilha a mesma resposta sensível.
- Os nomes fictícios vêm de uma lista de nomes comuns, por isso podem coincidir com os de pessoas reais.
- Não garante encontrar tudo. O resultado deve ser revisto antes de ser partilhado.
- Dados protegidos em `parcial`, `pseudonimo` ou `cofre` podem continuar a ser dados pessoais.
- PDF digitalizado não é lido (sem OCR), e a cópia protegida de um PDF é um ficheiro de texto.
- Em Word, perde-se a formatação dentro dos parágrafos protegidos. Caixas de texto e notas não são analisadas.
- Em Excel, comentários, dados escritos dentro de fórmulas e nomes de folhas não são tratados.
- Em bases de dados, vistas, XML, JSON e binários não são analisados. Tabelas sem permissão podem não aparecer.
- Uma avenida citada como lugar público é marcada como morada.

## Estrutura do projecto

```
dataprivacy/
  detectores.py     detectores angolanos
  motor.py          análise e formas de proteger
  ficheiros.py      CSV, Excel, Word, TXT e PDF
  bases.py          raio-X de SQL Server e PostgreSQL
  ficticios.py      dados inventados com formato angolano
  anonimato.py      teste de k-anonimato e sugestão
  risco.py          pontuação de exposição
  relatorio.py      relatório HTML
  api.py            API
  web/              interface
avaliacao/          comparação com o Presidio de origem
exemplos/           dados inventados e scripts das bases de demonstração
tests/              testes automáticos
docs/ecras/         imagens deste documento
```

Para correr os testes:

```bash
pip install -r requirements-bases.txt -r requirements-dev.txt
python -m pytest
```

## Próximos passos

- [ ] Testar num SQL Server verdadeiro
- [ ] Ler PDF digitalizados (OCR)
- [ ] Alargar a lista de nomes angolanos
- [ ] Medir os resultados em documentos reais anonimizados

## Autor e licença

**David Ngonde João** ([@DavidNJTech](https://github.com/DavidNJTech) no GitHub)

Código com licença [MIT](LICENSE). Tipo de letra Archivo com licença SIL OFL 1.1, incluída em `dataprivacy/web/fontes`.
