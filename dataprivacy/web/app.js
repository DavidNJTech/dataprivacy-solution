"use strict";
const $ = (id) => document.getElementById(id);
const el = (tag, texto, classe) => {
  const e = document.createElement(tag);
  if (texto != null) e.textContent = texto;
  if (classe) e.className = classe;
  return e;
};
function descarregar(nome, base64) {
  const a = el("a");
  a.download = nome;
  a.href = URL.createObjectURL(new Blob([Uint8Array.from(atob(base64), (c) => c.charCodeAt(0))]));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
const n = (x) => x.toLocaleString("pt-PT");

async function pedir(url, corpo, erro, botao) {
  $(erro).textContent = "";
  if (botao) botao.disabled = true;
  try {
    const ficheiro = corpo instanceof FormData;
    const r = await fetch(url, {
      method: "POST", body: ficheiro ? corpo : JSON.stringify(corpo),
      headers: ficheiro ? {} : { "Content-Type": "application/json" },
    });
    const j = await r.json();
    if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "O texto passa o limite de 100 000 caracteres.");
    return j;
  } catch (e) {
    $(erro).textContent = e instanceof TypeError ? "O servidor não responde. Confirma que a aplicação está a correr no terminal." : e.message;
    return null;
  } finally {
    if (botao) botao.disabled = false;
  }
}

async function copiar(texto, botao) {
  if (!texto) return;
  const antes = botao.dataset.nome || (botao.dataset.nome = botao.textContent);
  try { await navigator.clipboard.writeText(texto); botao.textContent = "Copiado"; }
  catch { botao.textContent = "Não foi possível copiar"; }
  setTimeout(() => { botao.textContent = antes; }, 1600);
}

function escala(risco) {
  const d = el("div", null, "escala"), p = el("p");
  if (!risco.pontos) { p.append(el("strong", "Sem dados pessoais encontrados")); }
  else p.append("Exposição ", el("strong", { Baixo: "baixa", "Médio": "média", Alto: "alta", "Crítico": "crítica" }[risco.nivel]), `, ${risco.pontos} em 100`);
  const r = el("div", null, "regua");
  r.setAttribute("aria-hidden", "true");
  [0, 35, 60, 80].forEach((min) => r.append(el("i", null, risco.pontos && risco.pontos >= min ? "on" : "")));
  if (risco.pontos) { const m = el("b"); m.style.left = Math.min(risco.pontos, 99) + "%"; r.append(m); }
  d.append(p, r);
  return d;
}

function tabela(cab, linhas) {
  const t = el("table"), h = el("tr");
  cab.forEach((c) => h.append(el("th", c)));
  t.append(h);
  linhas.forEach((l) => { const r = el("tr"); l.forEach((c) => r.append(el("td", c))); t.append(r); });
  return t;
}

function item(titulo, sub, risco, aberto) {
  const d = el("details", null, "item"), s = el("summary"), a = el("div"), c = el("div", null, "corpo");
  d.open = aberto; d.dataset.pontos = risco.pontos;
  a.append(el("h2", titulo), el("small", sub));
  s.append(a, escala(risco)); d.append(s, c);
  return [d, c];
}

