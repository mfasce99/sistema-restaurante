from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

import logica

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

templates.env.filters["precio"] = logica.formatear_precio


@app.get("/")
def salon(request: Request):
    mesas = logica.estado_salon()
    ocupadas = 0
    for mesa in mesas:
        if mesa["ocupada"]:
            ocupadas += 1

    return templates.TemplateResponse(
        request,
        "salon.html",
        {
            "mesas": mesas,
            "ocupadas": ocupadas,
            "plano": logica.PLANO_MESAS,
            "referencias": logica.PLANO_REFERENCIAS,
        },
    )

@app.get("/mesas/{mesa}")
def ver_mesa(request: Request, mesa: int):
    try:
        comanda = logica.ver_comanda(mesa)
    except logica.ErrorRestaurante:
        comanda = None

    return templates.TemplateResponse(
        request,
        "mesa.html",
        {"mesa": mesa, "comanda": comanda},
    )

@app.post("/mesas/{mesa}/abrir")
def abrir_mesa(mesa: int, comensales: int = Form(), nota: str = Form("")):
    logica.abrir_mesa(mesa, comensales, nota)
    return RedirectResponse(f"/mesas/{mesa}", status_code=303)