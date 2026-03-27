from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import upload, defaut, prediction, health, sensors, chatbot, codes

app = FastAPI(
    title="API Maintenance Prédictive OCP - CAT 994F",
    description="Système de diagnostic et maintenance prédictive des engins miniers",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router,     prefix="/api/upload",     tags=["Upload"])
app.include_router(defaut.router,     prefix="/api/defaut",     tags=["Défauts"])
app.include_router(prediction.router, prefix="/api/prediction", tags=["Prédiction"])
app.include_router(health.router,     prefix="/api/health",     tags=["Santé Engin"])
app.include_router(sensors.router,    prefix="/api/sensors",    tags=["Capteurs"])
app.include_router(chatbot.router,    prefix="/api/chatbot",    tags=["Chatbot"])
app.include_router(codes.router,      prefix="/api/codes",      tags=["Codes Anomalies"])

@app.get("/")
def root():
    return {"message": "API Maintenance Prédictive OCP - CAT 994F v2.0", "status": "running"}
