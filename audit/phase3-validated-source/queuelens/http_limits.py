"""Bound incoming HTTP body bytes before FastAPI parses JSON or CSV."""
from fastapi.responses import JSONResponse

class BodyLimitMiddleware:
    def __init__(self,app,max_bytes=6_000_000):
        self.app=app
        self.max_bytes=max_bytes

    async def __call__(self,scope,receive,send):
        if scope['type']!='http':
            return await self.app(scope,receive,send)
        data=bytearray()
        while True:
            message=await receive()
            if message['type']=='http.disconnect':
                return
            chunk=message.get('body',b'')
            if len(data)+len(chunk)>self.max_bytes:
                response=JSONResponse(status_code=413,content={'detail':'Request body exceeds 6 MB'})
                return await response(scope,receive,send)
            data.extend(chunk)
            if not message.get('more_body',False):
                break
        delivered=False
        async def bounded_receive():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered=True
            return {'type':'http.request','body':bytes(data),'more_body':False}
        await self.app(scope,bounded_receive,send)
