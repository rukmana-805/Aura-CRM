import json
import os
import re
from typing import TypedDict, List, Dict, Any, Annotated
import operator

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END

from .tools import (
    search_hcp, 
    search_materials_and_samples, 
    log_interaction, 
    edit_interaction, 
    suggest_follow_ups
)

class AgentState(TypedDict):
    messages: List[BaseMessage]
    form_state: Dict[str, Any]
    tools_called: List[Dict[str, Any]]
    reply: str

tools_map = {
    "search_hcp": search_hcp,
    "search_materials_and_samples": search_materials_and_samples,
    "log_interaction": log_interaction,
    "edit_interaction": edit_interaction,
    "suggest_follow_ups": suggest_follow_ups
}

def get_llm():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None
    try:
        llm = ChatGroq(
            model="llama-3.3-70b-versatile", 
            groq_api_key=api_key,
            temperature=0.1
        )
        return llm.bind_tools(list(tools_map.values()))
    except Exception:
        return None

def call_agent_llm(state: AgentState):
    llm = get_llm()
    messages = state["messages"]
    form_state = state["form_state"]
    
    system_prompt = f"""You are an AI assistant for a Healthcare Professional (HCP) CRM.
Your task is to help the sales representative log and manage their interactions with doctors/HCPs.
You have access to 5 tools:
1. `search_hcp`: Search for a doctor/HCP.
2. `search_materials_and_samples`: Search for shared materials or samples.
3. `log_interaction`: Parse an unstructured paragraph detailing a meeting to populate the form fields.
4. `edit_interaction`: Modify a specific field on the active form.
5. `suggest_follow_ups`: Generate follow-up suggestions based on topics and outcomes.

The current state of the interaction form is:
{json.dumps(form_state, indent=2)}

Guidelines:
- If the user provides an unstructured log or description of a meeting (e.g. "I met with Dr. X..."), call `log_interaction` to parse it.
- If the user asks to change or edit a specific field (e.g. "change sentiment to neutral", "set date to 2026-07-10"), call `edit_interaction`.
- If the user asks to search for a doctor, call `search_hcp`.
- If the user asks to search for materials or brochures, call `search_materials_and_samples`.
- If you have topics and outcomes populated but suggestions are empty, call `suggest_follow_ups` to generate recommendations.
- Keep your conversational response brief and clear, explaining what actions you have taken.
"""
    
    formatted_messages = [HumanMessage(content=system_prompt)] + messages
    response = llm.invoke(formatted_messages)
    
    return {
        "messages": [response],
        "reply": response.content
    }

def execute_tools(state: AgentState):
    last_message = state["messages"][-1]
    form_state = dict(state["form_state"])
    tools_called = list(state.get("tools_called", []))
    new_messages = []
    
    if last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            name = tool_call["name"]
            args = tool_call["args"]
            tool_fn = tools_map.get(name)
            
            tool_log = {"name": name, "args": args, "result": None}
            try:
                result_str = tool_fn.invoke(args)
                tool_log["result"] = result_str
                
                if name == "log_interaction":
                    parsed = json.loads(result_str)
                    for key, val in parsed.items():
                        if val is not None and val != [] and val != "":
                            form_state[key] = val
                            
                elif name == "edit_interaction":
                    parsed = json.loads(result_str)
                    if parsed.get("status") == "success":
                        field = parsed["field_name"]
                        val = parsed["field_value"]
                        form_state[field] = val
                        
                elif name == "suggest_follow_ups":
                    parsed = json.loads(result_str)
                    form_state["ai_suggested_follow_ups"] = parsed
                    
                elif name == "search_hcp":
                    pass
                    
            except Exception as e:
                result_str = f"Error executing tool: {str(e)}"
                tool_log["result"] = result_str
            
            tools_called.append(tool_log)
            new_messages.append(ToolMessage(
                content=result_str, 
                name=name, 
                tool_call_id=tool_call["id"]
            ))
            
    return {
        "messages": new_messages,
        "form_state": form_state,
        "tools_called": tools_called
    }

def should_continue(state: AgentState):
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        return "tools"
    return END

def build_agent_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("agent", call_agent_llm)
    workflow.add_node("tools", execute_tools)
    
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            END: END
        }
    )
    workflow.add_edge("tools", "agent")
    return workflow.compile()

