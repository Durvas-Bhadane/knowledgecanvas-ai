from app.config import settings

def test_chunked_body_without_content_length_is_limited_before_json_parsing(client,monkeypatch):
    monkeypatch.setattr(settings,'max_upload_mb',0)
    def stream():
        yield b'"'+b'a'*(700*1024)
        yield b'a'*(700*1024)+b'"'
    response=client.post('/api/v1/auth/register',content=stream(),headers={'Content-Type':'application/json','Transfer-Encoding':'chunked'})
    assert response.status_code==413,response.text
    assert response.json()['detail']=='Request body exceeds size limit.'

def test_content_length_rejected_early(client,monkeypatch):
    monkeypatch.setattr(settings,'max_upload_mb',0)
    response=client.post('/api/v1/auth/login',content=b'x',headers={'Content-Length':str(2*1024*1024)})
    assert response.status_code==413
