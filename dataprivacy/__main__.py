"""Linha de comandos: python -m dataprivacy --help"""
import argparse
import getpass
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from .ficheiros import EXTENSOES, processar
from .motor import MODOS, ROTULOS, Mascarador, analisar


def _base(a):
    from . import bases, relatorio
    if a.amostra < 1:
        raise ValueError("A amostra tem de ter pelo menos 1 linha.")
    senha = os.environ.get("DATAPRIVACY_BD_SENHA")
    if a.utilizador and senha is None:
        if not sys.stdin.isatty():
            raise ValueError("Define a palavra-passe na variável DATAPRIVACY_BD_SENHA.")
        senha = getpass.getpass(f"Palavra-passe de {a.utilizador}: ")
    try:
        if a.tipo == "sqlserver":
            lig = bases.ligar_sqlserver(a.servidor, a.base, a.utilizador, senha, a.confiar_certificado)
        else:
            lig = bases.ligar_postgres(a.servidor, a.base, a.utilizador, senha)
    except ImportError as e:
        raise ValueError(f"Falta o driver ({e.name}). Corre: pip install -r requirements-bases.txt")
    except Exception as e:
        raise ValueError(f"Não foi possível ligar a {a.servidor}/{a.base}: {e}")
    try:
        rel = bases.raiox(lig, bases.SqlServer() if a.tipo == "sqlserver" else bases.PostgreSQL(), a.amostra, a.esquema,
                          lambda t: print(f"  a ler {t}", file=sys.stderr))
    finally:
        lig.close()
    a.saida.mkdir(parents=True, exist_ok=True)
    (a.saida / "relatorio.html").write_text(
        relatorio.html(rel, a.base, datetime.now().strftime("%d/%m/%Y %H:%M")), encoding="utf-8")
    (a.saida / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    if a.tipo == "sqlserver" and rel["tabelas"]:
        (a.saida / "mascaramento_proposto.sql").write_text(bases.script_mascaramento(rel), encoding="utf-8-sig")
    for t in rel["tabelas"]:
        print(f"{t['risco']['pontos']:>3}  {t['risco']['nivel']:<8} {t['esquema']}.{t['tabela']} ({t['linhas']} linhas)")
        for c in t["colunas"]:
            print(f"       {c['nome']}: {ROTULOS.get(c['entidade'], c['entidade'])} {c['percentagem']:g}%")
    for f in rel["nao_lidas"]:
        print(f"  Não lida: {f}")
    print(f"{len(rel['tabelas'])} de {rel['tabelas_vistas']} tabelas com dados pessoais. Relatório: {a.saida / 'relatorio.html'}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="dataprivacy", description="Detecta e mascara dados pessoais angolanos.")
    s = p.add_subparsers(dest="cmd", required=True)
    t = s.add_parser("texto", help="analisa e mascara uma frase")
    t.add_argument("texto")
    r = s.add_parser("raiox", help="mede a exposição de um ficheiro ou pasta, sem alterar nada")
    r.add_argument("caminho", type=Path)
    r.add_argument("--json", type=Path, help="guarda o relatório completo")
    f = s.add_parser("mascarar", help="cria uma cópia mascarada de um ficheiro")
    f.add_argument("ficheiro", type=Path)
    f.add_argument("--saida", type=Path, default=Path("."))
    for x in (t, f):
        x.add_argument("--modo", choices=MODOS, default="parcial")
    k = s.add_parser("anonimato", help="mede quantas pessoas continuam identificáveis numa tabela sem nomes")
    k.add_argument("ficheiro", type=Path)
    b = s.add_parser("base", help="mede a exposição de uma base de dados, só com leitura")
    b.add_argument("--tipo", choices=("sqlserver", "postgres"), default="sqlserver")
    b.add_argument("--servidor", required=True, help=r"ex.: localhost ou PC\SQLEXPRESS")
    b.add_argument("--base", required=True)
    b.add_argument("--utilizador", help="sem isto, o SQL Server usa a conta do Windows")
    b.add_argument("--confiar-certificado", action="store_true", help="aceita certificado não verificado (só local)")
    b.add_argument("--esquema", action="append", help="limita a um esquema; pode repetir-se")
    b.add_argument("--amostra", type=int, default=200, help="linhas lidas por tabela (padrão: 200)")
    b.add_argument("--saida", type=Path, default=Path("raiox"))
    w = s.add_parser("web", help="abre a interface em http://127.0.0.1:8000")
    w.add_argument("--porta", type=int, default=8000)
    a = p.parse_args(argv)

    if a.cmd == "web":
        import uvicorn
        uvicorn.run("dataprivacy.api:app", host="127.0.0.1", port=a.porta)
        return 0
    try:
        if a.cmd == "anonimato":
            from .anonimato import K, NIVEIS, Teste
            t = Teste(a.ficheiro.name, a.ficheiro.read_bytes())
            r = t.relatorio()
            print(f"{r['unicas']} de {r['pessoas']} pessoas são únicas, mesmo sem {', '.join(r['directas']) or 'identificadores'}.")
            print(f"{r['expostas']} estão em grupos com menos de {K}. Colunas usadas: {', '.join(t._activas()) or 'nenhuma'}.")
            if r["sugestao"]:
                for c, n in r["sugestao"]["niveis"].items():
                    print(f"  {c}: {NIVEIS[t.tipos[c]][n]}")
                print(f"Com esta sugestão ficam {r['sugestao']['expostas']} em grupos com menos de {K}.")
            return 0
        if a.cmd == "base":
            return _base(a)
        if a.cmd == "raiox":
            fich = [a.caminho] if a.caminho.is_file() else sorted(
                x for x in a.caminho.rglob("*") if x.is_file() and x.suffix.lower() in EXTENSOES)
            if not fich:
                raise ValueError(f"Nenhum ficheiro suportado em {a.caminho}")
            rels = []
            for x in fich:
                try:
                    rel = processar(x.name, x.read_bytes(), Mascarador("etiqueta"))[0]
                except Exception as e:  # um ficheiro estragado não pára a pasta
                    print(f"  !  {x}: não foi lido ({e})", file=sys.stderr)
                    continue
                rel["ficheiro"] = str(x)
                rels.append(rel)
            rels.sort(key=lambda z: -z["risco"]["pontos"])
            for z in rels:
                tipos = ", ".join(f"{ROTULOS.get(k, k)} {v}" for k, v in z["contagens"].items())
                print(f"{z['risco']['pontos']:>3}  {z['risco']['nivel']:<19} {z['ficheiro']}\n     {tipos or '-'}")
                for av in z["avisos"]:
                    print(f"     Aviso: {av}")
            if a.json:
                a.json.write_text(json.dumps(rels, ensure_ascii=False, indent=2), encoding="utf-8")
            return 0
        m = Mascarador(a.modo, os.environ.get("DATAPRIVACY_CHAVE"))
        if a.cmd == "texto":
            ach = analisar(a.texto)
            print(m.texto(a.texto, ach))
            for x in ach:
                print(f"  {ROTULOS.get(x.entidade, x.entidade):<24}{x.confianca:.2f}")
        else:
            rel, nome, dados = processar(a.ficheiro.name, a.ficheiro.read_bytes(), m)
            a.saida.mkdir(parents=True, exist_ok=True)
            (a.saida / nome).write_bytes(dados)
            print(f"{a.saida / nome}: {sum(rel['contagens'].values())} valores mascarados")
            if m.cofre:
                c = a.saida / (nome + ".cofre.json")
                c.write_text(json.dumps(m.cofre, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"{c}: contém os valores originais, guarda-o em local seguro")
    except (ValueError, OSError) as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
