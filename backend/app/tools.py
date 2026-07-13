import json
import os
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
from langchain_core.tools import tool
from sqlalchemy.orm import Session
from .database import SessionLocal
from .models import HCP, Material
from .schemas import InteractionFormState, SampleDistributed

def get_db_context():
    return SessionLocal()

@tool(description="Search for a Healthcare Professional (HCP) by name, specialty, or clinic in the database. Returns a list of matching HCPs in JSON format.")
def search_hcp(query: str) -> str:
    
    with get_db_context() as db:
        results = db.query(HCP).filter(
            (HCP.name.ilike(f"%{query}%")) | 
            (HCP.specialty.ilike(f"%{query}%")) | 
            (HCP.clinic.ilike(f"%{query}%"))
        ).limit(5).all()
        
        hcps = []
        for h in results:
            hcps.append({
                "id": h.id,
                "name": h.name,
                "specialty": h.specialty,
                "clinic": h.clinic,
                "email": h.email,
                "phone": h.phone
            })
        return json.dumps(hcps)

@tool(description="Search for available materials or pharmaceutical samples in the catalog. Returns matching materials/samples in JSON format.")
def search_materials_and_samples(query: str) -> str:
    
    with get_db_context() as db:
        results = db.query(Material).filter(
            Material.name.ilike(f"%{query}%")
        ).limit(5).all()
        
        materials = []
        for m in results:
            materials.append({
                "id": m.id,
                "name": m.name,
                "type": m.type,
                "stock": m.stock
            })
        return json.dumps(materials)

@tool(description="Modify/edit a single field in the active form. Valid fields are: hcp_name, interaction_type, date, time, topics_discussed, observed_sentiment, outcomes, follow_up_actions.")
def edit_interaction(field_name: str, field_value: str) -> str:
    
    valid_fields = [
        'hcp_name', 'interaction_type', 'date', 'time', 
        'topics_discussed', 'observed_sentiment', 'outcomes', 'follow_up_actions'
    ]
    if field_name not in valid_fields:
        return f"Error: '{field_name}' is not a valid editable field. Choose from: {', '.join(valid_fields)}."
    
    return json.dumps({
        "status": "success",
        "action": "edit_field",
        "field_name": field_name,
        "field_value": field_value,
        "message": f"Updated field '{field_name}' to '{field_value}'."
    })

@tool(description="Generate 2-3 specific, actionable next steps or follow-up items based on the interaction topics and outcomes. Returns a JSON array.")
def suggest_follow_ups(topics: str, outcomes: str) -> str:
    
    suggestions = []
    topics_lower = (topics or "").lower()
    outcomes_lower = (outcomes or "").lower()
    
    if "trial" in topics_lower or "study" in topics_lower or "oncology" in topics_lower:
        suggestions.append("Send Oncology Clinical Trial Phase III updates PDF")
        suggestions.append("Schedule follow-up meeting in 2 weeks to discuss efficacy data")
    elif "cardio" in topics_lower or "heart" in topics_lower:
        suggestions.append("Provide Cardiologist Guideline Brochure")
        suggestions.append("Invite to upcoming Cardiovascular Webcast in August")
    else:
        suggestions.append("Schedule follow-up meeting in 2-3 weeks")
        suggestions.append("Send requested scientific brochures")
        
    if "agree" in outcomes_lower or "interest" in outcomes_lower or "invite" in outcomes_lower:
        suggestions.append("Add HCP to advisory board invitation list")
        
    if not suggestions:
        suggestions = [
            "Schedule standard follow-up call in 2 weeks",
            "Send latest clinical product brochure"
        ]
        
    return json.dumps(suggestions[:3])

