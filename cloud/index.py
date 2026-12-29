"""Stateless cloud demo. No shared document storage or local model dependencies."""
import asyncio, os, json, time, hmac
from pathlib import Path
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI()
API = 'https://generativelanguage.googleapis.com/v1beta/models'
MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash-lite')
FALLBACK_MODEL = os.getenv('GEMINI_FALLBACK_MODEL', 'gemini-3.5-flash-lite') or MODEL
# (model, seconds to wait for its first words) in the order they are tried.
ATTEMPTS = [(MODEL,4),(FALLBACK_MODEL,15),(FALLBACK_MODEL,15)]
RETRY_PAUSE = 1  # Seconds before asking the same model again, as Google advises for 503 and 429.
NEXT_CHUNK_WAIT = 20
THINKING_TOKENS = 1024  # Thinking counts toward maxOutputTokens, so leave room for it.
PROMPTS = {'general':'Answer engineering questions accurately.', 'tutor':'Explain step by step with units.', 'exam':'Create practice questions and an answer key.', 'code':'Explain or debug engineering code.'}
class Chat(BaseModel):
    message: str = Field(min_length=1,max_length=4000)
    mode: str = 'general'
    history: list[dict] = Field(default_factory=list,max_length=100)
    temperature: float = Field(default=.3,ge=0,le=2)
    max_tokens: int = Field(default=1024,ge=64,le=8192)

async def gemini(client, model, key, payload):
    """Yield the answer text piece by piece as Gemini writes it."""
    config=dict(payload['generationConfig'])
    if not model.startswith('gemini-2'):  # Gemini 2.x rejects thinkingLevel.
        config['thinkingConfig']={'thinkingLevel':'LOW'}
    async with client.stream('POST',f'{API}/{model}:streamGenerateContent',params={'alt':'sse'},headers={'x-goog-api-key':key},json={**payload,'generationConfig':config}) as r:
        r.raise_for_status()
        async for line in r.aiter_lines():
            if not line.startswith('data:'): continue
            candidates=json.loads(line[5:]).get('candidates') or [{}]
            for part in candidates[0].get('content',{}).get('parts',[]):
                if part.get('text') and not part.get('thought'): yield part['text']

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
    payload={'systemInstruction':{'parts':[{'text':PROMPTS[req.mode]+' Reply in English unless the user writes in another language; then reply in that language. Use Markdown and LaTeX $...$ or $$...$$. Acknowledge uncertainty.'}]},'contents':contents,'generationConfig':{'temperature':req.temperature,'maxOutputTokens':min(req.max_tokens,2048)+THINKING_TOKENS}}
    def event(data): return 'data: '+json.dumps(data)+'\n\n'
    async def run():
        start=time.monotonic()
        reasons=[]
        async with httpx.AsyncClient(timeout=httpx.Timeout(NEXT_CHUNK_WAIT,connect=5)) as client:
            for i,(model,first_wait) in enumerate(ATTEMPTS):
                if i and model==ATTEMPTS[i-1][0]: await asyncio.sleep(RETRY_PAUSE)
                stream=gemini(client,model,key,payload)
                started=False
                try:
                    text=await asyncio.wait_for(anext(stream,None),first_wait)
                    while text is not None:
                        started=True
                        yield event({'type':'token','text':text})
                        text=await asyncio.wait_for(anext(stream,None),NEXT_CHUNK_WAIT)
                    if started:
                        yield event({'type':'done','seconds':round(time.monotonic()-start,2),'model':model})
                        return
                    reason='empty answer'
                except httpx.HTTPStatusError as e: reason=f'HTTP {e.response.status_code}'
                except Exception as e: reason=type(e).__name__
                finally: await stream.aclose()
                # Shows up in the Vercel logs. Never log the key or the visitor's question.
                print(f'gemini {model} failed after {time.monotonic()-start:.1f}s: {reason}',flush=True)
                reasons.append(reason)
                if started:
                    yield event({'type':'error','message':'The answer was cut off. Please try again.'}); return
        if all(r=='HTTP 429' for r in reasons):
            yield event({'type':'error','message':'Free AI quota reached. Try again later.'})
        else:
            yield event({'type':'error','message':'The AI service is busy right now. Please try again in a minute.'})
    return StreamingResponse(run(),media_type='text/event-stream',headers={'Cache-Control':'no-store'})

if (Path(__file__).parent / "public").is_dir():
    app.mount("/", StaticFiles(directory=Path(__file__).parent / "public", html=True), name="frontend")