def run_mock_agent(message: str, current_form: Dict[str, Any], chat_history: List[Any]) -> Dict[str, Any]:
    text = message.lower()
    form_state = dict(current_form)
    tools_called = []
    reply = ""

    if text.startswith("search ") or text.startswith("find "):
        is_material_search = any(word in text for word in ["material", "sample", "brochure", "guideline", "pdf", "capsule", "injections"])
        
        if is_material_search:
            query = re.sub(r"^(search|find)\s+(?:material|sample|brochure|guideline)?s?", "", text).strip()
            if query:
                tool_res = search_materials_and_samples.invoke({"query": query})
                tools_called.append({"name": "search_materials_and_samples", "args": {"query": query}, "result": tool_res})
                materials = json.loads(tool_res)
                if materials:
                    reply = f"Here are the matching catalog items I found in the database:\n" + "\n".join([f"- **{m['name']}** ({m['type'].capitalize()}, Stock: {m['stock']})" for m in materials])
                else:
                    reply = f"No materials or samples found matching '{query}' in the database."
                return {"reply": reply, "form_state": form_state, "tools_called": tools_called}
        else:
            query = re.sub(r"^(search|find)\s+(?:hcp|doctor|dr\.)?", "", text).strip()
            if query:
                tool_res = search_hcp.invoke({"query": query})
                tools_called.append({"name": "search_hcp", "args": {"query": query}, "result": tool_res})
                hcps = json.loads(tool_res)
                if hcps:
                    reply = f"Here are the matching HCPs I found in the database:\n" + "\n".join([f"- **{h['name']}** ({h['specialty']} at {h['clinic']})" for h in hcps])
                    form_state["hcp_name"] = hcps[0]["name"]
                    reply += f"\n\nI have auto-filled **{hcps[0]['name']}** into the HCP Name field."
                else:
                    reply = f"I couldn't find any HCP matching '{query}' in the database."
                return {"reply": reply, "form_state": form_state, "tools_called": tools_called}

    question_words = ["what is", "who is", "when is", "where is", "show", "tell me", "what was", "what's"]
    if any(q in text for q in question_words) or (text.endswith("?") and len(text) < 50):
        if "sentiment" in text:
            val = form_state.get("observed_sentiment", "not set")
            reply = f"The observed sentiment for this interaction is currently **{val}**."
            return {"reply": reply, "form_state": form_state, "tools_called": []}
        elif "doctor" in text or "hcp" in text or "name" in text:
            val = form_state.get("hcp_name")
            if val:
                reply = f"The HCP for this interaction is **{val}**."
            else:
                reply = "No HCP (doctor) is currently selected for this interaction."
            return {"reply": reply, "form_state": form_state, "tools_called": []}
        elif "date" in text:
            val = form_state.get("date", "not set")
            reply = f"The date of the interaction is set to **{val}**."
            return {"reply": reply, "form_state": form_state, "tools_called": []}
        elif "time" in text:
            val = form_state.get("time", "not set")
            reply = f"The time of the interaction is set to **{val}**."
            return {"reply": reply, "form_state": form_state, "tools_called": []}
        elif "material" in text or "brochure" in text or "guideline" in text:
            val = form_state.get("materials_shared", [])
            if val:
                reply = f"The materials shared are: {', '.join(val)}."
            else:
                reply = "No scientific materials have been shared in this interaction yet."
            return {"reply": reply, "form_state": form_state, "tools_called": []}
        elif "sample" in text:
            val = form_state.get("samples_distributed", [])
            if val:
                samples_str = ", ".join([f"{s['name']} (Qty: {s['quantity']})" for s in val])
                reply = f"The samples distributed are: {samples_str}."
            else:
                reply = "No drug samples have been distributed in this interaction yet."
            return {"reply": reply, "form_state": form_state, "tools_called": []}
        elif "topic" in text or "discussion" in text:
            val = form_state.get("topics_discussed", "")
            if val:
                reply = f"The topics discussed are: {val}."
            else:
                reply = "No discussion topics have been logged yet."
            return {"reply": reply, "form_state": form_state, "tools_called": []}
        elif "outcome" in text:
            val = form_state.get("outcomes", "")
            if val:
                reply = f"The logged outcomes are: {val}."
            else:
                reply = "No outcomes have been logged yet."
            return {"reply": reply, "form_state": form_state, "tools_called": []}
        elif "follow up" in text or "action" in text:
            val = form_state.get("follow_up_actions", "")
            if val:
                reply = f"The logged follow-up actions are: {val}."
            else:
                reply = "No follow-up actions have been logged yet."
            return {"reply": reply, "form_state": form_state, "tools_called": []}

    edit_match = re.search(r"(change|set|update)\s+([\w\s_]+)\s+to\s+([\w\s\-:\/]+)", text)
    sentiment_match = re.search(r"(positive|neutral|negative)\s+sentiment", text)
    correct_match = re.search(r"(?:sorry\s+|actually\s+)?(?:the\s+)?(name|hcp|doctor|type|date|time|sentiment|outcomes|follow_up)\s+(?:was|is)\s+([\w\s\.\-:\/]+)", text)

    is_full_description = (
        len(text) > 40 or
        "met with" in text or
        "discussed" in text or
        "shared" in text or
        "distributed" in text or
        "talked to" in text or
        "had a meeting" in text or
        "\n" in text
    )
    
    is_explicit_command = text.strip().startswith(("change", "set", "update", "modify"))

    if is_full_description and not is_explicit_command:
        tool_res = log_interaction.invoke({"unstructured_text": message})
        tools_called.append({"name": "log_interaction", "args": {"unstructured_text": message}, "result": tool_res})
        
        parsed = json.loads(tool_res)
        for key, val in parsed.items():
            if val is not None and val != [] and val != "":
                form_state[key] = val
        
        hcp_info = f" **{form_state['hcp_name']}**" if form_state.get('hcp_name') else " an HCP"
        reply = f"I have processed your interaction details with{hcp_info} and successfully filled out the form fields on the left.\n\n"
        reply += f"**Extracted Info:**\n"
        if form_state.get("hcp_name"):
            reply += f"- **HCP Name:** {form_state['hcp_name']}\n"
        reply += f"- **Interaction Type:** {form_state['interaction_type']}\n"
        reply += f"- **Sentiment:** {form_state['observed_sentiment']}\n"
        if form_state.get("materials_shared"):
            reply += f"- **Materials Shared:** {', '.join(form_state['materials_shared'])}\n"
        if form_state.get("samples_distributed"):
            samples_str = ", ".join([f"{s['name']} (Qty: {s['quantity']})" for s in form_state['samples_distributed']])
            reply += f"- **Samples Distributed:** {samples_str}\n"
        
        if form_state.get("ai_suggested_follow_ups"):
            reply += f"\n**AI Suggested Follow-ups:**\n" + "\n".join([f"- {s}" for s in form_state["ai_suggested_follow_ups"]])

    elif "sentiment to" in text or sentiment_match:
        val = "Positive" if "positive" in text else "Negative" if "negative" in text else "Neutral"
        tool_res = edit_interaction.invoke({"field_name": "observed_sentiment", "field_value": val})
        tools_called.append({"name": "edit_interaction", "args": {"field_name": "observed_sentiment", "field_value": val}, "result": tool_res})
        form_state["observed_sentiment"] = val
        reply = f"I've updated the observed sentiment to **{val}**."
        
    elif "type to" in text:
        val = "Meeting"
        if "call" in text: val = "Call"
        elif "email" in text: val = "Email"
        elif "webcast" in text: val = "Webcast"
        tool_res = edit_interaction.invoke({"field_name": "interaction_type", "field_value": val})
        tools_called.append({"name": "edit_interaction", "args": {"field_name": "interaction_type", "field_value": val}, "result": tool_res})
        form_state["interaction_type"] = val
        reply = f"I've set the interaction type to **{val}**."
        
    elif edit_match:
        field = edit_match.group(2).strip().replace(" ", "_")
        value = edit_match.group(3).strip()
        field_map = {
            "hcp": "hcp_name", "doctor": "hcp_name", "name": "hcp_name",
            "type": "interaction_type", "date": "date", "time": "time",
            "discussion": "topics_discussed", "topics": "topics_discussed",
            "outcome": "outcomes", "outcomes": "outcomes",
            "actions": "follow_up_actions", "action": "follow_up_actions", "follow_up": "follow_up_actions"
        }
        mapped_field = field_map.get(field.lower(), field)
        
        if mapped_field == "hcp_name":
            name_clean = value.lower().replace("dr.", "").strip()
            value = "Dr. " + " ".join([w.capitalize() for w in name_clean.split()])
        else:
            value = value.capitalize()

        tool_res = edit_interaction.invoke({"field_name": mapped_field, "field_value": value})
        tools_called.append({"name": "edit_interaction", "args": {"field_name": mapped_field, "field_value": value}, "result": tool_res})
        
        parsed = json.loads(tool_res)
        if parsed.get("status") == "success":
            form_state[mapped_field] = value
            reply = f"I've updated the **{mapped_field}** to '{value}'."
        else:
            reply = parsed.get("message", f"Failed to update field {field}.")

    elif correct_match:
        field = correct_match.group(1).strip()
        value = correct_match.group(2).strip()
        field_map = {
            "hcp": "hcp_name", "doctor": "hcp_name", "name": "hcp_name",
            "type": "interaction_type", "date": "date", "time": "time",
            "sentiment": "observed_sentiment", "outcomes": "outcomes",
            "follow_up": "follow_up_actions"
        }
        mapped_field = field_map.get(field.lower(), field)
        
        if mapped_field == "hcp_name":
            name_clean = value.lower().replace("dr.", "").strip()
            value = "Dr. " + " ".join([w.capitalize() for w in name_clean.split()])
        else:
            value = value.capitalize()
            
        tool_res = edit_interaction.invoke({"field_name": mapped_field, "field_value": value})
        tools_called.append({"name": "edit_interaction", "args": {"field_name": mapped_field, "field_value": value}, "result": tool_res})
        
        parsed = json.loads(tool_res)
        if parsed.get("status") == "success":
            form_state[mapped_field] = value
            reply = f"I've updated the **{mapped_field}** to '{value}'."
        else:
            reply = parsed.get("message", f"Failed to update field {field}.")
 
    elif "search hcp" in text or "find doctor" in text or "search doctor" in text:
        query = text.replace("search hcp", "").replace("find doctor", "").replace("search doctor", "").replace(":", "").strip()
        if not query:
            query = "Dr."
        tool_res = search_hcp.invoke({"query": query})
        tools_called.append({"name": "search_hcp", "args": {"query": query}, "result": tool_res})
        hcps = json.loads(tool_res)
        if hcps:
            reply = f"Here are the matching HCPs I found in the database:\n" + "\n".join([f"- **{h['name']}** ({h['specialty']} at {h['clinic']})" for h in hcps])
            form_state["hcp_name"] = hcps[0]["name"]
            reply += f"\n\nI have auto-filled **{hcps[0]['name']}** into the HCP Name field."
        else:
            reply = f"I couldn't find any HCP matching '{query}' in the database."
 
    elif "search material" in text or "search sample" in text or "find material" in text:
        query = text.replace("search material", "").replace("search sample", "").replace("find material", "").strip()
        tool_res = search_materials_and_samples.invoke({"query": query})
        tools_called.append({"name": "search_materials_and_samples", "args": {"query": query}, "result": tool_res})
        materials = json.loads(tool_res)
        if materials:
            reply = f"Here are the matching catalog items I found:\n" + "\n".join([f"- **{m['name']}** ({m['type'].capitalize()}, Stock: {m['stock']})" for m in materials])
        else:
            reply = f"No materials or samples found matching '{query}'."
 
    else:
        tool_res = log_interaction.invoke({"unstructured_text": message})
        tools_called.append({"name": "log_interaction", "args": {"unstructured_text": message}, "result": tool_res})
        
        parsed = json.loads(tool_res)
        for key, val in parsed.items():
            if val is not None and val != [] and val != "":
                form_state[key] = val
        
        hcp_info = f" **{form_state['hcp_name']}**" if form_state.get('hcp_name') else " an HCP"
        reply = f"I have processed your interaction details with{hcp_info} and successfully filled out the form fields on the left.\n\n"
        reply += f"**Extracted Info:**\n"
        if form_state.get("hcp_name"):
            reply += f"- **HCP Name:** {form_state['hcp_name']}\n"
        reply += f"- **Interaction Type:** {form_state['interaction_type']}\n"
        reply += f"- **Sentiment:** {form_state['observed_sentiment']}\n"
        if form_state.get("materials_shared"):
            reply += f"- **Materials Shared:** {', '.join(form_state['materials_shared'])}\n"
        if form_state.get("samples_distributed"):
            samples_str = ", ".join([f"{s['name']} (Qty: {s['quantity']})" for s in form_state['samples_distributed']])
            reply += f"- **Samples Distributed:** {samples_str}\n"
        
        if form_state.get("ai_suggested_follow_ups"):
            reply += f"\n**AI Suggested Follow-ups:**\n" + "\n".join([f"- {s}" for s in form_state["ai_suggested_follow_ups"]])
 
    return {
        "reply": reply,
        "form_state": form_state,
        "tools_called": tools_called
    }

def process_agent_chat(message: str, form_state: Dict[str, Any], chat_history: List[Dict[str, Any]]) -> Dict[str, Any]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return run_mock_agent(message, form_state, chat_history)
        
    try:
        graph = build_agent_graph()
        
        messages = []
        for msg in chat_history:
            if msg["sender"] == "user":
                messages.append(HumanMessage(content=msg["text"]))
            else:
                messages.append(AIMessage(content=msg["text"]))
        messages.append(HumanMessage(content=message))
        
        inputs = {
            "messages": messages,
            "form_state": form_state,
            "tools_called": [],
            "reply": ""
        }
        
        result = graph.invoke(inputs)
        
        return {
            "reply": result.get("reply", "I have processed your request."),
            "form_state": result.get("form_state", form_state),
            "tools_called": result.get("tools_called", [])
        }
        
    except Exception as e:
        print(f"Error running LangGraph: {e}. Falling back to simulator.")
        return run_mock_agent(message, form_state, chat_history)
