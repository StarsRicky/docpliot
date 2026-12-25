import uvicorn

from .config import Settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=Settings().app_port,
        access_log=False,
        proxy_headers=False,
    )
