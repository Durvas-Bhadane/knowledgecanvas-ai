import io
import zipfile
from pathlib import Path
import math
import uuid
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

def process(db,document):
    pages=extract(storage.read(document['storage_key']),document['original_filename'])
    db.documents.update_one({'_id':document['id']},{'$set':{'extracted_text':'\n\n'.join(p['text'] for p in pages)}})
    chunks=split(pages)
    vectors=providers.embed([chunk['text'] for chunk in chunks])
    version=str(uuid.uuid4())
    records=[m.entity(document_id=document['id'],knowledge_base_id=document['knowledge_base_id'],owner_id=document['owner_id'],chunk_index=index,index_version=version,text_content=chunk['text'],embedding=vector,embedding_model=settings.embedding_model,source_metadata={'page':chunk['page'],'offset':chunk['offset'],'filename':document['original_filename']}) for index,(chunk,vector) in enumerate(zip(chunks,vectors,strict=True))]
    try:
        if records:db.document_chunks.insert_many(records,ordered=True)
        result=db.documents.update_one({'_id':document['id'],'processing_status':'PROCESSING','lease_token':document['lease_token'],'deleting':{'$ne':True}},{'$set':{'processing_status':'INDEXED','processing_error':None,'chunk_count':len(records),'indexed_at':m.now(),'index_version':version,'embedding_model':settings.embedding_model}})
        if not result.modified_count:raise providers.Unavailable('Document processing lease expired or document was removed.')
    except Exception:
        db.document_chunks.delete_many({'document_id':document['id'],'index_version':version})
        raise
    db.document_chunks.delete_many({'document_id':document['id'],'index_version':{'$ne':version}})

def cosine(first,second):
    if len(first)!=len(second):raise providers.Unavailable('Stored embedding dimension differs from query. Reindex documents.')
    a=sum(float(v)*float(v) for v in first);b=sum(float(v)*float(v) for v in second)
    if not a or not b:return 0.0
    score=sum(float(x)*float(y) for x,y in zip(first,second,strict=True))/math.sqrt(a*b)
    if not math.isfinite(score):raise providers.Unavailable('Embedding contains invalid numeric values. Reindex documents.')
    return max(-1.0,min(1.0,score))

def retrieve(db,owner_id,kb_id,query,top_k=5):
    docs={doc['id']:doc for doc in db.documents.find({'owner_id':owner_id,'knowledge_base_id':kb_id,'processing_status':'INDEXED','deleting':{'$ne':True},'embedding_model':settings.embedding_model},{'id':1,'index_version':1})}
    if not docs:return []
    vector=providers.embed([query])[0]
    predicate={'owner_id':owner_id,'knowledge_base_id':kb_id,'embedding_model':settings.embedding_model,
               '$or':[{'document_id':identity,'index_version':doc['index_version']} for identity,doc in docs.items()]}
    count=db.document_chunks.count_documents(predicate)
    if count>settings.retrieval_max_chunks:raise providers.Unavailable('Knowledge base exceeds the local exact-search chunk limit. Split the knowledge base or increase RETRIEVAL_MAX_CHUNKS after measuring memory and latency.')
    results=[]
    for chunk in db.document_chunks.find(predicate):
        if chunk['index_version']!=docs[chunk['document_id']]['index_version']:continue
        score=cosine(vector,chunk['embedding'])
        if score>=settings.retrieval_min_score:results.append({'chunk_id':chunk['id'],'document_id':chunk['document_id'],'text':chunk['text_content'],'similarity_score':score,'metadata':chunk['source_metadata']})
    results.sort(key=lambda item:(-item['similarity_score'],item['chunk_id']))
    return [{**source,'rank':index+1} for index,source in enumerate(results[:top_k])]


