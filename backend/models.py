from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, JSON, DateTime, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
class Restaurant(Base):
 __tablename__='restaurants'
 id=Column(String,primary_key=True); name=Column(String,nullable=False); city=Column(String,nullable=False,index=True); cuisine=Column(String); description=Column(Text); lat=Column(Float); lng=Column(Float); rating=Column(Float); open_hours=Column(String); is_open=Column(Boolean,default=True); price_band=Column(Integer)
 dishes=relationship('Dish',back_populates='restaurant')
class Dish(Base):
 __tablename__='dishes'
 id=Column(String,primary_key=True); restaurant_id=Column(String,ForeignKey('restaurants.id'),index=True); name=Column(String,nullable=False); veg_type=Column(String); jain_friendly=Column(Boolean,default=False); spice_level=Column(Integer); allergens=Column(JSON,default=list); price=Column(Float); prep_minutes=Column(Integer); rating=Column(Float)
 restaurant=relationship('Restaurant',back_populates='dishes')
class User(Base):
 __tablename__='users'
 id=Column(String,primary_key=True); name=Column(String,nullable=False); email=Column(String,unique=True,nullable=True,index=True); password_hash=Column(String); address=Column(String); diet=Column(String,nullable=False); allergens=Column(JSON,default=list); city=Column(String,nullable=False); budget=Column(Integer,default=500); latitude=Column(Float); longitude=Column(Float); created_at=Column(DateTime,server_default=func.now())
class AuthToken(Base):
 __tablename__='auth_tokens'
 id=Column(String,primary_key=True); user_id=Column(String,ForeignKey('users.id'),nullable=False,index=True); token_hash=Column(String,unique=True,nullable=False,index=True); expires_at=Column(Integer,nullable=False); user=relationship('User')
class CartItem(Base):
 __tablename__='cart_items'
 id=Column(Integer,primary_key=True,autoincrement=True); user_id=Column(String,ForeignKey('users.id'),nullable=False,index=True); dish_id=Column(String,ForeignKey('dishes.id'),nullable=False); quantity=Column(Integer,nullable=False,default=1)
 __table_args__=(UniqueConstraint('user_id','dish_id',name='uq_cart_user_dish'),)
 dish=relationship('Dish')
class Order(Base):
 __tablename__='orders'
 id=Column(String,primary_key=True); user_id=Column(String,ForeignKey('users.id'),nullable=False,index=True); status=Column(String,nullable=False,default='PLACED'); total=Column(Float,nullable=False); delivery_eta_minutes=Column(Integer,nullable=False); delivery_address=Column(String); created_at=Column(DateTime,server_default=func.now()); items=relationship('OrderItem',back_populates='order',cascade='all, delete-orphan')
class OrderItem(Base):
 __tablename__='order_items'
 id=Column(Integer,primary_key=True,autoincrement=True); order_id=Column(String,ForeignKey('orders.id'),nullable=False); dish_id=Column(String,nullable=False); dish_name=Column(String,nullable=False); price=Column(Float,nullable=False); quantity=Column(Integer,nullable=False); restaurant_id=Column(String,nullable=False); order=relationship('Order',back_populates='items')
class OrderConfirmation(Base):
 __tablename__='order_confirmations'
 id=Column(String,primary_key=True); user_id=Column(String,ForeignKey('users.id'),nullable=False,index=True); cart_fingerprint=Column(String,nullable=False); total=Column(Float,nullable=False); delivery_address=Column(String); expires_at=Column(Integer,nullable=False); used=Column(Boolean,default=False)
