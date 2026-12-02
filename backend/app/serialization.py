from . import models as m

HIDDEN={'_id','password_hash','token_hash','storage_key','embedding','deleting','lease_token','index_version'}

def record(obj,exclude=()):
    if obj is None:return None
    return {key:value for key,value in obj.items() if key not in HIDDEN|set(exclude)}

def image(db,obj):
    result=record(obj)
    result.update(url=f"/api/v1/images/{obj['id']}",download_url=f"/api/v1/images/{obj['id']}/download",favorite=bool(db.favorites.find_one({'generated_image_id':obj['id'],'owner_id':obj['owner_id']})))
    return result

def generation(db,obj):
    if not obj:return None
    result=record(obj)
    result['images']=[image(db,i) for i in db.generated_images.find({'generation_job_id':obj['id'],'owner_id':obj['owner_id']})]
    result['sources']=[record(s) for s in db.retrieved_sources.find({'generation_job_id':obj['id']}).sort('rank',1)]
    return result

def page(collection,query,number=1,size=20,serialize=record):
    query={**query,'deleting':{'$ne':True}}
    return {'items':[serialize(item) for item in collection.find(query).sort('created_at',-1).skip((number-1)*size).limit(size)],'total':collection.count_documents(query),'page':number,'page_size':size}
