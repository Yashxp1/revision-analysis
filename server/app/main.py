from fastapi import FastAPI

from .api.analyses import router as analyses_router

app = FastAPI(title="Revision Intelligence")
app.include_router(analyses_router, prefix="/api")