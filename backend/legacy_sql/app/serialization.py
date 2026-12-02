from sqlalchemy import select, func
from . import models as m

def record(obj, exclude=()):
    return {column.key: getattr(obj, column.key) for column in obj.__table__.columns if column.key not in set(exclude) | {'password_hash', 'token_hash', 'storage_key', 'embedding'}}

def image(db, obj):
    result = record(obj)
    result.update(url=f'/api/v1/images/{obj.id}', download_url=f'/api/v1/images/{obj.id}/download', favorite=bool(db.scalar(select(m.Favorite.id).where(m.Favorite.generated_image_id == obj.id, m.Favorite.owner_id == obj.owner_id))))
    return result

def generation(db, obj):
    result = record(obj)
    result['images'] = [image(db, i) for i in db.scalars(select(m.Image).where(m.Image.generation_job_id == obj.id))]
    result['sources'] = [record(s) for s in db.scalars(select(m.Source).where(m.Source.generation_job_id == obj.id).order_by(m.Source.rank))]
    return result

def page(db, query, number=1, size=20, serialize=record):
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    return {'items': [serialize(item) for item in db.scalars(query.offset((number-1)*size).limit(size))], 'total': total, 'page': number, 'page_size': size}
