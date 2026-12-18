import re
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import init_db
from .routers import items, production, reports, sales, settings, stock
from .netinfo import lan_url
from .version import __version__

init_db()

app = FastAPI(title="Controle de Cozinha", version=__version__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(items.router, prefix="/api/items", tags=["Itens e fichas técnicas"])
app.include_router(stock.router, prefix="/api/stock", tags=["Estoque"])
app.include_router(production.router, prefix="/api/production", tags=["Produção"])
app.include_router(sales.router, prefix="/api/sales", tags=["Vendas"])
app.include_router(reports.router, prefix="/api/reports", tags=["Relatórios"])
app.include_router(settings.router, prefix="/api/settings", tags=["Configurações"])


_ASSET_REF = re.compile(r'(src|href)="(/(?:js|css)/[^"?]+)"')


@app.middleware("http")
async def no_stale_frontend(request, call_next):
    """Telas, scripts e estilos: o navegador sempre confere se mudaram (ETag), para que uma
    atualização do app não fique misturando arquivo novo com arquivo velho guardado em cache."""
    path = request.url.path
    if path.startswith("/api") or path.startswith("/vendor"):
        return await call_next(request)
    if not path.startswith(("/js/", "/css/")):
        # tela: sempre manda a página inteira (sem "não mudou", 304), para os endereços com a
        # versão chegarem mesmo a quem guardou a página de uma versão anterior
        request.scope["headers"] = [(k, v) for k, v in request.scope["headers"]
                                    if k not in (b"if-none-match", b"if-modified-since")]
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache"
    if response.headers.get("content-type", "").startswith("text/html"):
        # /js/api.js → /js/api.js?v=2.12.1: a cada versão o endereço muda e o navegador
        # é obrigado a buscar o script novo (o cache antigo não serve mais).
        body = b"".join([chunk async for chunk in response.body_iterator])
        html = _ASSET_REF.sub(lambda m: f'{m.group(1)}="{m.group(2)}?v={__version__}"', body.decode("utf-8"))
        headers = {k: v for k, v in response.headers.items() if k.lower() not in ("content-length", "etag", "last-modified")}
        return Response(html, status_code=response.status_code, headers=headers, media_type="text/html")
    return response


@app.get("/api/version", tags=["Sistema"])
def version():
    return {"version": __version__, "lan_url": lan_url()}

# Frontend (montado por último para não capturar as rotas /api)
FRONTEND_DIR = Path(__file__).parent / "frontend"
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
