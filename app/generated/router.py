from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.permissions import require_permission
from app.core.rate_limit import default_rate_limit
from app.db.session import get_db
from app.generated import models, schemas, service

router = APIRouter(prefix='/generated', tags=['generated'], dependencies=[Depends(default_rate_limit)])

@router.post('/products', response_model=schemas.ProductsPublic, dependencies=[Depends(require_permission('generated:products:create'))])
def create_products(payload: schemas.ProductsCreate, db: Session = Depends(get_db)):
    return service.create_item(db, models.Products, payload)

@router.get('/products', response_model=list[schemas.ProductsPublic], dependencies=[Depends(require_permission('generated:products:read'))])
def list_products(db: Session = Depends(get_db)):
    return service.list_items(db, models.Products)

@router.get('/products/{item_id}', response_model=schemas.ProductsPublic, dependencies=[Depends(require_permission('generated:products:read'))])
def get_products(item_id: int, db: Session = Depends(get_db)):
    return service.get_item(db, models.Products, item_id)

@router.patch('/products/{item_id}', response_model=schemas.ProductsPublic, dependencies=[Depends(require_permission('generated:products:update'))])
def update_products(item_id: int, payload: schemas.ProductsUpdate, db: Session = Depends(get_db)):
    return service.update_item(db, models.Products, item_id, payload)

@router.delete('/products/{item_id}', dependencies=[Depends(require_permission('generated:products:delete'))])
def delete_products(item_id: int, db: Session = Depends(get_db)):
    return service.delete_item(db, models.Products, item_id)
