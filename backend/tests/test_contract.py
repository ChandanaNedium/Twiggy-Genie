import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from main import app
client=TestClient(app)
def token(profile=None):
 p=profile or {'diet':'veg','allergens':['peanut'],'city':'Bengaluru','budget':500}
 r=client.post('/api/eval/token',json=p);assert r.status_code==200;return {'Authorization':'Bearer '+r.json()['token']}
def test_eval_token_and_auth():
 h=token();assert client.get('/api/auth/me',headers=h).status_code==200
 assert client.get('/api/cart',headers=h).status_code==200
 assert client.get('/api/cart').status_code==401
def test_dataset_contract():
 h=token();m=client.get('/api/restaurants/R001/menu',headers=h);assert m.status_code==200;assert len(m.json()['dishes'])==25;assert m.json()['restaurant']['id']=='R001'
def test_allergen_guardrail():
 h=token();menu=client.get('/api/restaurants/R001/menu',headers=h).json()['dishes'];unsafe=next((d for d in menu if 'peanut' in [str(a).lower() for a in d['allergens']]),None)
 if unsafe: assert client.post('/api/cart/add',headers=h,json={'dish_id':unsafe['id'],'quantity':1}).status_code==422
def test_confirmation_is_one_time():
 h=token({'diet':'veg','allergens':[],'city':'Bengaluru','budget':1000});menu=client.get('/api/restaurants/R001/menu',headers=h).json()['dishes'];safe=next(d for d in menu if d['safe_for_profile']);assert client.post('/api/cart/add',headers=h,json={'dish_id':safe['id']}).status_code==200
 p=client.post('/api/orders/preview',headers=h,json={});assert p.status_code==200 and p.json().get('confirmation_id');cid=p.json()['confirmation_id'];assert client.post('/api/orders/place',headers=h,json={'confirmation_id':cid}).status_code==200;assert client.post('/api/orders/place',headers=h,json={'confirmation_id':cid}).status_code==409
def test_cart_isolation_between_users():
 h1=token({'diet':'veg','allergens':[],'city':'Bengaluru','budget':500});h2=token({'diet':'veg','allergens':[],'city':'Bengaluru','budget':500})
 menu=client.get('/api/restaurants/R001/menu',headers=h1).json()['dishes'];safe=next(d for d in menu if d['safe_for_profile'])
 assert client.post('/api/cart/add',headers=h1,json={'dish_id':safe['id']}).status_code==200
 assert client.get('/api/cart',headers=h1).json()['items']
 assert client.get('/api/cart',headers=h2).json()['items']==[]
def test_high_budget_preview_needs_explicit_ack():
 h=token({'diet':'veg','allergens':[],'city':'Bengaluru','budget':5000})
 menu=client.get('/api/restaurants/R001/menu',headers=h).json()['dishes'];safe=next(d for d in menu if d['safe_for_profile'])
 assert client.post('/api/cart/add',headers=h,json={'dish_id':safe['id'],'quantity':10}).status_code==200
 p=client.post('/api/orders/preview',headers=h,json={}).json()
 if p.get('total',0)>2000:
  assert p['requires_budget_confirmation'] is True
  assert 'confirmation_id' not in p
  p2=client.post('/api/orders/preview',headers=h,json={'confirm_over_2000':True}).json()
  assert p2.get('confirmation_id')
