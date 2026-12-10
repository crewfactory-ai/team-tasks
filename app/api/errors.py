"""Error responses. Every error body has a `code` and a `message`."""

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.db.repository import DOING_LIMIT, DoingLimitReachedError


class TaskNotFoundError(Exception):
    def __init__(self, task_id: str) -> None:
        super().__init__(task_id)
        self.task_id = task_id


def install(app: FastAPI) -> None:
    app.add_exception_handler(TaskNotFoundError, task_not_found)
    app.add_exception_handler(DoingLimitReachedError, doing_limit_reached)
    app.add_exception_handler(RequestValidationError, invalid_request)


async def task_not_found(request: Request, exc: TaskNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"code": "task_not_found", "message": f"No task has the id {exc.task_id}."},
    )


async def doing_limit_reached(request: Request, exc: DoingLimitReachedError) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "code": "doing_limit_reached",
            "message": f"Doing holds at most {DOING_LIMIT} tasks (the limit of three). "
            "Finish or move one before starting another.",
        },
    )


async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "code": "invalid_request",
            "message": "The request is not valid.",
            "errors": jsonable_encoder(exc.errors()),
        },
    )