@tool(description="Parse unstructured text about a meeting with a doctor/HCP and extract form fields. Returns a JSON object with the extracted fields.")
def log_interaction(unstructured_text: str) -> str:
    
    extracted = {
        "hcp_name": None,
        "interaction_type": "Meeting",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "time": datetime.now().strftime("%H:%M"),
        "attendees": [],
        "topics_discussed": None,
        "materials_shared": [],
        "samples_distributed": [],
        "observed_sentiment": "Neutral",
        "outcomes": None,
        "follow_up_actions": None,
        "ai_suggested_follow_ups": []
    }
    
    text = unstructured_text.lower()
    
    hcp_found = False
    with get_db_context() as db:
        all_hcps = db.query(HCP).all()
        for hcp in all_hcps:
            if hcp.name.lower() in text or hcp.name.split()[-1].lower() in text:
                extracted["hcp_name"] = hcp.name
                hcp_found = True
                break
                
    if not hcp_found:
        dr_match = re.search(r"(?:dr\.|dr\b|doctor)\s+([a-z]+(?:\s+[a-z]+){1,3})", text)
        if dr_match:
            raw_name = dr_match.group(1).strip()
            formatted_name = " ".join([w.capitalize() for w in raw_name.split()])
            extracted["hcp_name"] = f"Dr. {formatted_name}"
    
    if "call" in text or "phoned" in text:
        extracted["interaction_type"] = "Call"
    elif "email" in text or "wrote" in text:
        extracted["interaction_type"] = "Email"
    elif "webcast" in text or "webinar" in text:
        extracted["interaction_type"] = "Webcast"
    else:
        extracted["interaction_type"] = "Meeting"
        
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", unstructured_text)
    if date_match:
        extracted["date"] = date_match.group(1)
    elif "yesterday" in text:
        from datetime import timedelta
        extracted["date"] = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        
    time_match = re.search(r"(\d{2}:\d{2})", unstructured_text)
    if time_match:
        extracted["time"] = time_match.group(1)
    elif "at 2 pm" in text or "2pm" in text:
        extracted["time"] = "14:00"
    elif "at 3 pm" in text or "3pm" in text:
        extracted["time"] = "15:00"
    elif "at 4 pm" in text or "4pm" in text:
        extracted["time"] = "16:00"
    elif "at 10 am" in text or "10am" in text:
        extracted["time"] = "10:00"

    if any(word in text for word in ["positive", "happy", "interested", "excited", "great", "excellent"]):
        extracted["observed_sentiment"] = "Positive"
    elif any(word in text for word in ["negative", "unhappy", "frustrated", "skeptical", "refused"]):
        extracted["observed_sentiment"] = "Negative"
    else:
        extracted["observed_sentiment"] = "Neutral"

    topics_list = []
    if "trial" in text or "study" in text:
        topics_list.append("Clinical trial and study results")
    if "efficacy" in text or "safety" in text:
        topics_list.append("Efficacy and safety profile")
    if "oncology" in text or "cancer" in text:
        topics_list.append("Oncology treatment guidelines")
    if "cardio" in text or "heart" in text:
        topics_list.append("Cardiology guidelines")
    
    if topics_list:
        extracted["topics_discussed"] = "Discussed: " + ", ".join(topics_list)
    else:
        extracted["topics_discussed"] = unstructured_text[:100] + "..." if len(unstructured_text) > 100 else unstructured_text

    with get_db_context() as db:
        all_materials = db.query(Material).all()
        for m in all_materials:
            m_words = m.name.lower().split()
            if m.name.lower() in text or (len(m_words) > 1 and all(w in text for w in m_words if len(w) > 3)):
                if m.type == "material":
                    extracted["materials_shared"].append(m.name)
                elif m.type == "sample":
                    qty = 1
                    qty_match = re.search(r"(\d+)\s+" + re.escape(m.name.lower()), text)
                    if not qty_match:
                        qty_match = re.search(re.escape(m.name.lower()) + r"\s+(\d+)", text)
                    if qty_match:
                        qty = int(qty_match.group(1))
                    extracted["samples_distributed"].append({"name": m.name, "quantity": qty})

    if "agree" in text or "agreed" in text:
        out_match = re.search(r"(agreed to [^.\n]+)", text)
        if out_match:
            extracted["outcomes"] = out_match.group(1).capitalize()
        else:
            extracted["outcomes"] = "Agreed to proceed with follow-up steps."
    else:
        extracted["outcomes"] = "HCP was receptive to information shared."

    if "follow up" in text or "follow-up" in text or "next step" in text:
        f_match = re.search(r"(follow up [^.\n]+|next step [^.\n]+)", text)
        if f_match:
            extracted["follow_up_actions"] = f_match.group(1).capitalize()
        else:
            extracted["follow_up_actions"] = "Schedule follow-up call to review feedback."
    else:
        extracted["follow_up_actions"] = "Follow up with requested details."

    sugs_json = suggest_follow_ups.invoke({"topics": extracted["topics_discussed"], "outcomes": extracted["outcomes"] or ""})
    extracted["ai_suggested_follow_ups"] = json.loads(sugs_json)

    return json.dumps(extracted)
