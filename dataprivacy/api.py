"""API e interface web. Nada é gravado em disco nem registado."""
import base64
import json
import os
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import __version__
from .anonimato import Teste
from .ficheiros import processar
from .motor import ROTULOS, Mascarador, analisar, repor
from .risco import pontuar

MAX_BYTES = 10 * 1024 * 1024
WEB = Path(__file__).parent / "web"
app = FastAPI(title="DataPrivacy Solution", version=__version__)
# impede que um site aberto no browser chegue a esta API com outro nome de domínio
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
app.mount("/web", StaticFiles(directory=WEB), name="web")


@app.middleware("http")
async def cabecalhos(pedido, seguinte):
    r = await seguinte(pedido)
    if not pedido.url.path.startswith(("/docs", "/redoc")):
        r.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Cache-Control"] = "no-store" if pedido.url.path.startswith("/api") else "no-cache"
    return r


class PedidoTexto(BaseModel):
    texto: str = Field(max_length=100_000)
    modo: str = "parcial"


class PedidoRepor(BaseModel):
    texto: str = Field(max_length=100_000)
    cofre: dict[str, str]


def _mascarador(modo):
    try:
        return Mascarador(modo, os.environ.get("DATAPRIVACY_CHAVE"))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/", include_in_schema=False)
def inicio():
    return FileResponse(WEB / "index.html")


@app.post("/api/texto")
def texto(p: PedidoTexto):
    m = _mascarador(p.modo)
    ach = analisar(p.texto)
    cont: dict[str, int] = {}
    for a in ach:
        cont[a.entidade] = cont.get(a.entidade, 0) + 1
    mascarado = m.texto(p.texto, ach)
    return {
        "mascarado": mascarado, "cofre": m.cofre, "risco": pontuar(cont),
        "achados": [{"rotulo": ROTULOS.get(a.entidade, a.entidade), "entidade": a.entidade, "inicio": a.inicio, "fim": a.fim,
                     "mascara": m.valor(a.entidade, p.texto[a.inicio:a.fim]), "confianca": a.confianca} for a in ach],
    }


@app.post("/api/repor")
def repor_texto(p: PedidoRepor):
    return {"texto": repor(p.texto, p.cofre)}


@app.post("/api/ficheiro")
def ficheiro(ficheiro: UploadFile = File(...), modo: str = Form("parcial")):
    m = _mascarador(modo)
    dados = ficheiro.file.read(MAX_BYTES + 1)
    if len(dados) > MAX_BYTES:
        raise HTTPException(413, "O ficheiro passa o limite de 10 MB.")
    try:
        rel, nome, saida = processar(ficheiro.filename or "", dados, m)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception:
        raise HTTPException(400, "Não foi possível ler o ficheiro. Pode estar corrompido ou protegido por palavra-passe.")
    for l in rel["locais"]:
        l["rotulo"] = ROTULOS.get(l["entidade"], l["entidade"])
    return {"relatorio": rel, "nome": nome, "conteudo": base64.b64encode(saida).decode(), "cofre": m.cofre}


@app.post("/api/anonimato")
def anonimato(ficheiro: UploadFile = File(...), niveis: str = Form("{}"), copia: bool = Form(False)):
    dados = ficheiro.file.read(MAX_BYTES + 1)
    if len(dados) > MAX_BYTES:
        raise HTTPException(413, "O ficheiro passa o limite de 10 MB.")
    try:
        t = Teste(ficheiro.filename or "", dados)
        t.definir(json.loads(niveis))
        if copia:
            csv, retiradas = t.copia()
            return {"nome": Path(ficheiro.filename).stem + "_anonimizado.csv", "retiradas": retiradas,
                    "conteudo": base64.b64encode(csv).decode()}
        return t.relatorio()
    except ValueError as e:
        raise HTTPException(400, "As opções não são válidas." if isinstance(e, json.JSONDecodeError) else str(e))
    except Exception:
        raise HTTPException(400, "Não foi possível ler o ficheiro. Pode estar corrompido ou protegido por palavra-passe.")
