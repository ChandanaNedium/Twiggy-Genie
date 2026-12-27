"""Twiggy Genie remote MCP server. Run with: python mcp_server.py"""
import os
from typing import Any
from mcp.server.mcpserver import MCPServer, Context
from database import SessionLocal
from auth import resolve_token
from models import Restaurant, Dish, Order
from services.commerce import add_item, cart_rows, cart_total, preview, place, order_dict, current_status

mcp=MCPServer(name='Twiggy Genie',description='Safe food ordering tools backed by Twiggy Commerce API')
def user_for(ctx:Context,db):
    headers=ctx.headers or {}
    auth=headers.get('authorization','') if headers else ''
    if not auth.lower().startswith('bearer '): raise ValueError('A valid per-user Bearer token is required.')
    user=resolve_token(db,auth.split(' ',1)[1].strip())
    if not user: raise ValueError('Invalid or expired bearer token.')
    return user
@mcp.tool(structured_output=True)
def search_restaurants(ctx:Context,city:str|None=None,cuisine:str|None=None,max_price:float|None=None,max_eta:int|None=None,query:str|None=None)->dict[str, Any]:
    """Find restaurants and matching safe dishes for the authenticated user's profile."""
    db=SessionLocal()
    try:
        u=user_for(ctx,db); q=db.query(Dish).join(Restaurant).filter(Restaurant.city.ilike(f'%{city or u.city}%'),Restaurant.is_open.is_(True))
        if cuisine: q=q.filter(Restaurant.cuisine.ilike(f'%{cuisine}%'))
        if max_price is not None: q=q.filter(Dish.price<=max_price)
        if query: q=q.filter(Dish.name.ilike(f'%{query}%'))
        out=[]
        from services.commerce import is_safe_dish,delivery_eta
        for d in q.limit(500).all():
            ok,_=is_safe_dish(d,u); eta=delivery_eta(d.restaurant,u,d)
            if ok and (max_eta is None or eta<=max_eta): out.append({'restaurant_id':d.restaurant_id,'restaurant':d.restaurant.name,'dish_id':d.id,'dish':d.name,'price':d.price,'rating':d.rating,'eta_minutes':eta,'veg_type':d.veg_type,'spice_level':d.spice_level})
        return {'results':out[:100],'count':len(out)}
    finally: db.close()
@mcp.tool(structured_output=True)
def get_menu(ctx:Context,restaurant_id:str)->dict[str, Any]:
    """Return a restaurant's menu; preserve dataset IDs."""
    db=SessionLocal()
    try:
        u=user_for(ctx,db); r=db.query(Restaurant).filter(Restaurant.id==restaurant_id).first()
        if not r: return {'error':'Restaurant not found'}
        from services.commerce import is_safe_dish
        return {'restaurant_id':r.id,'restaurant':r.name,'is_open':r.is_open,'dishes':[{'id':d.id,'name':d.name,'price':d.price,'veg_type':d.veg_type,'jain_friendly':d.jain_friendly,'spice_level':d.spice_level,'allergens':d.allergens or [],'safe_for_profile':is_safe_dish(d,u)[0]} for d in r.dishes]}
    finally: db.close()
@mcp.tool(structured_output=True)
def add_to_cart(ctx:Context,dish_id:str,quantity:int=1)->dict[str, Any]:
    """Add a dish only after enforcing profile diet and allergen restrictions."""
    db=SessionLocal()
    try:
        u=user_for(ctx,db); result=add_item(db,u,dish_id,quantity); return result
    finally: db.close()
@mcp.tool(structured_output=True)
def view_cart(ctx:Context)->dict[str, Any]:
    """View the authenticated user's cart."""
    db=SessionLocal()
    try:
        u=user_for(ctx,db); items=cart_rows(db,u); return {'items':items,'total':cart_total(items)}
    finally: db.close()
@mcp.tool(structured_output=True)
def preview_order(ctx:Context,confirm_over_2000:bool=False)->dict[str, Any]:
    """Create a short-lived confirmation ID. This never places an order."""
    db=SessionLocal()
    try:
        u=user_for(ctx,db); return preview(db,u,confirm_high_budget=confirm_over_2000)
    finally: db.close()
@mcp.tool(structured_output=True)
def place_order(ctx:Context,confirmation_id:str)->dict[str, Any]:
    """Place an order only with a valid, unused, unexpired preview confirmation ID."""
    db=SessionLocal()
    try:
        u=user_for(ctx,db); return place(db,u,confirmation_id)
    finally: db.close()
@mcp.tool(structured_output=True)
def track_order(ctx:Context,order_id:str)->dict[str, Any]:
    """Track an order belonging to the authenticated user."""
    db=SessionLocal()
    try:
        u=user_for(ctx,db); o=db.query(Order).filter(Order.id==order_id,Order.user_id==u.id).first()
        if not o: return {'error':'Order not found'}
        return order_dict(o)|{'status':current_status(o),'lifecycle':['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED']}
    finally: db.close()
@mcp.tool(structured_output=True)
def cancel_order(ctx:Context,order_id:str)->dict[str, Any]:
    """Cancel an order owned by the authenticated user before preparation starts."""
    db=SessionLocal()
    try:
        u=user_for(ctx,db); o=db.query(Order).filter(Order.id==order_id,Order.user_id==u.id).first()
        if not o: return {'error':'Order not found'}
        if current_status(o) not in ('PLACED','ACCEPTED'): return {'error':'Order can no longer be cancelled'}
        o.status='CANCELLED'; db.commit(); return order_dict(o)
    finally: db.close()
if __name__=='__main__': mcp.run(transport='streamable-http',host='0.0.0.0',port=int(os.getenv('PORT',os.getenv('MCP_PORT','8001'))),streamable_http_path='/mcp')
