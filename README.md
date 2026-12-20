# 🤖 Mini AI Avatar Assistant

A multimodal AI assistant that combines Large Language Models, Memory, Voice Interaction, Document Understanding, Web Search, and a 3D Animated Avatar.

The assistant can:
- Chat with users using AI
- Remember previous conversations
- Read and answer questions from PDF/DOCX files
- Speak responses using offline TTS
- Accept voice input
- Search the web for live information
- Control a 3D avatar with emotions and animations

---

# 🚀 Features

## 💬 AI Chat
- LLM powered conversations
- Custom AI personality
- Context-aware responses
- Markdown support
- Code syntax highlighting

## 🧠 AI Memory
The assistant remembers previous conversations using vector memory.

Technologies:
- ChromaDB
- ONNX MiniLM

Flow:
```
Conversation
     |
     ↓
Embedding Generation
     |
     ↓
ChromaDB Storage
     |
     ↓
Memory Retrieval
```

## 📄 Document Question Answering (RAG)

Supported files:
- PDF
- DOCX

Pipeline:
```
Upload File
     |
     ↓
Extract Text
     |
     ↓
Split Into Chunks
     |
     ↓
Generate Embeddings
     |
     ↓
Store In ChromaDB
     |
     ↓
Answer Questions
```

Used:
- PyPDF
- python-docx
- LangChain Text Splitter
- ChromaDB

## 🌐 Web Search

The assistant can fetch live information.

Examples:
- Weather
- News
- Sports
- Current events

Flow:
```
User Question
      |
      ↓
Router Service
      |
      ↓
Need Web Search?
      |
      ↓
Search Web
      |
      ↓
Generate Answer
```

## 🗣️ Voice Assistant

### Text To Speech

Used:
- Piper TTS

Features:
- Offline
- Free
- Fast
- No API cost

Flow:
```
AI Response
     |
     ↓
Piper TTS
     |
     ↓
WAV audio in chat response
     |
     ↓
Audio Playback
```

## 🧍 3D AI Avatar

Built using:
- Three.js
- React Three Fiber
- Drei

Avatar animations:
- Idle
- Thinking
- Happy
- Sad

Emotion flow:
```
User Input
     |
     ↓
Emotion Detection
     |
     ↓
Avatar Animation
```

---

# 🛠️ Technology Stack

## Frontend

| Technology | Purpose |
|---|---|
| React | UI |
| Vite | Development Server |
| Three.js | 3D Rendering |
| React Three Fiber | React 3D Integration |
| Drei | Three.js Helpers |
| Axios | API Requests |
| React Markdown | Markdown Rendering |
| Prism | Code Highlighting |

## Backend

| Technology | Purpose |
|---|---|
| FastAPI | Backend API |
| Uvicorn | Server |
| Python | Backend Logic |
| OpenRouter | LLM API |
| ChromaDB | Vector Database |
| ONNX MiniLM | Embeddings |
| Piper TTS | Speech Generation |
| PyPDF | PDF Processing |
| python-docx | DOCX Processing |

---

# 📂 Project Structure

```
Mini_AI_Avatar/

│
├── backend/
│   ├── main.py
│   ├── api/
│   ├── services/
│   ├── database/
│   └── models/piper/
├── frontend/
│   ├── public/
│   └── src/
├── Dockerfile
└── requirement.txt
```

---

# Run locally

Use Python 3.12 and Node.js 22.12 or later.

1. Copy [`.env.example`](.env.example) to `.env` at the project root. Set `OPENROUTER_API_KEY` for chat and `TAVILY_API_KEY` for live web search. Set `OPENROUTER_MODEL` if you want a specific model. The default is `openrouter/free`.
2. Create a Python virtual environment with `python -m venv .venv`. Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash.
3. Install dependencies and serve the production frontend with FastAPI.

    ```sh
    python -m pip install -r requirement.txt
    npm --prefix frontend ci
    npm --prefix frontend run build
    python -m uvicorn main:app --app-dir backend
    ```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). For hot reloading, keep FastAPI running and use `npm --prefix frontend run dev` in another terminal. Vite proxies API calls to FastAPI. Local development downloads each model when its feature is first used.

# Deploy a single container

The [Dockerfile](Dockerfile) builds the React frontend, installs the Python dependencies, and caches the embedding, emotion, and Whisper models. FastAPI serves the UI and API on the same port.

```sh
docker build -t nyra-avatar .
docker run --rm -p 127.0.0.1:8000:8000 --env-file .env -e AVATAR_SECURE_COOKIE=0 --mount source=nyra-data,target=/app/data nyra-avatar
```

For a live deployment, point your Docker host at the repository root. Configure the server-side keys in the host's secret settings and set the health check to `/health`. The container uses the host's `PORT` and defaults to port 8000. Keep the default secure cookie setting on HTTPS. Mount a writable volume at `/app/data` to keep Chroma records across restarts. Use one replica with the embedded Chroma databases.

After deployment, open the HTTPS URL, confirm the avatar loads, send a chat message, upload a PDF or DOCX and ask about it, and test the microphone. The health endpoint reports whether the provider keys are configured. A successful reply and live search confirm the respective provider connections.

---

# 🧠 ChromaDB Storage

ChromaDB stores:

- Conversation memory
- Document embeddings

Location:

```
backend/database/chroma_db/
```

The app scopes conversation memory and document retrieval to a browser session. Existing unscoped records remain on disk. The cookie expires after 30 days.

Embedding model:

```
all-MiniLM-L6-v2
```

---

# 🔄 Complete System Flow

```
User
 |
 ↓
React Frontend
 |
 ↓
FastAPI Backend
 |
 ├── OpenRouter LLM
 |
 ├── ChromaDB Memory
 |
 ├── Document RAG
 |
 ├── Web Search
 |
 └── Piper TTS
          |
          ↓
     Speech Output
          |
          ↓
      3D Avatar
```

---

# 📚 RAG Pipeline

Document Upload:

```
PDF/DOCX
   |
   ↓
Text Extraction
   |
   ↓
Chunk Creation
   |
   ↓
Embeddings
   |
   ↓
ChromaDB
```

Question:

```
User Question
       |
       ↓
Query Embedding
       |
       ↓
Similarity Search
       |
       ↓
Relevant Context
       |
       ↓
LLM Response
```
---

# ⚠️ Limitations

- Lip-sync requires avatar models with facial morph targets.
- Some scanned PDFs cannot extract text.
- Avatar animation depends on available model animations.
- Local TTS quality depends on selected Piper model.

---
