import os
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
DB_URL = os.environ["DATABASE_URL"]


def query(sql, params=None, fetch="all"):
    with psycopg.connect(DB_URL, row_factory=dict_row) as conn:
        cur = conn.execute(sql, params)
        if fetch == "all":
            return cur.fetchall()
        if fetch == "one":
            return cur.fetchone()


# Plain `def` (not `async def`) because psycopg is used synchronously here.
# FastAPI runs these in a threadpool, so they won't block the event loop.

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    contacts = query("SELECT * FROM contacts ORDER BY name")
    return templates.TemplateResponse(request, "index.html", {"contacts": contacts})


@app.post("/contacts", response_class=HTMLResponse)
def create(request: Request, name: str = Form(...), phone: str = Form(...)):
    row = query(
        "INSERT INTO contacts (name, phone) VALUES (%s, %s) RETURNING *",
        (name, phone),
        fetch="one",
    )
    return templates.TemplateResponse(request, "_row.html", {"c": row})


@app.delete("/contacts/{contact_id}", response_class=HTMLResponse)
def delete(contact_id: int):
    query("DELETE FROM contacts WHERE id = %s", (contact_id,), fetch=None)
    return HTMLResponse("")  # 200 + empty body; htmx removes the row