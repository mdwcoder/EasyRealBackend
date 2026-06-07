from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.generated import models


def list_items(db: Session, model):
    return db.scalars(select(model).order_by(model.id)).all()


def get_item(db: Session, model, item_id: int):
    item = db.get(model, item_id)
    if not item:
        raise HTTPException(status_code=404, detail='Item not found')
    return item


def create_item(db: Session, model, payload):
    item = model(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_item(db: Session, model, item_id: int, payload):
    item = get_item(db, model, item_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, model, item_id: int):
    item = get_item(db, model, item_id)
    db.delete(item)
    db.commit()
    return {'detail': 'Item deleted'}
