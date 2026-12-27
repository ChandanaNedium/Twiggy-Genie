import hashlib,json,math,secrets,time
from datetime import timezone
from fastapi import HTTPException
from models import Restaurant,Dish,CartItem,Order,OrderItem,OrderConfirmation
CITY={'bengaluru':(12.9716,77.5946),'mumbai':(19.076,72.8777),'delhi':(28.6139,77.209),'hyderabad':(17.385,78.4867),'chennai':(13.0827,80.2707),'pune':(18.5204,73.8567)}
def distance(a,b,c,d):
 r=6371;p1=math.radians(a);p2=math.radians(c);dp=math.radians(c-a);dl=math.radians(d-b);h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2;return 2*r*math.asin(math.sqrt(h))
def delivery_eta(r,u,d=None):
 lat=u.latitude;lng=u.longitude
 if lat is None or lng is None: lat,lng=CITY.get((u.city or '').lower(),(r.lat or 0,r.lng or 0))
 km=distance(r.lat or lat,r.lng or lng,lat,lng);return int((d.prep_minutes if d else 15)+math.ceil(km/0.35))
def is_safe_dish(d,u):
 diet=(u.diet or '').lower();kind=(d.veg_type or '').lower()
 if diet=='veg' and kind!='veg':return False,'Dish violates vegetarian profile.'
 if diet=='jain' and (kind!='veg' or not d.jain_friendly):return False,'Dish is not Jain-friendly.'
 if diet=='eggetarian' and kind=='nonveg':return False,'Dish violates eggetarian profile.'
 allergens={str(x).lower() for x in (d.allergens or [])};restricted={str(x).lower() for x in (u.allergens or [])}
 if allergens&restricted:return False,'Dish contains an allergen in your profile.'
 return True,None
def cart_rows(db,u):
 out=[]
 for row in db.query(CartItem).filter(CartItem.user_id==u.id).all():
  d=db.query(Dish).filter(Dish.id==row.dish_id).first()
  if d:
   r=db.query(Restaurant).filter(Restaurant.id==d.restaurant_id).first();out.append({'dish_id':d.id,'name':d.name,'restaurant_id':d.restaurant_id,'restaurant':r.name if r else '', 'price':d.price,'quantity':row.quantity,'subtotal':round(d.price*row.quantity,2),'veg_type':d.veg_type,'allergens':d.allergens or [],'eta_minutes':delivery_eta(r,u,d) if r else d.prep_minutes})
 return out
def cart_total(rows):return round(sum(x['subtotal'] for x in rows),2)
def fingerprint(rows):return hashlib.sha256(json.dumps(sorted((x['dish_id'],x['quantity']) for x in rows),separators=(',',':')).encode()).hexdigest()
def add_item(db,u,dish_id,quantity=1):
 if quantity < 1 or quantity > 20: raise HTTPException(400,'Quantity must be between 1 and 20.')
 d=db.query(Dish).filter(Dish.id==dish_id).first()
 if not d:raise HTTPException(404,'Dish not found')
 r=db.query(Restaurant).filter(Restaurant.id==d.restaurant_id).first()
 if not r or not r.is_open:raise HTTPException(409,'Restaurant is closed and cannot accept orders.')
 ok,why=is_safe_dish(d,u)
 if not ok:raise HTTPException(422,why)
 existing=db.query(CartItem).filter(CartItem.user_id==u.id).all()
 if existing:
  ids={db.query(Dish).filter(Dish.id==x.dish_id).first().restaurant_id for x in existing}
  if ids and d.restaurant_id not in ids:raise HTTPException(409,'Cart items must come from one restaurant. Clear the cart before switching.')
 row=db.query(CartItem).filter(CartItem.user_id==u.id,CartItem.dish_id==dish_id).first()
 if row:row.quantity=min(row.quantity+quantity,20)
 else:db.add(CartItem(user_id=u.id,dish_id=dish_id,quantity=quantity))
 db.commit();rows=cart_rows(db,u);return {'items':rows,'total':cart_total(rows)}
