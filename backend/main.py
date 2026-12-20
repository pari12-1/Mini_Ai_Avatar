from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from api.chat import router as chat_router
from api.speech import router as speech_router
from api.upload import router as upload_router
from settings import OPENROUTER_API_KEY, PROJECT_DIR, TAVILY_API_KEY


app = FastAPI(title="Mini AI Avatar")
app.include_router(chat_router)
app.include_router(speech_router)
app.include_router(upload_router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "chat_configured": bool(OPENROUTER_API_KEY),
        "web_search_configured": bool(TAVILY_API_KEY),
    }


frontend_dist = PROJECT_DIR / "frontend" / "dist"
if (frontend_dist / "index.html").is_file():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
else:
    @app.get("/")
    def home():
        return {"message": "Mini AI Avatar Backend Running"}
