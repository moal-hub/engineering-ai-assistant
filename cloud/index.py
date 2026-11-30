"""Stateless cloud demo. No shared document storage or local model dependencies."""
import os, json, time, hmac
from pathlib import Path
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI()
MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash-lite')
PROMPTS = {'general':'Answer engineering questions accurately.', 'tutor':'Explain step by step with units.', 'exam':'Create practice questions and an answer key.', 'code':'Explain or debug engineering code.'}
class Chat(BaseModel):
    message: str = Field(min_length=1,max_length=4000)
    mode: str = 'general'
    history: list[dict] = Field(default_factory=list,max_length=100)
    temperature: float = Field(default=.3,ge=0,le=2)
    max_tokens: int = Field(default=1024,ge=64,le=8192)

@app.get('/health')
def health(): return {'status':'healthy'}

@app.get('/ollama/status')
def status():
    return {'connected':bool(os.getenv('GEMINI_API_KEY')), 'models':[MODEL], 'default':MODEL,'provider':'gemini','documents':False}

@app.get('/documents')
def documents(): return []

@app.post('/chat/stream')
async def chat(request: Request):
    key=os.getenv('GEMINI_API_KEY','')
    if not key: return JSONResponse({'detail':'Cloud AI is not configured.'},503)
    code=os.getenv('APP_ACCESS_CODE','')
    if code and not hmac.compare_digest(request.headers.get('x-access-code',''),code):
        return JSONResponse({'detail':'Access code required.'},401)
    body=bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body)>64000: return JSONResponse({'detail':'Request too large.'},413)
    try: req=Chat.model_validate_json(body)
    except Exception: return JSONResponse({'detail':'Invalid chat request.'},422)
    if req.mode not in PROMPTS: return JSONResponse({'detail':'Document modes are local-only.'},400)
    contents=[]
    for m in req.history[-6:]:
        if m.get('role') in ('user','assistant') and isinstance(m.get('content'),str):
            contents.append({'role':'model' if m['role']=='assistant' else 'user','parts':[{'text':m['content'][:2000]}]})
    contents.append({'role':'user','parts':[{'text':req.message}]})
    payload={'systemInstruction':{'parts':[{'text':PROMPTS[req.mode]+' Reply in the user language. Use Markdown and LaTeX $...$ or $$...$$. Acknowledge uncertainty.'}]},'contents':contents,'generationConfig':{'temperature':req.temperature,'maxOutputTokens':min(req.max_tokens,2048)}}
    def event(data): return 'data: '+json.dumps(data)+'\n\n'
    async def run():
        start=time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=40) as client:
                r=await client.post(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',headers={'x-goog-api-key':key},json=payload)
            if r.status_code==429:
                yield event({'type':'error','message':'Free AI quota reached. Try again later.'}); return
            r.raise_for_status()
            parts=r.json().get('candidates',[{}])[0].get('content',{}).get('parts',[])
            answer=''.join(p.get('text','') for p in parts if not p.get('thought'))
            if not answer: raise ValueError('empty response')
            yield event({'type':'token','text':answer})
            yield event({'type':'done','seconds':round(time.monotonic()-start,2),'model':MODEL})
        except Exception:
            yield event({'type':'error','message':'Cloud AI unavailable. Check model availability or try again later.'})
    return StreamingResponse(run(),media_type='text/event-stream',headers={'Cache-Control':'no-store'})

if (Path(__file__).parent / "public").is_dir():
    app.mount("/", StaticFiles(directory=Path(__file__).parent / "public", html=True), name="frontend")
