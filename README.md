# Engineering AI Documentation Assistant

Private, local AI for electrical and computer engineering. Upload PDFs (datasheets, manuals,
specs), ask questions, and get answers with clickable page citations. The AI runs on your own
computer through **Ollama** (default model `qwen2.5:7b`). No API key, no cloud, no cost.

## Features
- Streaming chat with Stop, Regenerate, Retry, Edit and Copy; Markdown, tables, code highlighting
  (Python, C, C++, Java, Verilog, MATLAB) and KaTeX equations; English and Arabic (right-to-left)
- Six AI modes: General, Document Analysis, Step-by-Step Tutor, Exam Preparation, Code, Research
- Conversation history with search, rename, delete and Markdown export
- Documents: multi-file drag and drop, real upload progress, size and page count, choose which
  documents the AI may use
- PDF viewer next to the chat (resizable). Click a citation to open that page
- Engineering toolbox (exact local calculations): Ohm's law, series/parallel, resistor colors,
  capacitor/inductor (reactance, RC/RL, resonance), frequency/period, number bases, truth tables
- Local AI dashboard: connection status, installed-model switcher, temperature, max length,
  response time per answer
- Light and dark mode; works on desktop, tablet and phone

## Run (Windows)
1. Install Ollama and run `ollama pull qwen2.5:7b` (once).
2. In a terminal:
```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0
```
3. Open http://127.0.0.1:8000 (phone on same Wi-Fi: `http://<your-computer-IP>:8000`).

Optional settings go in a `.env` file (see `.env.example`).
The page loads its Markdown, math and code-highlighting libraries from a CDN, so the first load
needs internet. Without it, the app still works but shows plain text.

## Tests
`cd backend && pytest`
