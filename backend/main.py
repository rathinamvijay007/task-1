from .institution import app
from . import reports, chatbot_routes, dashboard, academic_files, academic_chat
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.routing import APIRoute

# Keep existing clients working while exposing versioned equivalents.
for route in list(app.routes):
    if isinstance(route, APIRoute) and route.path.startswith("/api/"):
        app.add_api_route(
            route.path.replace("/api/", "/api/v1/", 1),
            route.endpoint,
            methods=list(route.methods),
            name="v1_" + route.name,
        )
if Path("frontend/dist").exists():
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="frontend")
