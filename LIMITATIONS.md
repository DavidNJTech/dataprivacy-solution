# Limitações: o que faz e o que não faz

Este ficheiro explica o que **não** se deve esperar deste protótipo.

## Detecção

- **Não garante encontrar tudo.** O resultado deve ser revisto antes de ser partilhado.
- **Medida só em frases sintéticas**, que seguem formatos conhecidos. Falta medir em
  documentos reais, com autorização.
- **Nomes pouco comuns podem escapar.** Fora das listas, a cobertura foi de 88%.
- **O BI e o NIF só são confirmados pelo formato**, porque não conheço um dígito de controlo
  público.
- **Formatos de um só país.** Documentos, contas e telefones seguem os formatos de Angola.
- **Uma avenida citada como lugar público** é marcada como morada.

## Protecção e anonimato

- **Dados protegidos podem continuar a ser dados pessoais**, sobretudo nos modos `parcial`,
  `pseudonimo` e `cofre`.
- **O teste de anonimato só conhece as colunas da tabela.** Não sabe que outra informação
  alguém pode ter.
- **Não mede se um grupo inteiro partilha a mesma resposta sensível.** Nesse caso, sabe-se a
  resposta sem saber quem é a pessoa.
- **O valor 5 é uma referência comum**, não um limite legal.
- **Os nomes fictícios** podem coincidir com os de pessoas reais.

## Ficheiros

- **PDF digitalizado não é lido** (sem OCR). A cópia protegida de um PDF é um ficheiro de texto.
- **Word:** perde-se a formatação dentro dos parágrafos protegidos. Caixas de texto e notas
  não são analisadas.
- **Excel:** comentários, dados escritos dentro de fórmulas e nomes de folhas não são tratados.

## Bases de dados

- **As quantidades são estimativas** a partir das primeiras linhas de cada tabela.
- **Vistas, XML, JSON e binários** não são analisados.
- **Tabelas sem permissão** podem nem aparecer no relatório.
- **SQL Server:** falta o teste num servidor verdadeiro.

## Operação

- **Sem login nem perfis de utilizador.** Foi feita para uma pessoa, no seu computador.
- **Sem histórico.** Não guarda resultados para comparar ao longo do tempo.
- **A imagem Docker** está incluída, mas por testar.

## Em resumo

Este projecto demonstra **detecção de dados pessoais, anonimização e desenho de produto**.
Não é um produto de DLP, nem uma certificação de conformidade.
