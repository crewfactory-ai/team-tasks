"""Error responses. Every error body has a `code` and a `message`."""

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class TaskNotFoundError(Exception):
    def __init__(self, task_id: str) -> None:
        super().__init__(task_id)
        self.task_id = task_id


def install(app: FastAPI) -> None:
    app.add_exception_handler(TaskNotFoundError, task_not_found)
    app.add_exception_handler(RequestValidationError, invalid_request)


async def task_not_found(request: Request, exc: TaskNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"code": "task_not_found", "message": f"No task has the id {exc.task_id}."},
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
