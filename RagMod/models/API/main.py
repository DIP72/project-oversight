from fastapi import FastAPI
from backend.app.api.incidents import router as incident_router

app = FastAPI(title="Post-Deployment Sentry")

# Register API routes
app.include_router(incident_router)


@app.get("/")
def health_check():
    return {"status": "ok"}
