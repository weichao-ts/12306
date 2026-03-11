"""入口：启动 FastAPI + 后台调度"""

import uvicorn

from ticket12306.settings import settings
from ticket12306.web.app import create_app

app = create_app()


def main():
    uvicorn.run(
        "ticket12306.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )


if __name__ == "__main__":
    main()
