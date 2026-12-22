"""Serve the built dashboard and the API on the same origin."""
from fastapi import FastAPI
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles


def dashboard(api, directory):
    site = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @site.middleware("http")
    async def check_request(request, call_next):
        if request.method == "POST":
            size = request.headers.get("content-length", "")
            if not size.isdecimal() or len(size) > 8 or int(size) > 8 * 1024 * 1024:
                return Response(status_code=413)
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return Response(status_code=415)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @site.get("/health")
    def health():
        return {"status": "ok", "model_loaded": True}

    site.mount("/api", api)
    site.mount("/", StaticFiles(directory=directory, html=True))
    return site
