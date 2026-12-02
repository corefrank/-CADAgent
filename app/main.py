import os
from pathlib import Path
from threading import Lock
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field
from . import core, agent

load_dotenv(core.ROOT/'.env')
app=FastAPI(title='工程设计 RAG + CAD Agent 演示')
pending={}; lock=Lock()
class Question(BaseModel): question: str = Field(min_length=1,max_length=2000)
class Decision(BaseModel): proposal_id: str
@app.get('/',response_class=HTMLResponse)
def index(): return (core.ROOT/'app/index.html').read_text(encoding='utf-8')
@app.get('/api/health')
def health(): return {'ok':True}
@app.get('/api/sample')
def sample(): return core.inspect_dxf(core.sample())
@app.get('/api/search')
def search(q:str): return core.search(q[:500])
@app.post('/api/chat')
def chat(q:Question):
    try: return agent.run(q.question,pending)
    except Exception as e: raise HTTPException(502, detail=f'Agent 运行失败：{type(e).__name__}: {str(e)[:300]}')
@app.post('/api/approve')
def approve(d:Decision):
    with lock:
        p=pending.pop(d.proposal_id,None)
        if p is None: raise HTTPException(404,'提案不存在、已处理或服务已重启')
        try: path=core.export(p)
        except Exception:
            pending[d.proposal_id]=p
            raise
    return {'file':path.name,'drawing':core.inspect_dxf(path),'download_url':'/api/download/'+path.name}
@app.post('/api/reject')
def reject(d:Decision):
    with lock:
        if pending.pop(d.proposal_id,None) is None: raise HTTPException(404,'提案不存在或已处理')
    return {'status':'rejected'}
@app.get('/api/download/{filename}')
def download(filename:str):
    if not filename.startswith('panel_') or not filename.endswith('.dxf') or Path(filename).name != filename: raise HTTPException(400,'非法文件名')
    path=core.OUTPUT/filename
    if not path.is_file(): raise HTTPException(404,'文件不存在')
    return FileResponse(path,filename=filename,media_type='application/dxf')
