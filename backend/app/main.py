import logging
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .db import database,initialize
from .providers import Unavailable
from . import api_auth, api_knowledge, api_generation, api_system

@asynccontextmanager
async def lifespan(app):
    initialize()
    yield

app=FastAPI(title='KnowledgeCanvas AI',version='2.0.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=[settings.frontend_url],allow_credentials=True,allow_methods=['GET','POST','PATCH','DELETE'],allow_headers=['Content-Type'])
buckets=defaultdict(deque);lock=threading.Lock()

@app.middleware('http')
async def protections(request:Request,call_next):
    if request.method in ('POST','PATCH','DELETE','PUT'):
        origin=request.headers.get('origin')
        if (origin and origin!=settings.frontend_url) or request.headers.get('sec-fetch-site')=='cross-site':return JSONResponse({'detail':'Untrusted request origin.'},status_code=403)
        length=request.headers.get('content-length')
        if length and (not length.isdigit() or int(length)>(settings.max_upload_mb+1)*1024*1024):return JSONResponse({'detail':'Request body exceeds size limit.'},status_code=413)
        identity=request.client.host if request.client else 'unknown'
        auth=request.url.path in ('/api/v1/auth/login','/api/v1/auth/register')
        key=(identity,'auth' if auth else 'write');limit=15 if auth else 120
        with lock:
            now=time.monotonic();bucket=buckets[key]
            while bucket and bucket[0]<now-60:bucket.popleft()
            if len(bucket)>=limit:return JSONResponse({'detail':'Too many requests. Retry in one minute.'},status_code=429,headers={'Retry-After':'60'})
            bucket.append(now)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='same-origin'
    if request.url.path.startswith('/api/'):response.headers['Cache-Control']='no-store'
    return response

@app.exception_handler(Unavailable)
async def unavailable(request,exc):return JSONResponse({'detail':str(exc)},status_code=503)

@app.exception_handler(ValueError)
async def value_error(request,exc):return JSONResponse({'detail':str(exc)},status_code=422)

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    return JSONResponse({'detail':'; '.join('.'.join(str(x) for x in error['loc'][1:])+': '+error['msg'] for error in exc.errors())},status_code=422)

@app.exception_handler(Exception)
async def failure(request,exc):
    logging.getLogger(__name__).error('Request failed: %s',type(exc).__name__)
    return JSONResponse({'detail':'Internal operation failed. Contact the operator with the request time.'},status_code=500)

@app.get('/health')
def health():return {'status':'ok'}

@app.get('/ready')
def ready():
    try:
        db=database();db.command('ping')
        if not db.schema_versions.find_one({'_id':'mongodb_v1'}):raise RuntimeError('Indexes not initialized')
        return {'status':'ready','database':'mongodb','semantic_retrieval':True,'retrieval_strategy':'exact_cosine'}
    except Exception:return JSONResponse({'status':'not_ready','detail':'MongoDB or collection indexes unavailable.'},status_code=503)

for router in (api_auth.router,api_knowledge.router,api_generation.router,api_system.router):app.include_router(router)

from .body_limit import BodyLimitMiddleware
app.add_middleware(BodyLimitMiddleware)
