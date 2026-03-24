from os import cpu_count
from os import environ as env
from os.path import abspath, dirname
from sys import argv

import uvicorn

if __name__ == '__main__':
    __port = int(argv[argv.index("--port") + 1]) if "--port" in argv else int(env.get("SERVICE_PORT", 5000))
    uvicorn.run(app="app:app", host='0.0.0.0',
                port=__port,
                log_level=env.get("LOG_LEVEL", "INFO").lower(),
                app_dir=dirname(dirname(abspath(__file__))),
                server_header=False,
                workers=1)
    