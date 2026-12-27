import hashlib,secrets,time
from fastapi import Depends,HTTPException
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from database import get_db
from models import User,AuthToken
security=HTTPBearer(auto_error=False); ITERATIONS=310000
def hash_password(password):
 salt=secrets.token_bytes(16); h=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,ITERATIONS); return f'pbkdf2_sha256${ITERATIONS}${salt.hex()}${h.hex()}'
def verify_password(password,stored):
 try:
  algo,it,salt,expected=stored.split('$'); actual=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),int(it)).hex(); return algo=='pbkdf2_sha256' and secrets.compare_digest(actual,expected)
 except (ValueError,TypeError,AttributeError): return False
def hash_token(token): return hashlib.sha256(token.encode()).hexdigest()
def resolve_token(db,token):
 record=db.query(AuthToken).filter(AuthToken.token_hash==hash_token(token)).first()
 if not record or record.expires_at<=int(time.time()): return None
 return db.query(User).filter(User.id==record.user_id).first()
def get_current_user(credentials:HTTPAuthorizationCredentials=Depends(security),db:Session=Depends(get_db)):
 if not credentials: raise HTTPException(401,'Missing bearer token')
 user=resolve_token(db,credentials.credentials)
 if not user: raise HTTPException(401,'Invalid or expired token')
 return user
