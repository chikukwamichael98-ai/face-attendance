from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import employees, attendance, embeddings, recognize
from app.routers import live_multi, camera_health
from app.routers import dashboard, attendance_history, unknown_faces, reports, settings
from app.db import archive_legacy_attendance_records, ensure_attendance_indexes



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
app.include_router(dashboard.router)
app.include_router(attendance_history.router)
app.include_router(unknown_faces.router)
app.include_router(reports.router)
app.include_router(settings.router)


@app.on_event("startup")
async def startup_event():
    await ensure_attendance_indexes()
    await archive_legacy_attendance_records()


@app.get("/")
async def root():
    return {"ok": True}
