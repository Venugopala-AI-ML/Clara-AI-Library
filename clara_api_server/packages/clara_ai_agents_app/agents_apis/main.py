import sys
from os import environ as env
from os.path import abspath, dirname
from sys import argv

import uvicorn
from fastapi import FastAPI, Security
from fastapi.security import APIKeyHeader

from agents_apis.controller import skills
from agents_apis.middlewares.application_middleware import (
    ApplicationMiddleware,
)

# sys.path.append(dirname(abspath(__file__)))
api_key_header = APIKeyHeader(name="Authorization")
app = FastAPI(dependencies=[Security(api_key_header)])
app.add_middleware(ApplicationMiddleware)
app.include_router(skills)


if __name__ == "__main__":
    __port = (
        int(argv[argv.index("--port") + 1])
        if "--port" in argv
        else int(env.get("SERVICE_PORT", 5000))
    )
    uvicorn.run(
        app="main:app",
        host="0.0.0.0",
        port=__port,
        log_level=env.get("LOG_LEVEL", "INFO").lower(),
        app_dir=dirname(dirname(abspath(__file__))),
        server_header=False,
    )