/* navegação */
function mostrar() {
  const v = ["texto", "ficheiros", "anonimato", "bases", "ia"].find((x) => location.hash === "#" + x) || "texto";
  document.querySelectorAll(".vista").forEach((s) => { s.hidden = s.id !== "v-" + v; });
  document.querySelectorAll("nav a").forEach((a) => a.hash === "#" + v ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  scrollTo(0, 0);
  if (v === "anonimato") pintar();
}
addEventListener("hashchange", mostrar);

/* texto */
let estado = null, protegido = false;
const fora = new Set();

// O servidor conta caracteres Unicode; Array.from evita desvios com emojis.
function partes() {
  const c = Array.from(estado.texto), out = [];
  let i = 0;
  for (const a of estado.achados) {
    if (a.inicio > i) out.push({ t: c.slice(i, a.inicio).join("") });
    out.push({ t: c.slice(a.inicio, a.fim).join(""), a });
    i = a.fim;
  }
  out.push({ t: c.slice(i).join("") });
  return out;
}
const textoProtegido = () => partes().map((p) => p.a && !fora.has(p.a.entidade) ? p.a.mascara : p.t).join("");

function desenhar() {
  const d = $("doc");
  d.replaceChildren(...partes().map((p) => {
    if (!p.a) return document.createTextNode(p.t);
    const livre = fora.has(p.a.entidade), m = el("mark", protegido && !livre ? p.a.mascara : p.t, livre ? "fora" : "");
    m.title = p.a.rotulo;
    return m;
  }));
  $("b-exposto").setAttribute("aria-pressed", !protegido);
  $("b-protegido").setAttribute("aria-pressed", protegido);
  requestAnimationFrame(() => d.classList.toggle("protegido", protegido));
}

function margem() {
  $("t-escala").replaceChildren(escala(estado.risco));
  const f = $("t-tipos"), por = new Map();
  estado.achados.forEach((a) => por.set(a.entidade, { r: a.rotulo, n: (por.get(a.entidade)?.n || 0) + 1 }));
  f.replaceChildren(el("legend", "Proteger"));
  f.hidden = !por.size;
  por.forEach((v, ent) => {
    const l = el("label"), i = el("input");
    i.type = "checkbox"; i.checked = !fora.has(ent);
    i.onchange = () => { i.checked ? fora.delete(ent) : fora.add(ent); desenhar(); };
    l.append(i, v.r, el("span", v.n)); f.append(l);
  });
}

function editar(sim) {
  $("f-texto").hidden = !sim; $("doc").hidden = sim;
  ["b-exposto", "b-protegido", "b-editar", "b-copiar"].forEach((b) => { $(b).disabled = sim; });
  if (sim) $("entrada").focus();
}

async function analisar(botao) {
  const texto = $("entrada").value;
  if (!texto.trim()) { $("t-erro").textContent = "Cola um texto para analisar."; return; }
  const j = await pedir("/api/texto", { texto, modo: $("t-modo").value }, "t-erro", botao);
  if (!j) return;
  estado = { ...j, texto };
  editar(false); margem(); desenhar();
}
$("f-texto").onsubmit = (e) => { e.preventDefault(); fora.clear(); protegido = false; analisar(e.submitter); };
$("t-modo").onchange = () => { protegido = true; analisar(); };
$("b-exposto").onclick = () => { protegido = false; desenhar(); };
$("b-protegido").onclick = () => { protegido = true; desenhar(); };
$("b-editar").onclick = () => editar(true);
$("b-copiar").onclick = (e) => copiar(textoProtegido(), e.currentTarget);

/* ficheiros */
async function enviar(lista) {
  $("f-erro").textContent = "";
  const erros = [];
  for (const f of lista) {
    const espera = el("p", `A analisar ${f.name}`, "nota");
    $("f-lista").prepend(espera);
    const d = new FormData();
    d.append("ficheiro", f);
    d.append("modo", $("f-modo").value);
    const j = await pedir("/api/ficheiro", d, "f-erro");
    espera.remove();
    if (!j) { erros.push(`${f.name}: ${$("f-erro").textContent}`); continue; }
    const r = j.relatorio, total = Object.values(r.contagens).reduce((a, b) => a + b, 0);
    const [it, corpo] = item(r.ficheiro, total ? `${n(total)} ${total === 1 ? "dado pessoal" : "dados pessoais"}` : "Nada a proteger", r.risco, lista.length === 1);
    if (total) corpo.append(tabela(["Onde", "Dado", "Exemplo protegido", "Quantos"], r.locais.map((l) => [l.local, l.rotulo, l.exemplo, n(l.ocorrencias)])));
    r.avisos.forEach((a) => corpo.append(el("p", a, "nota")));
    if (total) {
      const a = el("a", "Descarregar cópia protegida", "cheio");
      a.download = j.nome; a.style.textDecoration = "none";
      a.href = URL.createObjectURL(new Blob([Uint8Array.from(atob(j.conteudo), (c) => c.charCodeAt(0))]));
      corpo.append(a);
    }
    const seguinte = [...$("f-lista").children].find((x) => +x.dataset.pontos < r.risco.pontos);
    $("f-lista").insertBefore(it, seguinte || null);
  }
  $("f-erro").textContent = erros.join(" ");
}
$("fich").onchange = (e) => { const l = [...e.target.files]; e.target.value = ""; enviar(l); };
const zona = $("zona");
["dragover", "dragleave", "drop"].forEach((t) => zona.addEventListener(t, (e) => {
  e.preventDefault(); zona.classList.toggle("sobre", t === "dragover");
  if (t === "drop") enviar([...e.dataTransfer.files]);
}));

/* teste de anonimato */
let tabelaA = null, resA = null, vezA = 0;

function pintar() {
  const c = $("a-tela");
  if (!resA || !c.clientWidth) return;
  const g = resA.grupos, max = 1500, passo = Math.max(1, Math.ceil(g.length / max));
  const v = g.filter((_, i) => i % passo === 0), larg = c.clientWidth;
  const lado = Math.max(7, Math.min(22, Math.floor(Math.sqrt((larg * 380) / v.length)))), cols = Math.floor(larg / lado);
  const alt = Math.ceil(v.length / cols) * lado, r = devicePixelRatio || 1, css = getComputedStyle(document.documentElement);
  const cor = (x) => css.getPropertyValue(x).trim(), [um, poucos, muitos] = [cor("--vermelho"), cor("--amarelo"), cor("--multidao")];
  c.width = larg * r; c.height = alt * r; c.style.height = alt + "px";
  const x = c.getContext("2d");
  x.scale(r, r);
  v.forEach((k, i) => {
    x.fillStyle = k === 1 ? um : k < resA.k ? poucos : muitos;
    x.fillRect((i % cols) * lado, Math.floor(i / cols) * lado, lado - 2, lado - 2);
  });
}
addEventListener("resize", pintar);
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", pintar);

const niveisA = () => Object.fromEntries(resA.colunas.map((c) => [c.nome, c.nivel]));

async function testar(niveis, copia) {
  const vez = ++vezA, d = new FormData();
  d.append("ficheiro", tabelaA);
  if (niveis) d.append("niveis", JSON.stringify(niveis));
  if (copia) d.append("copia", "true");
  const j = await pedir("/api/anonimato", d, "a-erro");
  return copia || vez === vezA ? j : null;
}

function mostrarA(j) {
  if (!j) return;
  resA = j;
  $("a-res").hidden = false;
  const f = $("a-frase"), forte = (t) => el("strong", t);
  if (j.unicas) f.replaceChildren(forte(`${n(j.unicas)} de ${n(j.pessoas)}`), j.unicas === 1 ? " pessoas é única. Quem souber estes dados descobre quem é." : " pessoas são únicas. Quem souber estes dados descobre quem são.");
  else if (j.expostas) f.replaceChildren("Ninguém é único, mas ", forte(`${n(j.expostas)} de ${n(j.pessoas)}`), " pessoas estão em grupos muito pequenos.");
  else f.replaceChildren(forte("Ninguém se destaca."), ` As ${n(j.pessoas)} pessoas têm pelo menos quatro iguais a si.`);
  $("a-tela").setAttribute("aria-label", `${j.unicas} pessoas únicas, ${j.expostas - j.unicas} em grupos de 2 a 4 e ${j.pessoas - j.expostas} em grupos de 5 ou mais`);
  $("a-directas").textContent = j.directas.length ? `Já fora da conta, porque identificam directamente: ${j.directas.join(", ")}.` : "";
  const c = $("a-colunas");
  if (c.dataset.colunas !== JSON.stringify(j.colunas.map((x) => x.nome)) || !c.contains(document.activeElement)) {
    c.replaceChildren(el("legend", "O que se sabe da pessoa"), ...j.colunas.map((col) => {
      const l = el("label", col.nome, "campo"), s = el("select");
      col.niveis.forEach((t, i) => s.add(new Option(t, i)));
      s.add(new Option("Não identifica", "fora"));
      s.value = col.nivel === null ? "fora" : col.nivel;
      s.onchange = async () => mostrarA(await testar({ ...niveisA(), [col.nome]: s.value === "fora" ? null : +s.value }));
      l.append(s);
      return l;
    }));
    c.dataset.colunas = JSON.stringify(j.colunas.map((x) => x.nome));
  }
  const s = j.sugestao, feito = s && Object.entries(s.niveis).every(([k, v]) => niveisA()[k] === v);
  $("a-aplicar").disabled = !s || feito;
  $("a-nota").textContent = !s ? "Escolhe pelo menos uma coluna que ajude a identificar alguém."
    : feito ? "Sugestão aplicada." + (j.expostas ? ` A cópia deixa de fora ${n(j.expostas)} ${j.expostas === 1 ? "pessoa que ainda se destaca" : "pessoas que ainda se destacam"}.` : "")
    : "Perde o mínimo de detalhe para quase todos ficarem em grupos de 5 ou mais.";
  pintar();
}
async function abrirA(f) {
  tabelaA = f;
  $("a-retiradas").textContent = "Retira quem ficar em grupos com menos de 5.";
  mostrarA(await testar());
}
$("a-fich").onchange = (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) abrirA(f); };
$("a-exemplo").onclick = async () => abrirA(new File([await (await fetch("/web/exemplo_inquerito.csv")).blob()], "inquerito_ficticio.csv"));
$("a-aplicar").onclick = async () => mostrarA(await testar({ ...niveisA(), ...resA.sugestao.niveis }));
$("a-copia").onclick = async () => {
  const j = await testar(niveisA(), true);
  if (!j) return;
  descarregar(j.nome, j.conteudo);
  $("a-retiradas").textContent = j.retiradas ? `Cópia criada. ${n(j.retiradas)} ${j.retiradas === 1 ? "pessoa foi retirada" : "pessoas foram retiradas"} por estar em grupos com menos de 5.`.replace("por estar", j.retiradas === 1 ? "por estar" : "por estarem") : "Cópia criada com todas as pessoas.";
};

