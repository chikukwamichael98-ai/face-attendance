from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import employees, attendance, embeddings, recognize
from app.routers import live_multi, camera_health



app = FastAPI(title="Face Attendance API")

# ----------------------------
# CORS Configuration
# ----------------------------
origins = [
    "http://localhost",          # allow local frontend
    "http://localhost:3000",     # React dev server
    "http://127.0.0.1:3000",
    "*"                          # allows any origin (use carefully in production)
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],          # GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],          # allows all headers
)

# ----------------------------
# Include Routers
# ----------------------------
app.include_router(employees.router)
app.include_router(attendance.router)
app.include_router(embeddings.router)
app.include_router(recognize.router)


app.include_router(live_multi.router)
app.include_router(camera_health.router)


@app.get("/")
async def root():
    return {"ok": True}