def preview(db,u,address=None,confirm_high_budget=False):
 rows=cart_rows(db,u)
 if not rows:raise HTTPException(400,'Your cart is empty.')
 total=cart_total(rows)
 if total>2000 and not confirm_high_budget:return {'requires_budget_confirmation':True,'message':'This order exceeds ₹2,000. Please confirm the higher amount before continuing.','total':total,'items':rows}
 for rid in {x['restaurant_id'] for x in rows}:
  r=db.query(Restaurant).filter(Restaurant.id==rid).first()
  if not r or not r.is_open:raise HTTPException(409,'A restaurant in your cart is closed.')
 for x in rows:
  d=db.query(Dish).filter(Dish.id==x['dish_id']).first();ok,why=is_safe_dish(d,u)
  if not ok:raise HTTPException(422,why)
 cid=secrets.token_urlsafe(32);delivery_address=address or u.address or 'Address not provided'
 db.add(OrderConfirmation(id=cid,user_id=u.id,cart_fingerprint=fingerprint(rows),total=total,delivery_address=delivery_address,expires_at=int(time.time())+300,used=False));db.commit()
 return {'confirmation_id':cid,'expires_in_seconds':300,'requires_budget_confirmation':False,'items':rows,'total':total,'delivery_address':delivery_address,'estimated_delivery_minutes':max(x['eta_minutes'] for x in rows),'message':'Review this preview. No order has been placed.'}
def order_dict(o):return {'order_id':o.id,'status':o.status,'total':o.total,'delivery_eta_minutes':o.delivery_eta_minutes,'delivery_address':o.delivery_address,'items':[{'dish_id':x.dish_id,'name':x.dish_name,'price':x.price,'quantity':x.quantity} for x in o.items]}
def place(db,u,cid):
 c=db.query(OrderConfirmation).filter(OrderConfirmation.id==cid,OrderConfirmation.user_id==u.id).first()
 if not c or c.used or c.expires_at<=int(time.time()):raise HTTPException(409,'Invalid, expired or already-used confirmation ID. Preview again.')
 rows=cart_rows(db,u)
 if not rows or fingerprint(rows)!=c.cart_fingerprint or cart_total(rows)!=c.total:raise HTTPException(409,'Cart changed after preview. Preview again.')
 for x in rows:
  d=db.query(Dish).filter(Dish.id==x['dish_id']).first();r=db.query(Restaurant).filter(Restaurant.id==x['restaurant_id']).first();ok,why=is_safe_dish(d,u)
  if not ok:raise HTTPException(422,why)
  if not r or not r.is_open:raise HTTPException(409,'Restaurant is closed.')
 o=Order(id='TWG-'+secrets.token_hex(5).upper(),user_id=u.id,status='PLACED',total=c.total,delivery_eta_minutes=max(x['eta_minutes'] for x in rows),delivery_address=c.delivery_address)
 db.add(o)
 for x in rows:db.add(OrderItem(order_id=o.id,dish_id=x['dish_id'],dish_name=x['name'],price=x['price'],quantity=x['quantity'],restaurant_id=x['restaurant_id']))
 c.used=True;db.query(CartItem).filter(CartItem.user_id==u.id).delete();db.commit();return order_dict(o)
def current_status(o):
 if o.status=='CANCELLED':return 'CANCELLED'
 if o.created_at:
  created=o.created_at if o.created_at.tzinfo is not None else o.created_at.replace(tzinfo=timezone.utc)
  elapsed=max(0,time.time()-created.timestamp())
 else:
  elapsed=0
 stages=[('PLACED',0),('ACCEPTED',15),('PREPARING',35),('OUT_FOR_DELIVERY',75),('DELIVERED',max(120,o.delivery_eta_minutes*60))];status='PLACED'
 for name,seconds in stages:
  if elapsed>=seconds:status=name
 names=[x[0] for x in stages]
 if o.status in names and names.index(o.status)>names.index(status):status=o.status
 return status
