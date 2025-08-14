from sqlalchemy import Column, Integer, String, DateTime, func
from database import Base
#from typing import Optional



class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    aadhaar = Column(String(12), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    otp = Column(String(10), nullable=True)
    pan = Column(String(10), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


