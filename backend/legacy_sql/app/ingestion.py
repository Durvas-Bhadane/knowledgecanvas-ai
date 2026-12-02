import io
import zipfile
from pathlib import Path
from sqlalchemy import select, delete
from pypdf import PdfReader
from docx import Document as Docx
from . import models as m, providers, storage
from .config import settings

def extract(data: bytes, filename: str) -> list[dict]:
    extension = Path(filename).suffix.lower()
    if extension in ('.txt', '.md'):
        text = data.decode('utf-8-sig')
        if '\x00' in text: raise ValueError('Binary data is not a text document.')
        pages = [{'text': text, 'page': None}]
    elif extension == '.pdf':
        if not data.startswith(b'%PDF-'): raise ValueError('Invalid PDF signature.')
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted: raise ValueError('Encrypted PDFs are unsupported.')
        if len(reader.pages) > 500: raise ValueError('PDF exceeds 500 page limit.')
        pages = [{'text': p.extract_text() or '', 'page': i + 1} for i, p in enumerate(reader.pages)]
    elif extension == '.docx':
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(info.file_size for info in archive.infolist()) > 50 * 1024 * 1024: raise ValueError('DOCX expands beyond permitted limit.')
            if 'word/document.xml' not in archive.namelist(): raise ValueError('Invalid DOCX content.')
        doc = Docx(io.BytesIO(data))
        pages = [{'text': '\n'.join(p.text for p in doc.paragraphs) + '\n' + '\n'.join(' | '.join(c.text for c in row.cells) for t in doc.tables for row in t.rows), 'page': None}]
    else: raise ValueError('Supported documents: PDF, DOCX, TXT, Markdown.')
    if not any(p['text'].strip() for p in pages): raise ValueError('No extractable text. Scanned PDFs require OCR before upload.')
    if sum(len(p['text']) for p in pages) > 2_000_000: raise ValueError('Document text exceeds 2 million characters.')
    return pages

def split(pages: list[dict]) -> list[dict]:
    if not 0 <= settings.chunk_overlap < settings.chunk_size: raise ValueError('Invalid chunk overlap configuration.')
    output = []
    for page in pages:
        text = ' '.join(page['text'].split())
        for start in range(0, len(text), settings.chunk_size - settings.chunk_overlap):
            section = text[start:start + settings.chunk_size]
            if section: output.append({'text': section, 'page': page['page'], 'offset': start})
            if start + settings.chunk_size >= len(text): break
    return output

def process(db, document: m.Document):
    pages = extract(storage.read(document.storage_key), document.original_filename)
    document.extracted_text = '\n\n'.join(p['text'] for p in pages)
    db.commit()
    chunks = split(pages)
    if db.bind.dialect.name != 'postgresql': raise providers.Unavailable('Semantic indexing requires PostgreSQL with pgvector. Extracted text is retained; configure DATABASE_URL and reindex.')
    vectors = providers.embed([chunk['text'] for chunk in chunks])
    db.execute(delete(m.Chunk).where(m.Chunk.document_id == document.id))
    for index, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True)):
        db.add(m.Chunk(document_id=document.id, knowledge_base_id=document.knowledge_base_id, owner_id=document.owner_id, chunk_index=index, text_content=chunk['text'], embedding=vector, embedding_model=settings.embedding_model, source_metadata={'page': chunk['page'], 'offset': chunk['offset'], 'filename': document.original_filename}))
    document.processing_status = 'INDEXED'; document.processing_error = None
    document.chunk_count = len(chunks); document.indexed_at = m.now()
    db.commit()

def retrieve(db, owner_id: str, kb_id: str, query: str, top_k: int = 5) -> list[dict]:
    if db.bind.dialect.name != 'postgresql': raise providers.Unavailable('Semantic retrieval requires PostgreSQL with pgvector; SQLite development mode does not simulate retrieval.')
    vector = providers.embed([query])[0]
    distance = m.Chunk.embedding.cosine_distance(vector)
    rows = db.execute(select(m.Chunk, distance.label('distance')).where(m.Chunk.owner_id == owner_id, m.Chunk.knowledge_base_id == kb_id, m.Chunk.embedding_model == settings.embedding_model, distance <= 1 - settings.retrieval_min_score).order_by(distance).limit(top_k)).all()
    return [{'chunk_id': chunk.id, 'document_id': chunk.document_id, 'text': chunk.text_content, 'similarity_score': 1 - float(distance), 'metadata': chunk.source_metadata, 'rank': index + 1} for index, (chunk, distance) in enumerate(rows)]
