import os
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import Base, engine, SessionLocal
from models import Submission
from schemas import SubmissionIn, SubmissionOut

load_dotenv()

# Create tables if not present
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Udyam Form Backend (Phase 3)")

# CORS
frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/submit", response_model=SubmissionOut)
def submit_form(payload: SubmissionIn, db: Session = Depends(get_db)):
    # If you need to enforce unique PAN per Aadhaar, uncomment below:
    # existing = db.query(Submission).filter(Submission.aadhaar == payload.aadhaar,
    #                                        Submission.pan == payload.pan).first()
    # if existing:
    #     raise HTTPException(status_code=409, detail="Submission already exists for this Aadhaar + PAN.")

    new_row = Submission(
        aadhaar=payload.aadhaar,
        name=payload.name,
        otp=payload.otp,
        pan=payload.pan,
    )
    db.add(new_row)
    db.commit()
    db.refresh(new_row)
    # Convert to response model
    return SubmissionOut(id=new_row.id, aadhaar=new_row.aadhaar, name=new_row.name, otp=new_row.otp, pan=new_row.pan)

@app.get("/submissions", response_model=list[SubmissionOut])
def list_submissions(db: Session = Depends(get_db)):
    rows = db.query(Submission).order_by(Submission.id.desc()).all()
    return [SubmissionOut(id=r.id, aadhaar=r.aadhaar, name=r.name, otp=r.otp, pan=r.pan) for r in rows]

@app.get("/")
def health():
    return {"status": "ok"}
