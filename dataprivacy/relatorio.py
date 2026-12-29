"""Relatório HTML do raio-X de uma base de dados (um só ficheiro, sem recursos externos)."""
from html import escape as h

from .motor import ROTULOS

_CSS = """:root{--f:#ebe7ec;--p:#fff;--t:#1b1418;--s:#66595f;--l:#d3cbd2;--c:#b3142b}
@media(prefers-color-scheme:dark){:root{--f:#1d161a;--p:#2a2126;--t:#f4edf0;--s:#b9a9b1;--l:#4a3d44;--c:#d8304a}}
body{margin:0;background:var(--f);color:var(--t);font:16px/1.5 Archivo,"Segoe UI",system-ui,sans-serif}main{max-width:1000px;margin:auto;padding:32px 20px}
h1{font-weight:760;letter-spacing:-.015em;font-size:32px;margin:0}h2{font-size:18px;margin:0;overflow-wrap:anywhere}.s{color:var(--s)}section{background:var(--p);border-top:5px solid var(--c);padding:16px 20px;margin:16px 0;break-inside:avoid}
.topo{display:flex;justify-content:space-between;gap:16px;align-items:baseline}.topo b{font-size:26px;white-space:nowrap}.r{overflow-x:auto}
table{border-collapse:collapse;width:100%;margin-top:8px}th,td{text-align:left;padding:7px 12px 7px 0;border-bottom:1px solid var(--l)}th{color:var(--s);font-weight:500;font-size:14px}.n{text-align:right;font-variant-numeric:tabular-nums}"""


def _n(x):
    return f"{x:,}".replace(",", " ")


def html(rel: dict, base: str, data: str) -> str:
    ts = rel["tabelas"]
    p = [f'<!DOCTYPE html><html lang="pt"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         f"<title>Raio-X de {h(base)}</title><style>{_CSS}</style></head><body><main><h1>Raio-X de {h(base)}</h1>"
         f'<p class="s">{h(rel["motor"])}, {h(data)}. {len(ts)} de {rel["tabelas_vistas"]} tabelas têm dados pessoais. '
         f'Amostra até {rel["amostra"]} linhas por tabela; as quantidades são estimativas.</p>']
    for t in ts:
        p.append(f'<section><div class="topo"><h2>{h(t["esquema"])}.{h(t["tabela"])}</h2><b>{t["risco"]["pontos"]}/100</b></div>'
                 f'<div class="s">Exposição: {h(t["risco"]["nivel"])}. {_n(t["linhas"])} linhas.</div><div class="r"><table><tr><th>Coluna</th><th>Dado</th>'
                 '<th>Exemplo mascarado</th><th class="n">Na amostra</th><th class="n">Estimativa</th></tr>')
        for c in t["colunas"]:
            onde = "" if c["coluna_inteira"] else ' <span class="s">(em texto)</span>'
            p.append(f'<tr><td>{h(c["nome"])}</td><td>{h(ROTULOS.get(c["entidade"], c["entidade"]))}{onde}</td><td>{h(c["exemplo"])}</td>'
                     f'<td class="n">{c["percentagem"]:g}%</td><td class="n">{_n(c["estimativa"])}</td></tr>')
        p.append("</table></div></section>")
    for tit, k in (("Tabelas que não foi possível ler", "nao_lidas"), ("Colunas não analisadas", "colunas_nao_analisadas")):
        if rel[k]:
            p.append(f"<section><h2>{tit}</h2><ul>" + "".join(f"<li>{h(x)}</li>" for x in rel[k]) + "</ul></section>")
    p.append('<p class="s">A pontuação ordena prioridades e não é uma avaliação legal.</p></main></body></html>')
    return "".join(p)
