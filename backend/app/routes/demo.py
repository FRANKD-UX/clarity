from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from ..demo import COOKIE, SESSION_TTL
from ..errors import Problem
from ..schemas import EmptyInput

router = APIRouter(prefix="/demo", tags=["demo"])


class DemoStatus(BaseModel):
    demo: bool
    noteLimit: int


@router.post("/session")
def begin(_data: EmptyInput, request: Request, response: Response) -> DemoStatus:
    app = request.app.state
    if app.demo and not app.demo.lookup(request.cookies.get(COOKIE)):
        token = app.demo.create()
        response.set_cookie(
            COOKIE,
            token,
            httponly=True,
            secure=True,
            samesite="lax",
            max_age=int(SESSION_TTL.total_seconds()),
            path="/",
        )
    return DemoStatus(
        demo=app.config.demo, noteLimit=app.config.note_limit if app.config.demo else 20_000
    )


@router.post("/reset", status_code=204)
def reset(_data: EmptyInput, request: Request) -> Response:
    app = request.app.state
    if not app.demo:
        raise Problem(404, "NOT_FOUND", "Reset is only available in the public demo.")
    app.demo.reset(request.state.workspace_db.schema)
    return Response(status_code=204)
