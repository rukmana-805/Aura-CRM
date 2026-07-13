from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import os
from dotenv import load_dotenv

from .database import engine, Base, get_db
from .models import HCP, Material, Interaction
from .schemas import (
    HCPResponse, 
    MaterialResponse, 
    ChatRequest, 
    ChatResponse, 
    InteractionSaveRequest
)
from .agent import process_agent_chat

load_dotenv()

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-First CRM HCP Module API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "AI-First CRM HCP Module API is running"}

@app.get("/api/hcps", response_model=List[HCPResponse])
def get_hcps(query: str = "", db: Session = Depends(get_db)):
    if query:
        return db.query(HCP).filter(
            (HCP.name.like(f"%{query}%")) | 
            (HCP.specialty.like(f"%{query}%")) | 
            (HCP.clinic.like(f"%{query}%"))
        ).all()
    return db.query(HCP).limit(20).all()

@app.get("/api/materials", response_model=List[MaterialResponse])
def get_materials(query: str = "", db: Session = Depends(get_db)):
    if query:
        return db.query(Material).filter(Material.name.like(f"%{query}%")).all()
    return db.query(Material).limit(20).all()

@app.post("/api/agent/chat", response_model=ChatResponse)
def agent_chat(request: ChatRequest):
    history = [{"sender": msg.sender, "text": msg.text} for msg in request.chat_history]
    
    result = process_agent_chat(request.message, request.form_state.model_dump(), history)
    
    return ChatResponse(
        reply=result["reply"],
        form_state=result["form_state"],
        tools_called=result["tools_called"]
    )

@app.post("/api/interactions", status_code=status.HTTP_201_CREATED)
def save_interaction(request: InteractionSaveRequest, db: Session = Depends(get_db)):
    hcp = None
    if request.hcp_name:
        hcp = db.query(HCP).filter(HCP.name == request.hcp_name).first()
        if not hcp:
            hcp = HCP(name=request.hcp_name, specialty="General Medicine", clinic="City Hospital")
            db.add(hcp)
            db.commit()
            db.refresh(hcp)
            
    interaction = Interaction(
        hcp_id=hcp.id if hcp else None,
        interaction_type=request.interaction_type,
        date=request.date,
        time=request.time,
        attendees=request.attendees,
        topics_discussed=request.topics_discussed,
        observed_sentiment=request.observed_sentiment,
        outcomes=request.outcomes,
        follow_up_actions=request.follow_up_actions,
        ai_suggested_follow_ups=request.ai_suggested_follow_ups,
        materials_shared=request.materials_shared,
        samples_distributed=[s.model_dump() for s in request.samples_distributed]
    )
    
    try:
        db.add(interaction)
        db.commit()
        db.refresh(interaction)
        return {"status": "success", "id": interaction.id, "message": "Interaction saved successfully."}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error saving interaction: {str(e)}"
        )
