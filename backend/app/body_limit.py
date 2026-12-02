"""Bound bytes while receiving, before multipart parsing can spool to disk."""
from starlette.responses import JSONResponse
from .config import settings

class BodyTooLarge(Exception):
    pass

class BodyLimitMiddleware:
    def __init__(self,app):self.app=app

    async def __call__(self,scope,receive,send):
        if scope['type']!='http':
            return await self.app(scope,receive,send)
        maximum=(settings.max_upload_mb+1)*1024*1024
        consumed=0;exceeded=False;started=False
        async def limited_receive():
            nonlocal consumed,exceeded
            message=await receive()
            if message['type']=='http.request':
                consumed+=len(message.get('body',b''))
                if consumed>maximum:
                    exceeded=True
                    raise BodyTooLarge()
            return message
        async def guarded_send(message):
            nonlocal started
            if exceeded:return
            if message['type']=='http.response.start':started=True
            await send(message)
        try:
            await self.app(scope,limited_receive,guarded_send)
        except Exception:
            if not exceeded or started:raise
        if exceeded and not started:
            response=JSONResponse({'detail':'Request body exceeds size limit.'},status_code=413)
            await response(scope,receive,send)
