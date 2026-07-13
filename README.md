# AuraCRM: AI-First HCP Log Interaction Screen

AuraCRM is an AI-first Healthcare Professional (HCP) Customer Relationship Management (CRM) module focused on the **Log Interaction Screen**. 

This system provides a modern, dual-input interface where sales representatives can either fill out a structured log form manually or describe their meeting in unstructured plain text to an AI Assistant, which automatically populates the form using a LangGraph workflow.

---

## Features

- **Conversational Form Filling**: Type an unstructured meeting description (e.g. *"Met with Dr. Sarah Connor today at 2 PM. Discussed Cardiology guidelines. She was very positive. Shared Cardiovascular Guidelines and gave 3 Cardiovax Samples. Agreed to schedule standard follow-up call."*), and watch the form fill itself in real-time.
- **5 LangGraph Agent Tools**:
  1. `log_interaction`: Extracts fields from unstructured text.
  2. `edit_interaction`: Edits specific fields in the active state.
  3. `search_hcp`: Locates doctor profiles in the database.
  4. `search_materials_and_samples`: Queries scientific materials and drug sample stock.
  5. `suggest_follow_ups`: Generates next steps based on topics and outcomes.
- **Simulated Voice Dictation**: Click the microphone icon next to "Topics Discussed" to simulate a real-time speech-to-text recording, transcribing the audio, and executing the AI agent.
- **Interactive Tool Execution Badges**: The AI Assistant chat prints logs of every tool executed. You can click on the tool badges in the chat to see their JSON inputs and database outputs.
- **Actionable Suggestions**: Add AI-suggested follow-ups straight to your Follow-up Actions textarea with a single click.
- **State-of-the-Art Dark Aesthetics**: Built using vanilla CSS grid structures, custom glowing inputs, glassmorphic card backdrops, and active-status indications.

---

## Technology Stack

- **Frontend**: React (Vite) + Redux Toolkit for state management + Lucide React for modern icons.
- **Backend**: FastAPI + SQLAlchemy (SQLite database).
- **AI Agent Framework**: LangGraph.
- **LLM**: Groq API (`gemma2-9b-it` or `llama-3.3-70b-versatile`).
- **Styling**: Premium Vanilla CSS.

---

## How to Run the Project

### 1. Prerequisites
- Node.js (v18+)
- Python (v3.10+)

### 2. Backend Setup
1. Open a terminal and navigate to the `backend` directory:
   ```bash
   cd backend
   ```
2. Activate the virtual environment:
   - **Windows**:
     ```bash
     .\venv\Scripts\activate
     ```
   - **macOS/Linux**:
     ```bash
     source venv/bin/activate
     ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Seed the database (creates tables and populates doctors and brochures):
   ```bash
   python seed.py
   ```
5. Start the FastAPI server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

### 3. Frontend Setup
1. Open a new terminal and navigate to the `frontend` directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the React development server:
   ```bash
   npm run dev
   ```
4. Open your browser to: **`http://localhost:5173`**.

---

## Activating Live Groq LLM Mode

By default, the backend runs in a deterministic fallback mode so it runs without keys. To use a real Groq LLM:
1. In the `backend` folder, create a `.env` file:
   ```env
   GROQ_API_KEY=gsk_your_actual_groq_api_key_here
   ```
2. Restart the FastAPI server. The LangGraph agent will now call the live `gemma2-9b-it` model on Groq to perform dynamic extraction and tool routing.
