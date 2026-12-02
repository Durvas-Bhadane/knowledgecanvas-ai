import io
import wave
from pathlib import Path
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
import pytest
from app import ingestion,providers
from conftest import register

def wav_data():
    data=io.BytesIO()
    with wave.open(data,'wb') as audio:
        audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(16000);audio.writeframes(b'\x00\x00'*160)
    return data.getvalue()

def test_docx_text_and_table_extraction():
    document=Document();document.add_paragraph('A red brick courtyard.')
    table=document.add_table(rows=1,cols=2);table.cell(0,0).text='Material';table.cell(0,1).text='Stone'
    data=io.BytesIO();document.save(data)
    text=ingestion.extract(data.getvalue(),'architecture.docx')[0]['text']
    assert 'red brick courtyard' in text and 'Material | Stone' in text
    with pytest.raises(Exception):ingestion.extract(b'Not a zip archive','bad.docx')

def test_pdf_text_extraction_preserves_page_and_scans_fail():
    writer=PdfWriter();page=writer.add_blank_page(width=300,height=300)
    font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
    stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 10 200 Td (A stone arch.) Tj ET')
    page[NameObject('/Contents')]=writer._add_object(stream)
    data=io.BytesIO();writer.write(data)
    pages=ingestion.extract(data.getvalue(),'architecture.pdf')
    assert pages[0]['page']==1 and 'stone arch' in pages[0]['text']
    blank=PdfWriter();blank.add_blank_page(width=100,height=100);data=io.BytesIO();blank.write(data)
    with pytest.raises(ValueError,match='OCR'):ingestion.extract(data.getvalue(),'scan.pdf')

def test_valid_audio_unavailable_and_temporary_cleanup(client,monkeypatch):
    register(client)
    assert client.post('/api/v1/transcription',files={'file':('voice.wav',wav_data(),'audio/wav')}).status_code==503
    monkeypatch.setattr(providers,'check',lambda *args:None)
    captured=[]
    def fail(path):
        assert Path(path).exists();captured.append(path)
        raise providers.Unavailable('No speech detected.')
    monkeypatch.setattr(providers,'transcribe',fail)
    response=client.post('/api/v1/transcription',files={'file':('voice.wav',wav_data(),'audio/wav')})
    assert response.status_code==503
    assert captured and not Path(captured[0]).exists()