/* bases de dados: o relatório é lido no browser, não é enviado */
function mostrarBase(r) {
  if (!r || !Array.isArray(r.tabelas)) throw new Error();
  const l = [el("p", `${r.tabelas.length} de ${r.tabelas_vistas} tabelas têm dados pessoais (${r.motor}). As quantidades são estimativas a partir de até ${r.amostra} linhas por tabela.`, "intro")];
  l[0].style.marginTop = 0;
  r.tabelas.forEach((t, i) => {
    const [it, c] = item(`${t.esquema}.${t.tabela}`, `${n(t.linhas)} linhas`, t.risco, i === 0);
    c.append(tabela(["Coluna", "Dado", "Exemplo protegido", "Estimativa"], t.colunas.map((k) => [k.nome, (k.rotulo || k.entidade) + (k.coluna_inteira ? "" : ", no meio do texto"), k.exemplo, n(k.estimativa)])));
    l.push(it);
  });
  (r.nao_lidas || []).forEach((x) => l.push(el("p", "Não foi possível ler " + x, "nota")));
  $("b-lista").replaceChildren(...l);
}
async function abrirBase(ler) {
  $("b-erro").textContent = "";
  try { mostrarBase(await ler()); } catch { $("b-erro").textContent = "Este ficheiro não é um relatório do raio-X. Escolhe o relatorio.json da pasta raiox."; }
}
$("b-rel").onchange = (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) abrirBase(async () => JSON.parse(await f.text())); };
$("b-exemplo").onclick = () => abrirBase(async () => (await fetch("/web/exemplo_base.json")).json());
$("b-cmd").onclick = (e) => copiar($("cmd").textContent, e.currentTarget);

/* filtro para IA */
let cofre = {};
$("b-ia").onclick = async (e) => {
  const j = await pedir("/api/texto", { texto: $("i-pedido").value, modo: "cofre" }, "i-erro", e.currentTarget);
  if (j) { cofre = j.cofre; $("i-limpo").value = j.mascarado; }
};
$("b-repor").onclick = async (e) => {
  if (!Object.keys(cofre).length) { $("i-erro").textContent = "Protege primeiro o pedido, no passo 1."; return; }
  const j = await pedir("/api/repor", { texto: $("i-resposta").value, cofre }, "i-erro", e.currentTarget);
  if (j) $("i-final").value = j.texto;
};
$("b-ia-copiar").onclick = (e) => copiar($("i-limpo").value, e.currentTarget);
$("b-final").onclick = (e) => copiar($("i-final").value, e.currentTarget);

mostrar();
editar(true);
document.activeElement.blur();
analisar();
