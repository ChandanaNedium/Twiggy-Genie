from fastapi import APIRouter,Depends,Query,HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Restaurant,Dish,User
from auth import get_current_user
from services.commerce import delivery_eta,is_safe_dish
router=APIRouter(prefix='/api',tags=['Restaurants and menus'])
@router.get('/restaurants')
def search_restaurants(city:str|None=None,cuisine:str|None=None,min_rating:float|None=Query(None,ge=0,le=5),open_only:bool=False,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 q=db.query(Restaurant).filter(Restaurant.city.ilike(f'%{city or u.city}%'))
 if cuisine:q=q.filter(Restaurant.cuisine.ilike(f'%{cuisine}%'))
 if min_rating is not None:q=q.filter(Restaurant.rating>=min_rating)
 if open_only:q=q.filter(Restaurant.is_open.is_(True))
 out=[]
 for r in q.order_by(Restaurant.rating.desc()).all():
  ds=db.query(Dish).filter(Dish.restaurant_id==r.id).all();eta=min((delivery_eta(r,u,d) for d in ds),default=15);out.append({'id':r.id,'name':r.name,'city':r.city,'cuisine':r.cuisine,'description':r.description,'rating':r.rating,'is_open':r.is_open,'price_band':r.price_band,'delivery_eta_minutes':eta})
 return out
@router.get('/restaurants/{rid}/menu')
def get_menu(rid:str,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 r=db.query(Restaurant).filter(Restaurant.id==rid).first()
 if not r:raise HTTPException(404,'Restaurant not found')
 return {'restaurant':{'id':r.id,'name':r.name,'city':r.city,'is_open':r.is_open,'description':r.description},'dishes':[{'id':d.id,'name':d.name,'veg_type':d.veg_type,'price':d.price,'jain_friendly':d.jain_friendly,'spice_level':d.spice_level,'allergens':d.allergens or [],'prep_minutes':d.prep_minutes,'rating':d.rating,'safe_for_profile':is_safe_dish(d,u)[0]} for d in r.dishes]}
@router.get('/dishes/search')
def search_dishes(q:str|None=None,cuisine:str|None=None,veg_only:bool=False,jain_only:bool=False,max_price:float|None=None,min_rating:float|None=None,max_eta:int|None=None,min_spice:int|None=None,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 query=db.query(Dish).join(Restaurant).filter(Restaurant.city.ilike(f'%{u.city}%'),Restaurant.is_open.is_(True))
 if q:query=query.filter(Dish.name.ilike(f'%{q}%'))
 if cuisine:query=query.filter(Restaurant.cuisine.ilike(f'%{cuisine}%'))
 if veg_only:query=query.filter(Dish.veg_type=='veg')
 if jain_only:query=query.filter(Dish.jain_friendly.is_(True))
 if max_price is not None:query=query.filter(Dish.price<=max_price)
 if min_rating is not None:query=query.filter(Dish.rating>=min_rating)
 if min_spice is not None:query=query.filter(Dish.spice_level>=min_spice)
 out=[]
 for d in query.limit(600).all():
  ok,_=is_safe_dish(d,u);eta=delivery_eta(d.restaurant,u,d)
  if ok and (max_eta is None or eta<=max_eta):out.append({'id':d.id,'name':d.name,'restaurant_id':d.restaurant_id,'restaurant':d.restaurant.name,'cuisine':d.restaurant.cuisine,'price':d.price,'veg_type':d.veg_type,'jain_friendly':d.jain_friendly,'spice_level':d.spice_level,'allergens':d.allergens or [],'rating':d.rating,'eta_minutes':eta})
 return sorted(out,key=lambda x:(x['eta_minutes'],-x['rating']))[:100]
