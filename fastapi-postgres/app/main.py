import socket
from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from db import SessionLocal
from models import Contact

app = FastAPI()
templates = Jinja2Templates(directory="templates")


def get_session():
    with SessionLocal() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


@app.get("/")
def index(request: Request, session: SessionDep):
    contacts = session.scalars(
        select(Contact).order_by(Contact.created_at.desc()).limit(50)
    ).all()
    return templates.TemplateResponse(
        request,
        "index.html",
        # Pod hostname makes it visible which replica served the request.
        {"contacts": contacts, "pod": socket.gethostname()},
    )


@app.post("/")
def create_contact(
    session: SessionDep,
    name: Annotated[str, Form()],
    email: Annotated[str, Form()],
    phone: Annotated[str, Form()],
):
    session.add(Contact(name=name.strip(), email=email.strip(), phone=phone.strip()))
    session.commit()
    # Post/Redirect/Get so a browser refresh doesn't resubmit the form.
    return RedirectResponse("/", status_code=303)


@app.get("/healthz")
def healthz():
    # Liveness: the process is up. Deliberately does NOT touch the database,
    # otherwise a DB outage would make Kubernetes restart every app pod.
    return {"status": "ok"}


@app.get("/readyz")
def readyz(session: SessionDep):
    # Readiness: only receive traffic if the database is reachable.
    session.execute(text("SELECT 1"))
    return {"status": "ready"}
