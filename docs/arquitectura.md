# Arquitectura da DataPrivacy Solution

> Projecto pessoal e educacional, só com dados inventados. Ver o aviso completo no
> [README](../README.md).

## Visão geral

```mermaid
flowchart LR
    subgraph ENT["Entradas"]
        T["Texto"]
        F["Ficheiros<br>CSV, Excel, Word, TXT, PDF"]
        B[("Bases de dados<br>SQL Server, PostgreSQL")]
    end
    subgraph MOT["Motor de detecção"]
        P["Presidio"]
        S["spaCy em português"]
        D["Detectores próprios"]
        R["Resolução de sobreposições"]
        S --> P
        D --> P
        P --> R
    end
    T --> S
    F --> C["Classificação de colunas<br>nome + forma dos valores"]
    B -- "amostra, só leitura" --> C
    C -- "texto livre" --> S
    R --> K["Pontuação de exposição"]
    C --> K
    R --> M["Protecção"]
    C --> M
    K --> REL["Relatório"]
    M --> COP["Cópia protegida"]
    F -- "tabela" --> A["Teste de anonimato"] --> AN["Cópia anonimizada"]
```

## Fluxo de dados

1. **Entrada.** O texto segue directo para o motor. Os ficheiros são lidos em memória. Das
   bases de dados lê-se uma amostra de cada tabela (200 linhas por omissão).
2. **Classificação de colunas** (`ficheiros.py`). Em tabelas, compara-se o nome da coluna
   com a forma dos valores. Se ambos concordam, a coluna inteira é tratada de uma vez. As
   restantes colunas de texto são analisadas valor a valor.
3. **Detecção** (`motor.py`, `detectores.py`). O spaCy propõe nomes pelo contexto e os
   detectores próprios procuram documentos, contas, telefones, moradas e datas de nascimento.
4. **Sobreposições.** Quando dois detectores disputam o mesmo trecho, ganha o de maior
   confiança; em empate, o detector próprio.
5. **Protecção.** Aplica-se um dos cinco modos ao trecho ou à célula.
6. **Pontuação** (`risco.py`). Soma três partes: o dado mais sensível (até 60), a variedade
   de tipos (até 20) e o volume (até 20).
7. **Teste de anonimato** (`anonimato.py`). Agrupa as pessoas com a mesma combinação de
   características, conta quem fica em grupos pequenos e procura a menor perda de detalhe em
   que no máximo 5% das pessoas ficam em grupos com menos de 5.

## Modos de protecção

| Modo | Exemplo | Reversível? | Para que serve |
|---|---|---|---|
| `parcial` | `N*** M***` | não | leitura humana |
| `etiqueta` | `<NOME>` | não | partilha e publicação |
| `ficticio` | `Catarina Lukamba` | não | testes, formação e demonstrações |
| `pseudonimo` | `NOME_a1b2c3d4e5` | só com a chave e por comparação | cruzar tabelas |
| `cofre` | `<NOME_1>` | sim, com o mapa | trabalhar com IA e repor no fim |

O modo `pseudonimo` usa HMAC-SHA256 e lê a chave da variável `DATAPRIVACY_CHAVE` (mínimo de
16 caracteres). Na linha de comandos, o modo `cofre` cria um ficheiro `.cofre.json` com os
valores originais, que deve ficar em local seguro.

## API

| Método | Caminho | Função |
|---|---|---|
| `POST` | `/api/texto` | analisa e protege um texto |
| `POST` | `/api/ficheiro` | analisa um ficheiro e devolve a cópia protegida |
| `POST` | `/api/anonimato` | mede o anonimato de uma tabela ou devolve a cópia |
| `POST` | `/api/repor` | repõe os valores numa resposta com etiquetas |

A API só aceita pedidos dirigidos a `localhost` ou `127.0.0.1`, o que impede um site aberto
no browser de a usar através de outro domínio.

## Porquê estas escolhas

- **Presidio como base** em vez de um motor feito de raiz: já resolve o registo de
  detectores e o reforço por contexto. O trabalho concentrou-se no que faltava.
- **Sem base de dados própria.** Uma ferramenta de privacidade que guardasse o que analisa
  seria mais um sítio a proteger.
- **Palavra-passe só no terminal.** A interface web não tem login, por isso não recebe
  credenciais de bases de dados.
- **IBAN com erro também é protegido.** Um dígito trocado não o torna inofensivo, por isso é
  assinalado com menos confiança em vez de ignorado.
- **Detector de e-mail próprio.** O de origem tentava descarregar uma lista de domínios da
  internet, o que contrariava a análise local.
- **Interface sem frameworks nem CDN**, para funcionar sem internet e ser fácil de auditar.
