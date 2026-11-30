# Engineering AI Assistant

An AI-powered multidisciplinary technical assistant designed for engineering, computer science, mathematics, physics, and other STEM disciplines.

The platform supports technical question answering, step-by-step problem solving, mathematical reasoning, programming assistance, interactive engineering calculations, and PDF document analysis in local mode.

It offers both cloud-based AI through Google Gemini and private, local AI through Ollama.
## Live Cloud Demo

**[Launch Engineering AI Assistant](https://engineering-ai-assistant-kappa.vercel.app)**

The cloud version runs on Vercel using Google Gemini 4 Hydrogen. No local installation, Ollama, or running local server is required.

## Deployment Options

| Feature | Cloud Version | Local Version |
|---|---|---|
| AI model | Gemini 4 Hydrogen | Qwen 2.5 7B |
| Hosting | Vercel | Local computer |
| AI provider | Google Gemini API | Ollama |
| Installation required | No | Yes |
| PDF document analysis | Not currently supported | Supported |
| Usage | Subject to API quota | Local inference |
| Internet required | Yes | Initial setup and CDN resources |

## Features

- AI-powered engineering question answering.
- Step-by-step mathematical and engineering explanations.
- Streaming chat with Stop, Regenerate, Retry, Edit, and Copy.
- Markdown, tables, and KaTeX mathematical equation rendering.
- Code highlighting for Python, C, C++, Java, Verilog, and MATLAB.
- English and Arabic language support.
- Six AI modes: General, Document Analysis, Step-by-Step Tutor, Exam Preparation, Code, and Research.
- Conversation history with search, rename, delete, and Markdown export.
- Engineering toolbox: Ohm's law, series/parallel circuits, resistor colors, reactance, RC/RL circuits, resonance, frequency/period, number bases, and truth tables.
- Light and dark mode.
- Responsive interface for desktop, tablet, and mobile devices.

### Local-Only Features

- Multiple PDF document uploads with progress tracking.
- Datasheet, technical manual, and specification analysis.
- Clickable page citations.
- Integrated resizable PDF viewer.
- Local AI model switching.
- Private document processing through Ollama.

## Technology Stack

- **Backend:** Python, FastAPI
- **Frontend:** HTML, CSS, JavaScript
- **Local AI:** Ollama, Qwen 2.5 7B
- **Cloud AI:** Google Gemini 4 Hydrogen
- **Cloud Hosting:** Vercel
- **Mathematical Rendering:** KaTeX
- **Version Control:** Git and GitHub
- **Testing:** Pytest and GitHub Actions

## Project Structure

```text
engineering-ai-assistant/
├── .github/workflows/
├── backend/
├── frontend/
├── cloud/
│   ├── public/
│   ├── index.py
│   ├── requirements.txt
│   └── vercel.json
├── .gitignore
└── README.md
```

## Run Locally (Windows)

1. Install Ollama and download the model:

```bash
ollama pull qwen2.5:7b
```

2. Open a terminal in the project directory:

```cmd
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0
```

3. Open http://127.0.0.1:8000.

For mobile access on the same Wi-Fi network, use `http://<your-computer-IP>:8000`.

Optional settings can be configured in a `.env` file.

The interface loads Markdown, mathematical rendering, and code-highlighting libraries from a CDN.

## Cloud Deployment

The cloud version is deployed independently of the local application.

Required environment variables:

```text
AI_PROVIDER=gemini
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-4-hydrogen
```

Deploy from the cloud directory:

```bash
cd cloud
npx vercel --prod
```

API keys and local credentials must never be committed to GitHub.

## Tests

```bash
cd backend
pytest
```

Automated backend testing is configured through GitHub Actions.

## Limitations

- Cloud AI usage is subject to Gemini API quotas and model availability.
- PDF document analysis is currently supported only in the local version.
- AI-generated engineering answers should be independently verified before use in critical applications.
- The public cloud demo is intended for educational and demonstration purposes.
- Specialized calculation tools currently focus primarily on electronics and digital systems.
- Not all local features are available or fully tested in the cloud version.