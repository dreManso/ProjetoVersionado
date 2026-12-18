from pathlib import Path

from fastapi import FastAPI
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


@app.middleware("http")
async def no_stale_frontend(request, call_next):
    """Telas, scripts e estilos: o navegador sempre confere se mudaram (ETag), para que uma
    atualização do app não fique misturando arquivo novo com arquivo velho guardado em cache."""
    response = await call_next(request)
    if not request.url.path.startswith("/api") and not request.url.path.startswith("/vendor"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/api/version", tags=["Sistema"])
def version():
    return {"version": __version__, "lan_url": lan_url()}

# Frontend (montado por último para não capturar as rotas /api)
FRONTEND_DIR = Path(__file__).parent / "frontend"
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
