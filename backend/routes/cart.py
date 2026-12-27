from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User,CartItem
from auth import get_current_user
from schemas import CartAdd
from services.commerce import add_item,cart_rows,cart_total
router=APIRouter(prefix='/api',tags=['Cart'])
@router.post('/cart/add')
def add(p:CartAdd,db:Session=Depends(get_db),u:User=Depends(get_current_user)):return {'message':'Item added safely','cart':add_item(db,u,p.dish_id,p.quantity)}
@router.get('/cart')
def view(db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 rows=cart_rows(db,u);return {'items':rows,'total':cart_total(rows)}
@router.patch('/cart/{dish_id}')
def quantity(dish_id:str,quantity:int,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 row=db.query(CartItem).filter(CartItem.user_id==u.id,CartItem.dish_id==dish_id).first()
 if not row:raise HTTPException(404,'Item not in cart')
 if quantity<=0:db.delete(row)
 else:row.quantity=min(quantity,20)
 db.commit();rows=cart_rows(db,u);return {'items':rows,'total':cart_total(rows)}
@router.delete('/cart/{dish_id}')
def remove(dish_id:str,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 row=db.query(CartItem).filter(CartItem.user_id==u.id,CartItem.dish_id==dish_id).first()
 if not row:raise HTTPException(404,'Item not in cart')
 db.delete(row);db.commit();rows=cart_rows(db,u);return {'items':rows,'total':cart_total(rows)}
@router.delete('/cart')
def clear(db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 db.query(CartItem).filter(CartItem.user_id==u.id).delete();db.commit();return {'items':[],'total':0}
