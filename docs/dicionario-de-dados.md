# Dicionário de dados

## Tipos reconhecidos

| Código | Dado | Regra | Peso na exposição |
|---|---|---|---|
| `AO_BI` | Bilhete de Identidade e NIF de cidadão | 9 algarismos + 2 letras + 3 algarismos | 55 |
| `AO_NIF` | NIF de 10 algarismos | formato + palavras próximas, como "NIF" | 20 |
| `AO_IBAN` | IBAN | `AO` + 23 algarismos, com controlo ISO 13616 e Módulo 97-10 | 50 |
| `AO_NBA` | número de conta | 21 algarismos com controlo Módulo 97-10 certo | 50 |
| `AO_TELEFONE` | telefone | indicativo +244 ou formato móvel, com contexto | 30 |
| `PERSON` | nome | modelo de português + lista de nomes | 25 |
| `EMAIL_ADDRESS` | e-mail | formato | 30 |
| `DATA_NASCIMENTO` | data de nascimento | data junto de "nascido", "nascimento" ou nome da coluna | 35 |
| `MORADA` | morada | "Rua", "Avenida", "Bairro" e semelhantes + nome próprio | 35 |
| `CREDIT_CARD` | cartão | formato e dígito de controlo | 60 |
| `IBAN_CODE` | IBAN estrangeiro | formato e controlo por país | 50 |
| `IP_ADDRESS` | endereço IP | formato | 15 |

O peso entra na pontuação de exposição. É uma escolha do autor para ordenar prioridades, não
um critério legal.

## Níveis de exposição

| Pontos | Nível |
|---|---|
| 0 | sem dados pessoais encontrados |
| 1 a 34 | baixa |
| 35 a 59 | média |
| 60 a 79 | alta |
| 80 a 100 | crítica |

## Dados fictícios

| Dado | Como se evita um valor real |
|---|---|
| Bilhete de Identidade | série `ZZ` |
| IBAN e conta | código de banco `9999`, com dígitos de controlo certos |
| Telefone | prefixo `900` |
| E-mail | domínio reservado `example.com` |
| Cartão | número público de teste |
| Endereço IP | gama reservada a documentação |
| Nome | combinação ao acaso de nomes comuns; pode coincidir com o de uma pessoa real |

## Ficheiros de exemplo

| Ficheiro | Conteúdo |
|---|---|
| `exemplos/clientes_ficticios.csv` | 50 clientes inventados, com observações em texto livre |
| `exemplos/inquerito_ficticio.csv` | 1200 respostas sem nomes, para o teste de anonimato |
| `exemplos/demo_sqlserver.sql` e `demo_postgres.sql` | clientes, contas, reclamações, produtos e movimentos |
