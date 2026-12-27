import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def auth_headers(profile=None):
    p = profile or {'diet': 'veg', 'allergens': ['peanut'], 'city': 'Bengaluru', 'budget': 500}
    res = client.post('/api/eval/token', json=p)
    assert res.status_code == 200
    return {'Authorization': 'Bearer ' + res.json()['token']}


def test_full_interactive_chat_order_lifecycle():
    h = auth_headers({'diet': 'veg', 'allergens': ['peanut'], 'city': 'Bengaluru', 'budget': 600, 'address': '12 MG Road'})

    # Greeting
    r0 = client.post('/api/chat', headers=h, json={'message': 'hi'})
    assert r0.status_code == 200
    assert 'Bengaluru' in r0.json()['reply']

    # Recommendations
    r1 = client.post('/api/chat', headers=h, json={'message': 'Find something spicy under 350'})
    assert r1.status_code == 200
    items = r1.json()['items']
    assert len(items) > 0
    assert all(x['veg_type'] == 'veg' and 'peanut' not in x['allergens'] for x in items)

    # Add #1
    r2 = client.post('/api/chat', headers=h, json={'message': 'add #1'})
    assert r2.status_code == 200
    assert len(r2.json()['cart']['items']) == 1

    # Make it two
    r3 = client.post('/api/chat', headers=h, json={'message': 'make it two'})
    assert r3.status_code == 200
    assert r3.json()['cart']['items'][0]['quantity'] == 2

    # View cart
    r4 = client.post('/api/chat', headers=h, json={'message': 'show my cart'})
    assert r4.status_code == 200
    assert 'Subtotal' in r4.json()['reply']

    # Preview order
    r5 = client.post('/api/chat', headers=h, json={'message': 'preview my order'})
    assert r5.status_code == 200
    assert r5.json()['needs_confirmation'] is True

    # Confirm order
    r6 = client.post('/api/chat', headers=h, json={'message': 'YES'})
    assert r6.status_code == 200
    assert 'TWG-' in r6.json()['reply']
    assert r6.json()['cart']['items'] == []

    # Track order (must start at PLACED, not immediately DELIVERED)
    r7 = client.post('/api/chat', headers=h, json={'message': 'track my order'})
    assert r7.status_code == 200
    assert 'PLACED' in r7.json()['reply']

    # Cancel order via chat
    r8 = client.post('/api/chat', headers=h, json={'message': 'cancel my order'})
    assert r8.status_code == 200
    assert 'CANCELLED' in r8.json()['reply']


def test_chat_profile_update_and_restaurant_menu():
    h = auth_headers({'diet': 'veg', 'allergens': ['peanut'], 'city': 'Bengaluru', 'budget': 500})

    upd = client.post('/api/chat', headers=h, json={'message': 'change my city to Mumbai and set budget to 750'})
    assert upd.status_code == 200
    assert 'Mumbai' in upd.json()['reply']

    me = client.get('/api/auth/me', headers=h).json()
    assert me['profile']['city'] == 'Mumbai'
    assert me['profile']['budget'] == 750

    rests = client.post('/api/chat', headers=h, json={'message': 'show restaurants'})
    assert rests.status_code == 200
    assert 'Mumbai' in rests.json()['reply']

    menu = client.post('/api/chat', headers=h, json={'message': 'show menu of #1'})
    assert menu.status_code == 200
    assert len(menu.json()['items']) > 0


def test_chat_allergen_refusal_and_alternatives():
    h = auth_headers({'diet': 'nonveg', 'allergens': ['shellfish'], 'city': 'Chennai', 'budget': 500})
    r = client.post('/api/chat', headers=h, json={'message': 'I want prawn curry'})
    assert r.status_code == 200
    data = r.json()
    assert 'cannot recommend' in data['reply'].lower()
    assert len(data['items']) > 0
    assert all('shellfish' not in [a.lower() for a in x['allergens']] for x in data['items'])


def test_chat_sse_stream_endpoint():
    h = auth_headers()
    r = client.get('/api/chat/stream', params={'message': 'Suggest desserts under 150'}, headers=h)
    assert r.status_code == 200
    assert 'data:' in r.text
    assert '"done": true' in r.text


def test_unavailable_item_and_allergen_normalization():
    h = auth_headers({'diet': 'veg', 'allergens': ['peanuts'], 'city': 'Bengaluru', 'budget': 500})
    me = client.get('/api/auth/me', headers=h).json()
    assert me['profile']['allergens'] == ['peanut']

    r1 = client.post('/api/chat', headers=h, json={'message': 'i want rosemilk'})
    assert r1.status_code == 200
    d1 = r1.json()
    assert "couldn't find" in d1['reply'].lower()
    assert len(d1['items']) > 0
    assert all('peanut' not in [a.lower() for a in x['allergens']] for x in d1['items'])

    r2 = client.post('/api/chat', headers=h, json={'message': 'add #1'})
    assert r2.status_code == 200
    assert len(r2.json()['cart']['items']) == 1
