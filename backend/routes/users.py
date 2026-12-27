import time,uuid,secrets
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User,AuthToken
from schemas import EvalTokenRequest,UserSignup,UserLogin,ProfileInput
from auth import hash_password,verify_password,hash_token,get_current_user
router=APIRouter(prefix='/api',tags=['Authentication'])
def token(db,u):
 raw=secrets.token_urlsafe(32);db.add(AuthToken(id=str(uuid.uuid4()),user_id=u.id,token_hash=hash_token(raw),expires_at=int(time.time())+2592000));db.commit();return raw
def details(u):return {'id':u.id,'name':u.name,'email':u.email,'profile':{'address':u.address,'diet':u.diet,'allergens':u.allergens or [],'city':u.city,'budget':u.budget,'latitude':u.latitude,'longitude':u.longitude}}
def new_user(p,name,email=None,password=None):return User(id=str(uuid.uuid4()),name=name,email=email,password_hash=password,address=p.address,diet=p.diet,allergens=p.allergens,city=p.city,budget=p.budget,latitude=p.latitude,longitude=p.longitude)
@router.post('/eval/token')
def eval_token(p:EvalTokenRequest,db:Session=Depends(get_db)):
 u=new_user(p,'Evaluation User');db.add(u);db.commit();db.refresh(u);return {'token':token(db,u)}
@router.post('/auth/signup',status_code=201)
def signup(p:UserSignup,db:Session=Depends(get_db)):
 if db.query(User).filter(User.email==p.email).first():raise HTTPException(409,'Email already registered')
 u=new_user(p,p.name,p.email,hash_password(p.password));db.add(u);db.commit();db.refresh(u);return {'token':token(db,u),'token_type':'bearer','user':details(u)}
@router.post('/auth/login')
def login(p:UserLogin,db:Session=Depends(get_db)):
 u=db.query(User).filter(User.email==p.email.strip().lower()).first()
 if not u or not u.password_hash or not verify_password(p.password,u.password_hash):raise HTTPException(401,'Invalid email or password')
 return {'token':token(db,u),'token_type':'bearer','user':details(u)}
@router.get('/auth/me')
def me(u:User=Depends(get_current_user)):return details(u)
@router.put('/auth/profile')
def update_profile(p:ProfileInput,db:Session=Depends(get_db),u:User=Depends(get_current_user)):
 for k,v in p.model_dump().items():setattr(u,k,v)
 db.commit();db.refresh(u);return details(u)
