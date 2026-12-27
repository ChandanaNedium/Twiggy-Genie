from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User,Order
from auth import get_current_user
from schemas import PreviewRequest,PlaceOrderRequest
from services.commerce import preview,place,order_dict,current_status
router=APIRouter(prefix='/api',tags=['Orders'])
@router.post('/orders/preview')
def preview_order(p:PreviewRequest,db:Session=Depends(get_db),u:User=Depends(get_current_user)):return preview(db,u,p.address,p.confirm_over_2000)
@router.post('/orders/place')
def place_order(p:PlaceOrderRequest,db:Session=Depends(get_db),u:User=Depends(get_current_user)):return place(db,u,p.confirmation_id)
@router.get('/orders')
def orders(db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 return [order_dict(o)|{'status':current_status(o)} for o in db.query(Order).filter(Order.user_id==u.id).order_by(Order.created_at.desc()).all()]
@router.get('/orders/{oid}')
def track(oid:str,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 o=db.query(Order).filter(Order.id==oid,Order.user_id==u.id).first()
 if not o:raise HTTPException(404,'Order not found')
 return order_dict(o)|{'status':current_status(o),'lifecycle':['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED']}
@router.post('/orders/{oid}/simulate')
def simulate(oid:str,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 o=db.query(Order).filter(Order.id==oid,Order.user_id==u.id).first()
 if not o:raise HTTPException(404,'Order not found')
 stages=['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED'];now=current_status(o);idx=stages.index(now) if now in stages else 0;o.status=stages[min(idx+1,4)];db.commit();return order_dict(o)
@router.post('/orders/{oid}/cancel')
def cancel(oid:str,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 o=db.query(Order).filter(Order.id==oid,Order.user_id==u.id).first()
 if not o:raise HTTPException(404,'Order not found')
 if current_status(o) not in ('PLACED','ACCEPTED'):raise HTTPException(409,'Order can no longer be cancelled')
 o.status='CANCELLED';db.commit();return order_dict(o)
