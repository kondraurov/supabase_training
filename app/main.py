from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from typing import Annotated
from .supabase_client import get_supabase
import logging
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger("contacts")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Contacts API", version="1.0.0")

ALLOWED_ORIGINS = ["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:8000"]

app.add_middleware(
	CORSMiddleware,
	allow_origins=ALLOWED_ORIGINS,
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

class ContactIn(BaseModel):
	last_name: Annotated[str, Field(min_length=1, max_length=200)]
	first_name: Annotated[str, Field(min_length=1, max_length=200)]
	email: EmailStr

@app.post("/api/contacts", status_code=201)
async def create_contact(payload: ContactIn):
	supabase = get_supabase()
	data = {
		"last_name": payload.last_name.strip(),
		"first_name": payload.first_name.strip(),
		"email": payload.email.strip().lower(),
	}
	try:
		resp = supabase.table("contacts").insert(data).execute()
		if getattr(resp, "error", None):
			logger.error("Supabase insert error: %s", resp.error)
			raise HTTPException(status_code=500, detail="Failed to save contact")
		logger.info("Inserted: %s", resp.data)
		return {"ok": True}
	except Exception as e:
		msg = str(e)
		logger.exception("Exception during insert: %s", msg)
		if "duplicate key" in msg or "unique" in msg:
			raise HTTPException(status_code=409, detail="Email already exists")
		raise HTTPException(status_code=500, detail="Failed to save contact")

app.mount("/", StaticFiles(directory="app/frontend", html=True), name="frontend")