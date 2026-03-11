from fastapi import APIRouter, HTTPException
from app.db import employees_collection
from pydantic import BaseModel
from typing import List, Dict, Any

router = APIRouter(prefix="/embeddings", tags=["embeddings"])


class EmbeddingIn(BaseModel):
    employee_id: str
    embedding: List[float]


@router.post("/upload")
async def upload_embedding(inp: EmbeddingIn):
    col = employees_collection()
    # store embedding as list
    await col.update_one({"_id": inp.employee_id}, {"$set": {"embedding": inp.embedding}}, upsert=True)
    return {"status": "ok"}


@router.get("/list", response_model=Dict[str, List[float]])
async def list_embeddings():
    col = employees_collection()
    cursor = col.find({}, {"embedding": 1})
    out = {}
    async for d in cursor:
        eid = str(d.get("_id"))
        emb = d.get("embedding")
        out[eid] = emb
    return out
