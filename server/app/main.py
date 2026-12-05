from fastapi import FastAPI

from .api.analyses import router as analyses_router
from .api.questions import router as questions_router

app = FastAPI(title="Revision Intelligence")

app.include_router(analyses_router, prefix="/api")
app.include_router(questions_router, prefix="/api")