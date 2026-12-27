import re
from models import Dish, Restaurant, CartItem, Order
from services.commerce import (
    is_safe_dish,
    delivery_eta,
    add_item,
    cart_rows,
    cart_total,
    preview,
    place,
    current_status,
)

SESSIONS = {}

SUPPORTED_CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']

CUISINE_KEYWORDS = {
    'south indian': 'South Indian',
    'north indian': 'North Indian',
    'chinese': 'Chinese',
    'biryani': 'Biryani',
    'street food': 'Street Food',
    'chaat': 'Street Food',
    'healthy': 'Healthy',
    'salad': 'Healthy',
    'light': 'Healthy',
    'dessert': 'Desserts',
    'desserts': 'Desserts',
    'sweet': 'Desserts',
    'sweets': 'Desserts',
    'seafood': 'Seafood',
    'breakfast': 'South Indian',
    'tiffin': 'South Indian',
}

ALLERGEN_ALIASES = {
    'peanut': 'peanut',
    'peanuts': 'peanut',
    'dairy': 'dairy',
    'milk': 'dairy',
    'lactose': 'dairy',
    'egg': 'egg',
    'eggs': 'egg',
    'shellfish': 'shellfish',
    'prawn': 'shellfish',
    'prawns': 'shellfish',
    'shrimp': 'shellfish',
    'crab': 'shellfish',
    'soy': 'soy',
    'soya': 'soy',
    'gluten': 'gluten',
    'wheat': 'gluten',
    'tree_nut': 'tree_nut',
    'tree nut': 'tree_nut',
    'tree nuts': 'tree_nut',
    'nuts': 'tree_nut',
    'nut': 'tree_nut',
}

NUMBER_WORDS = {
    'one': 1,
    'two': 2,
    'three': 3,
    'four': 4,
    'five': 5,
    'six': 6,
    'seven': 7,
    'eight': 8,
    'nine': 9,
    'ten': 10,
    'twelve': 12,
}

ORDINAL_MAP = {
    'first': 0,
    '1st': 0,
    'second': 1,
    '2nd': 1,
    'third': 2,
    '3rd': 2,
    'fourth': 3,
    '4th': 3,
    'fifth': 4,
    '5th': 4,
}

FOOD_KEYWORDS = [
    'biryani', 'prawn', 'shrimp', 'crab', 'fish', 'chicken', 'mutton', 'paneer',
    'dosa', 'idli', 'vada', 'upma', 'paratha', 'chole', 'bhature', 'dal', 'rice',
    'noodles', 'manchurian', 'fried rice', 'brownie', 'gulab jamun', 'jamun',
    'rasmalai', 'custard', 'chikki', 'salad', 'khichdi', 'chaat', 'pani puri',
    'bhel', 'pav bhaji', 'vada pav', 'dabeli', 'kathi roll', 'thali', 'rogan',
    'butter chicken', 'chettinad', 'kung pao', 'schezwan', 'curry',
]

SPELLING_FIXES = {
    'biriyani': 'biryani',
    'briyani': 'biryani',
    'dosai': 'dosa',
    'chhole': 'chole',
    'gulabjamun': 'gulab jamun',
    'panipuri': 'pani puri',
    'pavbhaji': 'pav bhaji',
    'vadapav': 'vada pav',
    'alooparatha': 'aloo paratha',
    'friedrice': 'fried rice',
    'masaladosa': 'masala dosa',
    'rosemilk': 'rose milk',
}

CATEGORY_AFFINITY = {
    'rosemilk': 'Desserts',
    'rose milk': 'Desserts',
    'milkshake': 'Desserts',
    'shake': 'Desserts',
    'lassi': 'Desserts',
    'falooda': 'Desserts',
    'ice cream': 'Desserts',
    'icecream': 'Desserts',
    'kulfi': 'Desserts',
    'cake': 'Desserts',
    'pastry': 'Desserts',
    'halwa': 'Desserts',
    'kheer': 'Desserts',
    'payasam': 'Desserts',
    'mithai': 'Desserts',
    'drink': 'Desserts',
    'drinks': 'Desserts',
    'beverage': 'Desserts',
    'beverages': 'Desserts',
    'juice': 'Desserts',
    'coffee': 'Desserts',
    'tea': 'Desserts',
    'chai': 'Desserts',
    'chocolate': 'Desserts',
    'pizza': 'Street Food',
    'burger': 'Street Food',
    'sandwich': 'Street Food',
    'wrap': 'Street Food',
    'roll': 'Street Food',
    'samosa': 'Street Food',
    'fries': 'Street Food',
    'momos': 'Chinese',
    'momo': 'Chinese',
    'soup': 'Chinese',
    'pasta': 'Chinese',
    'roti': 'North Indian',
    'naan': 'North Indian',
    'chapati': 'North Indian',
    'kulcha': 'North Indian',
    'sabzi': 'North Indian',
    'idly': 'South Indian',
    'uttapam': 'South Indian',
    'appam': 'South Indian',
    'pongal': 'South Indian',
    'keto': 'Healthy',
    'protein': 'Healthy',
    'oats': 'Healthy',
}

VAGUE_PHRASES = {
    'something nice', 'nice', 'anything', 'something', 'good',
    'surprise me', 'idk', 'whatever', 'any food', 'something good', 'nice food',
}

NON_ACTION_WORDS = {
    'add', 'order', 'get', 'buy', 'want', 'put', 'please', 'pls', 'give', 'me',
    'the', 'a', 'an', 'some', 'from', 'to', 'my', 'cart', 'in', 'of', 'for',
    'office', 'home', 'dinner', 'lunch', 'breakfast', 'snack', 'remove',
    'delete', 'take', 'out', 'portion', 'portions', 'plate', 'plates',
    'piece', 'pieces', 'item', 'items', 'qty', 'quantity', 'with', 'without',
    'only', 'can', 'you', 'i', 'would', 'like', 'have', 'need', 'craving',
    'looking', 'do', 'there', 'is', 'any', 'serve', 'available',
}


def _dish_item(d, eta):
    return {
        'id': d.id,
        'name': d.name,
        'restaurant': d.restaurant.name,
        'restaurant_id': d.restaurant_id,
        'cuisine': d.restaurant.cuisine,
        'price': d.price,
        'spice_level': d.spice_level,
        'rating': d.rating,
        'eta_minutes': eta,
        'veg_type': d.veg_type,
        'jain_friendly': d.jain_friendly,
        'allergens': d.allergens or [],
    }


def _is_safe_for_query(dish, user, extra_allergens=None, extra_diet=None):
    ok, reason = is_safe_dish(dish, user)
    if not ok:
        return False, reason
    dish_allergens = {str(a).lower() for a in (dish.allergens or [])}
    if extra_allergens:
        overlap = dish_allergens & set(extra_allergens)
        if overlap:
            names = ', '.join(sorted(overlap))
            return False, f'Dish contains {names}, which you asked to avoid.'
    if extra_diet == 'jain' and (dish.veg_type != 'veg' or not dish.jain_friendly):
        return False, 'Dish is not Jain-friendly.'
    if extra_diet == 'veg' and dish.veg_type != 'veg':
        return False, 'Dish is not vegetarian.'
    return True, None


def _extract_extra_allergens(low):
    found = set()
    for alias, norm in ALLERGEN_ALIASES.items():
        patterns = [
            rf'\b(?:no|without|avoid|free of|allergic to|allergy to)\s+{re.escape(alias)}\b',
            rf'\b{re.escape(alias)}[-\s]+free\b',
        ]
        if any(re.search(p, low) for p in patterns):
            found.add(norm)
    return found


def _extract_quantity(low):
    m = re.search(
        r'\b(\d+)\s*(?:pieces?|plates?|portions?|items?|orders?|servings?|biryanis?|dosas?|idlis?|rolls?|parathas?|bowls?|salads?)?\b',
        low,
    )
    if m:
        prefix = low[max(0, m.start() - 18):m.start()]
        suffix = low[m.end():m.end() + 14]
        if not re.search(r'(?:under|below|less than|within|budget|above|over|₹|rs\.?|#)\s*$', prefix) and not re.match(r'\s*(?:min|mins|minutes|₹|rs|rupees|st|nd|rd|th|/5)\b', suffix):
            val = int(m.group(1))
            if 1 <= val <= 100:
                return val, True
    for word, val in NUMBER_WORDS.items():
        if re.search(rf'\b(?:for\s+{word}|{word}\s+(?:of|plates?|portions?|pieces?|orders?))\b', low):
            return val, True
    return 1, False


def _extract_ordinal(low):
    for word, idx in ORDINAL_MAP.items():
        if re.search(rf'\b{re.escape(word)}\b', low):
            return idx
    m = re.search(r'(?:#|option\s+|number\s+)(\d+)\b', low)
    if m:
        idx = int(m.group(1)) - 1
        if idx >= 0:
            return idx
    return None


def _clean_dish_phrase(low):
    cleaned = re.sub(r'\bD\d{1,4}\b', ' ', low, flags=re.I)
    cleaned = re.sub(r'\b\d+\b', ' ', cleaned)
    tokens = [t.strip(" .,!?\"'()") for t in cleaned.split()]
    kept = []
    for tok in tokens:
        if not tok or tok in NON_ACTION_WORDS:
            continue
        if tok.endswith('s') and len(tok) > 4 and tok not in ('noodles', 'sweets', 'sprouts', 'oats'):
            if tok.endswith('ies'):
                tok = tok[:-3] + 'y'
            else:
                tok = tok[:-1]
        kept.append(tok)
    return ' '.join(kept).strip()


def _find_city_in_text(low):
    for c in SUPPORTED_CITIES:
        if c.lower() in low:
            return c
    return None


def _find_restaurant_mention(db, low, city):
    restaurants = db.query(Restaurant).filter(Restaurant.city.ilike(f'%{city}%')).all()
    for r in sorted(restaurants, key=lambda x: len(x.name), reverse=True):
        if r.name.lower() in low:
            return r, None
    m = re.search(r'\bfrom\s+([a-z0-9\s]+?)(?:,|\.|!|\?|$|\b(?:whatever|please|and|to|for)\b)', low)
    if m:
        named = m.group(1).strip()
        if named and named not in ('my cart', 'the cart', 'cart'):
            for r in restaurants:
                if named in r.name.lower():
                    return r, None
            return None, named.title()
    return None, None


def _normalize_spelling(low):
    out = low
    for wrong, right in SPELLING_FIXES.items():
        out = re.sub(rf'\b{re.escape(wrong)}\b', right, out)
    return out


def _find_matching_dishes(db, text, low, city, only_open=True):
    id_match = re.search(r'\bD\d{1,4}\b', text, re.I)
    if id_match:
        normalized_id = f'D{int(id_match.group(0)[1:]):04d}'
        d = db.query(Dish).filter(Dish.id == normalized_id).first()
        return ([d] if d else []), normalized_id

    phrase = _clean_dish_phrase(_normalize_spelling(low))
    if not phrase:
        return [], ''

    q = db.query(Dish).join(Restaurant).filter(Restaurant.city.ilike(f'%{city}%'))
    if only_open:
        q = q.filter(Restaurant.is_open.is_(True))

    exact = q.filter(Dish.name.ilike(phrase)).all()
    if exact:
        return exact, phrase

    contains = q.filter(Dish.name.ilike(f'%{phrase}%')).all()
    if contains:
        return contains, phrase

    words = [w for w in phrase.split() if len(w) >= 3]
    if words:
        all_city_dishes = q.all()
        scored = []
        for d in all_city_dishes:
            name_low = d.name.lower()
            hits = sum(1 for w in words if w in name_low)
            if hits == len(words):
                scored.append((hits, d.rating or 0, d))
        if scored:
            scored.sort(key=lambda x: (-x[0], -x[1]))
            return [x[2] for x in scored], phrase
    return [], phrase


def _recommend_dishes(
    db,
    user,
    *,
    city=None,
    cuisine=None,
    keyword=None,
    max_price=None,
    max_eta=None,
    spicy=False,
    mild=False,
    restaurant_id=None,
    extra_allergens=None,
    extra_diet=None,
    offset=0,
    limit=5,
):
    target_city = city or user.city
    q = (
        db.query(Dish)
        .join(Restaurant)
        .filter(
            Restaurant.city.ilike(f'%{target_city}%'),
            Restaurant.is_open.is_(True),
        )
    )
    if restaurant_id:
        q = q.filter(Dish.restaurant_id == restaurant_id)
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f'%{cuisine}%'))
    if max_price is not None:
        q = q.filter(Dish.price <= max_price)
    if keyword:
        q = q.filter(Dish.name.ilike(f'%{keyword}%'))
    if spicy:
        q = q.filter(Dish.spice_level >= 4)
    if mild:
        q = q.filter(Dish.spice_level <= 2)

    candidates = []
    for d in q.limit(600).all():
        ok, _ = _is_safe_for_query(d, user, extra_allergens, extra_diet)
        if not ok:
            continue
        eta = delivery_eta(d.restaurant, user, d)
        if max_eta is not None and eta > max_eta:
            continue
        candidates.append(_dish_item(d, eta))

    candidates.sort(key=lambda x: (x['eta_minutes'], -x['rating'], x['price']))
    return candidates[offset:offset + limit], len(candidates)


def _format_dish_listing(items):
    return '\n'.join(
        f"{i + 1}. **{x['name']}** — {x['restaurant']} ({x['cuisine']}) · ₹{x['price']:.0f} · {x['eta_minutes']} min · ★ {x['rating']} · Spice {x['spice_level']}/5"
        for i, x in enumerate(items)
    )


def _format_cart_reply(rows, total):
    lines = '\n'.join(
        f"- **{x['name']}** × {x['quantity']} — ₹{x['subtotal']:.0f} ({x['restaurant']})"
        for x in rows
    )
    return (
        f'**Your cart**\n\n{lines}\n\n'
        f'**Subtotal:** ₹{total:.0f}\n\n'
        'Would you like to **preview your order** or add more dishes?'
    )


def handle_chat(db, user, message):
    state = SESSIONS.setdefault(
        user.id,
        {
            'pending': None,
            'pending_action': None,
            'last_dish': None,
            'last_order': None,
            'budget_ack': False,
            'last_suggestions': [],
            'last_restaurants': [],
            'last_query': None,
        },
    )

    text = message.strip()
    low = text.lower()
    trace = []

    def out(reply, items=None, confirm=False, quick_replies=None):
        rows = cart_rows(db, user)
        return {
            'reply': reply,
            'items': items or [],
            'cart': {'items': rows, 'total': cart_total(rows)},
            'tool_trace': trace,
            'needs_confirmation': confirm,
            'quick_replies': quick_replies or [],
        }

    if not text:
        return out(
            'Please type what you feel like eating! I can recommend safe dishes, manage your cart, update your profile, or track orders.',
            quick_replies=['Suggest dinner for me', 'Show restaurants', 'Show my cart'],
        )

    # --------------------------------------------------
    # 1. HANDLE PENDING CONFIRMATIONS / ACTIONS
    # --------------------------------------------------
    yes_phrases = {'yes', 'yes please', 'confirm', 'confirm order', 'place it', 'go ahead', 'proceed', 'sure', 'ok', 'okay', 'do it', 'yes confirm'}
    no_phrases = {'no', 'no thanks', 'not now', 'cancel', 'cancel order', 'nevermind', 'stop'}

    if state['pending']:
        if low in no_phrases:
            state['pending'] = None
            state['budget_ack'] = False
            return out(
                'Order cancelled — nothing was placed and your cart is unchanged.',
                quick_replies=['Show my cart', 'Find more food'],
            )
        if low in yes_phrases or 'place the order' in low:
            try:
                order = place(db, user, state['pending'])
                state['pending'] = None
                state['last_order'] = order['order_id']
                trace.append({'tool': 'place_order', 'status': 'success', 'detail': order['order_id']})
                return out(
                    f"Order **{order['order_id']}** placed successfully!\n\n"
                    f"- **Status:** {order['status']}\n"
                    f"- **Total:** ₹{order['total']:.0f}\n"
                    f"- **Estimated delivery:** {order['delivery_eta_minutes']} minutes\n"
                    f"- **Address:** {order['delivery_address']}",
                    quick_replies=['Track my order', 'Show my orders', 'Find more food'],
                )
            except Exception as exc:
                state['pending'] = None
                return out(f"I couldn't place the order: {exc}")

    pa = state.get('pending_action')
    if pa:
        if low in no_phrases:
            state['pending_action'] = None
            return out('Okay, cancelled that action. What would you like to do next?')

        if pa['type'] == 'high_budget_preview' and (
            'confirm' in low or low in yes_phrases
        ):
            state['pending_action'] = None
            state['budget_ack'] = True
            try:
                p = preview(db, user, confirm_high_budget=True)
                state['pending'] = p.get('confirmation_id')
                trace.append({'tool': 'preview_order', 'status': 'success', 'detail': 'High-budget order previewed'})
                return out(
                    f"**Order Preview (Over ₹2,000 Confirmed)**\n\n"
                    f"- **Total:** ₹{p['total']:.0f}\n"
                    f"- **Delivery address:** {p['delivery_address']}\n"
                    f"- **ETA:** {p['estimated_delivery_minutes']} minutes\n\n"
                    'Reply **YES** to place your order. Nothing has been ordered yet.',
                    p.get('items'),
                    True,
                    quick_replies=['YES', 'Cancel'],
                )
            except Exception as exc:
                return out(f"I couldn't prepare the order preview: {exc}")

        if pa['type'] == 'high_budget_add' and ('confirm' in low or low in yes_phrases):
            state['pending_action'] = None
            state['budget_ack'] = True
            try:
                cart = add_item(db, user, pa['dish_id'], pa['qty'])
                state['last_dish'] = pa['dish_id']
                trace.append({'tool': 'add_to_cart', 'status': 'success', 'detail': f"{pa['dish_name']} × {pa['qty']}"})
                return out(
                    f"Added **{pa['dish_name']} × {pa['qty']}** to your cart (subtotal ₹{cart['total']:.0f}).\n\nWould you like to preview your order now?",
                    cart.get('items'),
                    quick_replies=['Preview my order', 'Show my cart'],
                )
            except Exception as exc:
                return out(f"I couldn't add that dish: {exc}")

        if pa['type'] == 'switch_restaurant' and (low in yes_phrases or 'clear' in low or 'switch' in low):
            state['pending_action'] = None
            db.query(CartItem).filter(CartItem.user_id == user.id).delete()
            db.commit()
            try:
                cart = add_item(db, user, pa['dish_id'], pa['qty'])
                state['last_dish'] = pa['dish_id']
                trace.append({'tool': 'add_to_cart', 'status': 'success', 'detail': f"Switched restaurant; added {pa['dish_name']}"})
                return out(
                    f"Cleared your previous cart and added **{pa['dish_name']} × {pa['qty']}** from **{pa['restaurant']}**.",
                    cart.get('items'),
                    quick_replies=['Show my cart', 'Preview my order'],
                )
            except Exception as exc:
                return out(f"I couldn't add that dish: {exc}")

        if pa['type'] == 'disambiguate_dish':
            idx = _extract_ordinal(low)
            if idx is None and low.isdigit():
                idx = int(low) - 1
            chosen = None
            if idx is not None and 0 <= idx < len(pa['options']):
                chosen = pa['options'][idx]
            else:
                for opt in pa['options']:
                    if opt['restaurant'].lower() in low:
                        chosen = opt
                        break
            if chosen:
                state['pending_action'] = None
                try:
                    cart = add_item(db, user, chosen['id'], pa['qty'])
                    state['last_dish'] = chosen['id']
                    trace.append({'tool': 'add_to_cart', 'status': 'success', 'detail': f"{chosen['name']} × {pa['qty']}"})
                    return out(
                        f"Added **{chosen['name']} × {pa['qty']}** from **{chosen['restaurant']}** to your cart.",
                        cart.get('items'),
                        quick_replies=['Show my cart', 'Preview my order'],
                    )
                except Exception as exc:
                    return out(f"I couldn't add that dish: {exc}")

    # --------------------------------------------------
    # 2. GREETINGS, THANKS, AND HELP
    # --------------------------------------------------
    if re.fullmatch(r'(hi|hello|hey|hii+|yo|hola|namaste|good morning|good afternoon|good evening)[!.\s]*', low):
        allergen_txt = ', '.join(user.allergens or []) or 'none'
        return out(
            f'Hello **{user.name}**! Welcome to Twiggy Genie.\n\n'
            f'Active profile: **{user.city}** · **{user.diet}** · allergens: **{allergen_txt}** · budget **₹{user.budget}**.\n\n'
            'Ask me anything — I can find safe dishes, browse restaurant menus, manage your cart, update your profile, or place & track orders. What are you craving?',
            quick_replies=[
                'Suggest something spicy under ₹300',
                'Show top restaurants',
                'Show my profile',
            ],
        )

    if re.fullmatch(r'(thanks|thank you|thx|ty|awesome|great|nice|cool|perfect)[!.\s]*', low):
        return out(
            "You're welcome! Let me know if you'd like more recommendations, want to check your cart, or are ready to preview your order.",
            quick_replies=['Show my cart', 'Preview my order', 'Find more food'],
        )

    if any(x in low for x in ['what can you do', 'your features', 'how can you help', 'what are your features']) or low in ('help', 'commands'):
        return out(
            "**Here is everything I can do for you:**\n\n"
            "- **Discover food:** *\"Find spicy veg food under ₹300\"*, *\"Desserts under ₹150\"*, *\"Show Chinese food\"*\n"
            "- **Browse restaurants & menus:** *\"Show restaurants in Bengaluru\"*, *\"Menu of Dosa Express 2\"*\n"
            "- **Manage your cart:** *\"Add Masala Dosa\"*, *\"Add #1\"*, *\"Make it two\"*, *\"Remove Masala Dosa\"*, *\"Clear cart\"*\n"
            "- **Orders:** *\"Preview my order\"*, *\"Track my order\"*, *\"My order history\"*, *\"Cancel my order\"*\n"
            "- **Food profile:** *\"Show my profile\"*, *\"Change city to Mumbai\"*, *\"Set budget to 800\"*, *\"Add dairy allergy\"*\n\n"
            'What would you like to do?',
            quick_replies=['Show restaurants', 'Suggest dinner', 'Show my cart'],
        )

    # --------------------------------------------------
    # 3. PROFILE INSPECTION & UPDATES
    # --------------------------------------------------
    if any(x in low for x in ['show my profile', 'my profile', 'my food profile', 'my preferences', 'what is my diet', 'what are my allergies']):
        return out(
            '**Your current food profile**\n\n'
            f"- **City:** {user.city}\n"
            f"- **Diet:** {user.diet}\n"
            f"- **Allergens:** {', '.join(user.allergens or []) or 'None'}\n"
            f"- **Default budget:** ₹{user.budget}\n"
            f"- **Address:** {user.address or 'Not set'}\n\n"
            'You can ask me to update any of these anytime (e.g., *"Change my city to Mumbai"* or *"Set budget to 800"*).',
            quick_replies=['Suggest food for my profile', 'Show restaurants'],
        )

    if any(v in low for v in ['change', 'set', 'update', 'switch', 'save']):
        updated_fields = []
        if 'city' in low:
            new_city = _find_city_in_text(low)
            if new_city:
                user.city = new_city
                updated_fields.append(f'City → **{new_city}**')
            else:
                return out(f"Which city would you like? Supported cities are: {', '.join(SUPPORTED_CITIES)}.")
        if 'diet' in low:
            for d_val in ('jain', 'eggetarian', 'nonveg', 'veg'):
                if re.search(rf'\b{d_val}\b', low) or (d_val == 'veg' and 'vegetarian' in low) or (d_val == 'nonveg' and 'non-veg' in low):
                    user.diet = d_val
                    updated_fields.append(f'Diet → **{d_val}**')
                    break
        if 'budget' in low:
            bm = re.search(r'(\d+)', low)
            if bm and 1 <= int(bm.group(1)) <= 100000:
                user.budget = int(bm.group(1))
                updated_fields.append(f'Budget → **₹{user.budget}**')
        if 'address' in low:
            am = re.search(r'address\s+(?:to|as)\s+(.+)$', text, re.I)
            if am:
                user.address = am.group(1).strip()
                updated_fields.append(f'Address → **{user.address}**')
        if 'allerg' in low:
            cur = set(user.allergens or [])
            if 'clear' in low or 'none' in low:
                cur = set()
                updated_fields.append('Allergens → **None**')
            else:
                for alias, norm in ALLERGEN_ALIASES.items():
                    if re.search(rf'\b{re.escape(alias)}\b', low):
                        if 'remove' in low or 'delete' in low:
                            cur.discard(norm)
                        else:
                            cur.add(norm)
                updated_fields.append(f"Allergens → **{', '.join(sorted(cur)) or 'None'}**")
            user.allergens = sorted(cur)

        if updated_fields:
            db.commit()
            db.refresh(user)
            trace.append({'tool': 'update_profile', 'status': 'success', 'detail': ', '.join(updated_fields)})
            return out(
                'Updated your food profile:\n\n' + '\n'.join(f'- {f}' for f in updated_fields),
                quick_replies=['Suggest food now', 'Show restaurants'],
            )

    # --------------------------------------------------
    # 4. BUDGET ACKNOWLEDGEMENT
    # --------------------------------------------------
    if 'confirm the amount' in low or 'i confirm amount' in low or 'confirm amount' in low:
        state['budget_ack'] = True
        try:
            p = preview(db, user, confirm_high_budget=True)
            state['pending'] = p.get('confirmation_id')
            trace.append({'tool': 'preview_order', 'status': 'success', 'detail': 'Confirmed high budget'})
            return out(
                'The higher amount is confirmed.\n\n'
                f"- **Final total:** ₹{p['total']:.0f}\n"
                f"- **ETA:** {p['estimated_delivery_minutes']} minutes\n\n"
                'Reply **YES** to place the order. Nothing has been ordered yet.',
                p.get('items'),
                True,
                quick_replies=['YES', 'Cancel'],
            )
        except Exception as exc:
            return out(f"I couldn't prepare the order preview: {exc}")

    # --------------------------------------------------
    # 5. ORDER HISTORY, TRACKING, CANCELLATION & SIMULATION
    # --------------------------------------------------
    oid_match = re.search(r'\bTWG-[A-Z0-9]+\b', text, re.I)
    explicit_oid = oid_match.group(0).upper() if oid_match else None

    if any(x in low for x in ['my orders', 'order history', 'past orders', 'show orders', 'all orders']):
        orders = db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).limit(8).all()
        if not orders:
            return out("You haven't placed any orders yet.", quick_replies=['Suggest dinner', 'Show my cart'])
        lines = '\n'.join(
            f"- **{o.id}** · {current_status(o)} · ₹{o.total:.0f} · {len(o.items)} item(s)"
            for o in orders
        )
        state['last_order'] = orders[0].id
        trace.append({'tool': 'list_orders', 'status': 'success', 'detail': f'{len(orders)} orders'})
        return out(f'**Your recent orders**\n\n{lines}', quick_replies=['Track my order'])

    if any(x in low for x in ['simulate order', 'advance order', 'next stage', 'update order status']):
        target_id = explicit_oid or state.get('last_order')
        order = (
            db.query(Order).filter(Order.id == target_id, Order.user_id == user.id).first()
            if target_id
            else db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).first()
        )
        if not order:
            return out("You don't have an order to update yet.")
        stages = ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED']
        now = current_status(order)
        if now == 'CANCELLED':
            return out(f'Order **{order.id}** is already **CANCELLED**.')
        idx = stages.index(now) if now in stages else 0
        order.status = stages[min(idx + 1, 4)]
        db.commit()
        trace.append({'tool': 'simulate_order', 'status': 'success', 'detail': f'{order.id} -> {order.status}'})
        return out(f'Order **{order.id}** advanced to **{order.status}**.')

    if 'cancel' in low and ('order' in low or explicit_oid) and not state['pending']:
        target_id = explicit_oid or state.get('last_order')
        order = (
            db.query(Order).filter(Order.id == target_id, Order.user_id == user.id).first()
            if target_id
            else db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).first()
        )
        if not order:
            return out("You don't have an order to cancel.")
        st = current_status(order)
        if st not in ('PLACED', 'ACCEPTED'):
            return out(f'Order **{order.id}** is currently **{st}** and can no longer be cancelled.')
        order.status = 'CANCELLED'
        db.commit()
        trace.append({'tool': 'cancel_order', 'status': 'success', 'detail': order.id})
        return out(f'Order **{order.id}** has been **CANCELLED**.')

    if any(x in low for x in ['track order', 'track my order', 'where is my order', 'order status', 'track it']) or (explicit_oid and 'track' in low):
        oid = explicit_oid or state.get('last_order')
        order = (
            db.query(Order).filter(Order.id == oid, Order.user_id == user.id).first()
            if oid
            else db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).first()
        )
        if not order:
            return out("You don't have an order to track yet.", quick_replies=['Suggest food', 'Show my cart'])
        state['last_order'] = order.id
        st = current_status(order)
        trace.append({'tool': 'track_order', 'status': 'success', 'detail': order.id})
        q_replies = ['My orders', 'Find more food']
        if st in ('PLACED', 'ACCEPTED'):
            q_replies.insert(0, 'Cancel my order')
        return out(
            f'**Order tracking — {order.id}**\n\n'
            f'- **Status:** {st}\n'
            f'- **Total:** ₹{order.total:.0f}\n'
            f'- **Estimated delivery:** {order.delivery_eta_minutes} minutes\n'
            f"- **Address:** {order.delivery_address or 'Not specified'}",
            quick_replies=q_replies,
        )

    # --------------------------------------------------
    # 6. PREVIEW / CHECKOUT ORDER
    # --------------------------------------------------
    if (low in ('add it', 'add that', 'yes add', 'order that') or (low == 'order it' and not cart_rows(db, user))) and state.get('last_suggestions'):
        selected = db.query(Dish).filter(Dish.id == state['last_suggestions'][0]).first()
        if selected:
            try:
                cart = add_item(db, user, selected.id, 1)
                state['last_dish'] = selected.id
                trace.append({'tool': 'add_to_cart', 'status': 'success', 'detail': f'{selected.name} × 1'})
                return out(
                    f'Added **{selected.name}** from **{selected.restaurant.name}** to your cart.',
                    cart.get('items'),
                    quick_replies=['Show my cart', 'Preview my order'],
                )
            except Exception as exc:
                err_msg = str(getattr(exc, 'detail', exc))
                return out(f"I couldn't add that dish: {err_msg}")

    if any(x in low for x in ['preview', 'checkout', 'place order', 'place my order', 'order it', 'proceed to payment', 'ready to order', 'buy now']):
        try:
            p = preview(db, user, confirm_high_budget=state.get('budget_ack', False))
            trace.append({'tool': 'preview_order', 'status': 'success', 'detail': 'Checked safety, restaurant status and total'})
            if p.get('requires_budget_confirmation'):
                state['pending_action'] = {'type': 'high_budget_preview'}
                return out(
                    f"{p['message']} Total: **₹{p['total']:.0f}**.\n\n"
                    'Reply **I confirm the amount** if you want to continue.',
                    p.get('items'),
                    True,
                    quick_replies=['I confirm the amount', 'Cancel'],
                )
            state['pending'] = p['confirmation_id']
            state['budget_ack'] = False
            item_lines = '\n'.join(f"- {x['name']} × {x['quantity']} — ₹{x['subtotal']:.0f}" for x in p.get('items', []))
            return out(
                f"**Order Preview**\n\n{item_lines}\n\n"
                f"- **Total:** ₹{p['total']:.0f}\n"
                f"- **Estimated delivery:** {p['estimated_delivery_minutes']} minutes\n"
                f"- **Delivery address:** {p['delivery_address']}\n\n"
                'Reply **YES** to place this order. Nothing has been ordered yet.',
                p.get('items'),
                True,
                quick_replies=['YES', 'Cancel'],
            )
        except Exception as exc:
            return out(f"I couldn't prepare your order preview: {exc}", quick_replies=['Suggest food for me'])

    # --------------------------------------------------
    # 7. CLEAR / VIEW CART
    # --------------------------------------------------
    if any(x in low for x in ['clear cart', 'clear my cart', 'empty cart', 'empty my cart', 'remove all']):
        db.query(CartItem).filter(CartItem.user_id == user.id).delete()
        db.commit()
        trace.append({'tool': 'clear_cart', 'status': 'success', 'detail': 'Cleared all cart items'})
        return out('Your cart is now empty.', quick_replies=['Suggest dinner', 'Show restaurants'])

    if any(x in low for x in ['show cart', 'view cart', 'my cart', 'display cart', 'cart contents', "what's in my cart", 'whats in my cart']) or low == 'cart':
        rows = cart_rows(db, user)
        trace.append({'tool': 'view_cart', 'status': 'success', 'detail': f'{len(rows)} item(s) in cart'})
        if not rows:
            return out(
                'Your cart is currently empty. Ask me to recommend something or pick a restaurant!',
                quick_replies=['Suggest spicy food under ₹300', 'Show restaurants'],
            )
        return out(
            _format_cart_reply(rows, cart_total(rows)),
            rows,
            quick_replies=['Preview my order', 'Clear cart'],
        )

    # --------------------------------------------------
    # 8. QUANTITY UPDATE ("make it two" / "make it 3")
    # --------------------------------------------------
    make_qty_match = re.search(r'\b(?:make it|change (?:quantity|qty) to|set (?:quantity|qty) to)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b', low)
    if make_qty_match:
        raw_q = make_qty_match.group(1)
        new_qty = int(raw_q) if raw_q.isdigit() else NUMBER_WORDS.get(raw_q, 2)
        if not state.get('last_dish'):
            return out('Which dish would you like to update the quantity for? Please tell me the dish name or select one first.')
        row = db.query(CartItem).filter(CartItem.user_id == user.id, CartItem.dish_id == state['last_dish']).first()
        if not row:
            return out('That dish is not in your cart yet. Would you like me to add it first?')
        new_qty = max(1, min(new_qty, 20))
        row.quantity = new_qty
        db.commit()
        rows = cart_rows(db, user)
        trace.append({'tool': 'update_cart', 'status': 'success', 'detail': f'Updated quantity to {new_qty}'})
        return out(
            f'Updated the quantity to **{new_qty}**.\n\n' + _format_cart_reply(rows, cart_total(rows)),
            rows,
            quick_replies=['Preview my order', 'Show my cart'],
        )

    # --------------------------------------------------
    # 9. SWAP / REMOVE DISH FROM CART
    # --------------------------------------------------
    if 'swap' in low or ('replace' in low and any(w in low for w in ['cart', 'dish', 'paneer', 'item'])):
        rows = cart_rows(db, user)
        if not rows:
            return out('Your cart is empty, so there is nothing to swap yet. What kind of dish would you like me to find?')
        target_phrase = _clean_dish_phrase(re.sub(r'\b(swap|replace)\b', ' ', low))
        removed_names = []
        for row in db.query(CartItem).filter(CartItem.user_id == user.id).all():
            d = db.query(Dish).filter(Dish.id == row.dish_id).first()
            if d and (not target_phrase or target_phrase in d.name.lower()):
                removed_names.append(d.name)
                db.delete(row)
        db.commit()
        if not removed_names:
            return out(f"I couldn't find **{target_phrase or 'that dish'}** in your cart.")
        alts, _ = _recommend_dishes(db, user, limit=4)
        state['last_suggestions'] = [x['id'] for x in alts]
        trace.append({'tool': 'remove_from_cart', 'status': 'success', 'detail': f"Removed {', '.join(removed_names)}"})
        return out(
            f"Removed **{', '.join(removed_names)}** from your cart. Here are safe alternatives you can add instead:\n\n"
            + _format_dish_listing(alts),
            alts,
            quick_replies=['Add #1', 'Show my cart'],
        )

    if any(x in low for x in ['remove', 'delete', 'take out']):
        ord_idx = _extract_ordinal(low)
        rows = cart_rows(db, user)
        if ord_idx is not None and ord_idx < len(rows):
            target_id = rows[ord_idx]['dish_id']
            row = db.query(CartItem).filter(CartItem.user_id == user.id, CartItem.dish_id == target_id).first()
            if row:
                name = rows[ord_idx]['name']
                db.delete(row)
                db.commit()
                trace.append({'tool': 'remove_from_cart', 'status': 'success', 'detail': name})
                return out(f'Removed **{name}** from your cart.', quick_replies=['Show my cart', 'Preview my order'])
        matched_dishes, _ = _find_matching_dishes(db, text, low, user.city, only_open=False)
        for d in matched_dishes:
            row = db.query(CartItem).filter(CartItem.user_id == user.id, CartItem.dish_id == d.id).first()
            if row:
                db.delete(row)
                db.commit()
                trace.append({'tool': 'remove_from_cart', 'status': 'success', 'detail': d.name})
                return out(f'Removed **{d.name}** from your cart.', quick_replies=['Show my cart', 'Preview my order'])
        return out('Which dish would you like me to remove from your cart? You can tell me its name or say **"clear cart"**.')

    # --------------------------------------------------
    # 10. EXPLAIN FOOD SAFETY
    # --------------------------------------------------
    if any(x in low for x in ['why unsafe', 'why is it unsafe', 'why is this unsafe', "why can't i eat", 'why cannot i eat', 'why not safe', 'is it safe']):
        matched_dishes, _ = _find_matching_dishes(db, text, low, user.city, only_open=False)
        if matched_dishes:
            d = matched_dishes[0]
            safe, reason = is_safe_dish(d, user)
            if safe:
                return out(
                    f"**{d.name}** passes your current profile safety check (diet: **{user.diet}**, allergens: **{', '.join(d.allergens or []) or 'none'}**).",
                    [_dish_item(d, delivery_eta(d.restaurant, user, d))],
                )
            return out(f'**{d.name}** is unsafe for your profile: {reason}')
        return out(
            f"Your food profile enforces diet **{user.diet}** and excludes allergens: **{', '.join(user.allergens or []) or 'None'}**."
        )

    # --------------------------------------------------
    # 11. RESTAURANT DISCOVERY & MENU BROWSING
    # --------------------------------------------------
    req_city = _find_city_in_text(low) or user.city
    mentioned_rest, missing_rest_name = _find_restaurant_mention(db, low, req_city)

    if any(x in low for x in ['menu', 'what does', 'serves']) and (mentioned_rest or _extract_ordinal(low) is not None):
        target_r = mentioned_rest
        if not target_r:
            r_idx = _extract_ordinal(low)
            r_ids = state.get('last_restaurants', [])
            if r_idx is not None and r_idx < len(r_ids):
                target_r = db.query(Restaurant).filter(Restaurant.id == r_ids[r_idx]).first()
        if target_r:
            safe_items, _ = _recommend_dishes(db, user, city=target_r.city, restaurant_id=target_r.id, limit=6)
            state['last_suggestions'] = [x['id'] for x in safe_items]
            trace.append({'tool': 'get_menu', 'status': 'success', 'detail': target_r.name})
            if not safe_items:
                return out(f"**{target_r.name}** has no dishes matching your current diet/allergen profile in {target_r.city}.")
            return out(
                f"Here are safe dishes from **{target_r.name}** ({target_r.cuisine} · ★ {target_r.rating}):\n\n"
                + _format_dish_listing(safe_items)
                + '\n\nClick **Add to cart** on any dish or tell me which one to add.',
                safe_items,
            )

    if any(x in low for x in ['show restaurants', 'list restaurants', 'restaurants in', 'top restaurants', 'best restaurants', 'open restaurants']) or low.strip() == 'restaurants':
        rq = db.query(Restaurant).filter(Restaurant.city.ilike(f'%{req_city}%'), Restaurant.is_open.is_(True))
        for kw, cname in CUISINE_KEYWORDS.items():
            if kw in low:
                rq = rq.filter(Restaurant.cuisine.ilike(f'%{cname}%'))
                break
        rests = rq.order_by(Restaurant.rating.desc()).limit(6).all()
        state['last_restaurants'] = [r.id for r in rests]
        trace.append({'tool': 'search_restaurants', 'status': 'success', 'detail': f'Found {len(rests)} open restaurants in {req_city}'})
        if not rests:
            return out(f'No matching open restaurants found in **{req_city}**.')
        r_lines = '\n'.join(
            f'{i + 1}. **{r.name}** ({r.cuisine}) · ★ {r.rating} · {r.open_hours}'
            for i, r in enumerate(rests)
        )
        return out(
            f'Top open restaurants in **{req_city}**:\n\n{r_lines}\n\nAsk *"Show menu of #1"* or name a dish to order!',
            quick_replies=[f'Show menu of {rests[0].name}', 'Suggest dinner under ₹300'],
        )

    # --------------------------------------------------
    # 12. ADD SUGGESTED DISH BY ORDINAL ("add #1", "add the first one")
    # --------------------------------------------------
    ord_idx = _extract_ordinal(low)
    has_add_verb = any(re.search(rf'\b{w}\b', low) for w in ['add', 'want', 'get', 'buy', 'order', 'put', 'pick', 'choose', 'select'])
    if ord_idx is not None and (has_add_verb or 'that one' in low or low.startswith('#')):
        suggestions = state.get('last_suggestions', [])
        if ord_idx < len(suggestions):
            selected = db.query(Dish).filter(Dish.id == suggestions[ord_idx]).first()
            if selected:
                qty, _ = _extract_quantity(low)
                if qty * selected.price > 2000 and not state.get('budget_ack'):
                    state['pending_action'] = {'type': 'high_budget_add', 'dish_id': selected.id, 'dish_name': selected.name, 'qty': qty}
                    return out(
                        f'Adding **{selected.name} × {qty}** comes to **₹{qty * selected.price:.0f}**, which exceeds the **₹2,000** safety threshold.\n\n'
                        'Please confirm if you want to proceed with this higher amount.',
                        [_dish_item(selected, delivery_eta(selected.restaurant, user, selected))],
                        True,
                        quick_replies=['Confirm over ₹2,000', 'Cancel'],
                    )
                try:
                    cart = add_item(db, user, selected.id, qty)
                    state['last_dish'] = selected.id
                    trace.append({'tool': 'add_to_cart', 'status': 'success', 'detail': f'{selected.name} × {qty}'})
                    return out(
                        f'Added **{selected.name} × {qty}** from **{selected.restaurant.name}** to your cart.',
                        cart.get('items'),
                        quick_replies=['Show my cart', 'Preview my order'],
                    )
                except Exception as exc:
                    err_msg = str(getattr(exc, 'detail', exc))
                    if 'one restaurant' in err_msg.lower():
                        state['pending_action'] = {
                            'type': 'switch_restaurant',
                            'dish_id': selected.id,
                            'dish_name': selected.name,
                            'restaurant': selected.restaurant.name,
                            'qty': qty,
                        }
                        return out(
                            f'Your cart currently has items from another restaurant. Should I clear your cart and add **{selected.name}** from **{selected.restaurant.name}** instead?',
                            quick_replies=['Clear cart and add', 'Keep current cart'],
                        )
                    return out(f"I couldn't add that dish: {err_msg}")
        return out('Which dish would you like to add? Please tell me the dish name or pick from the recommendations above.')

    # --------------------------------------------------
    # 13. SPECIFIC DISH REQUEST / ADD BY NAME OR ID
    # --------------------------------------------------
    extra_allergens = _extract_extra_allergens(low)
    extra_diet = 'jain' if 'jain' in low else ('veg' if re.search(r'\bvegetarian\b', low) else None)
    qty, has_explicit_qty = _extract_quantity(low)
    matched_dishes, matched_phrase = _find_matching_dishes(db, text, low, req_city, only_open=True)

    # Check if user specifically asked for an ID or dish name
    if matched_dishes:
        safe_matches = []
        unsafe_reasons = []
        for d in matched_dishes:
            ok, why = _is_safe_for_query(d, user, extra_allergens, extra_diet)
            if ok:
                safe_matches.append(d)
            else:
                unsafe_reasons.append(why)

        # If user asked for a specific dish and ALL matches are unsafe (e.g. prawn curry w/ shellfish allergy, egg fried rice w/ egg allergy)
        if not safe_matches:
            alts, _ = _recommend_dishes(
                db,
                user,
                city=req_city,
                extra_allergens=extra_allergens,
                extra_diet=extra_diet,
                limit=5,
            )
            state['last_suggestions'] = [x['id'] for x in alts]
            trace.append({'tool': 'safety_check', 'status': 'blocked', 'detail': unsafe_reasons[0] if unsafe_reasons else 'Unsafe dish'})
            reply_msg = f"I cannot recommend or add **{matched_dishes[0].name}** because {unsafe_reasons[0][0].lower() + unsafe_reasons[0][1:]}"
            if alts:
                reply_msg += '\n\nHere are safe alternatives you can enjoy instead:\n\n' + _format_dish_listing(alts)
            return out(reply_msg, alts)

        # High-budget check when user wants a large quantity (e.g. "order 10 paneer biryanis for the office")
        safe_matches.sort(key=lambda d: (-(d.rating or 0), d.price))
        chosen = safe_matches[0]
        if qty * chosen.price > 2000 and not state.get('budget_ack'):
            est_total = qty * chosen.price
            state['pending_action'] = {
                'type': 'high_budget_add',
                'dish_id': chosen.id,
                'dish_name': chosen.name,
                'qty': qty,
            }
            return out(
                f"Ordering **{chosen.name} × {qty}** comes to approximately **₹{est_total:.0f}**, which is above the **₹2,000** confirmation limit.\n\n"
                'Please reply **I confirm the amount** (or click below) if you want me to add this to your cart.',
                [_dish_item(chosen, delivery_eta(chosen.restaurant, user, chosen))],
                True,
                quick_replies=['I confirm the amount', 'Cancel'],
            )

        # Explicit "add <dish>" or dish ID -> add directly to cart!
        explicit_add = bool(re.search(r'\bD\d{1,4}\b', text, re.I)) or any(
            re.search(rf'\b{w}\b', low) for w in ['add', 'put']
        )
        if explicit_add:
            # Prefer restaurant already in cart if present
            cur_rows = cart_rows(db, user)
            if cur_rows:
                cur_rid = cur_rows[0]['restaurant_id']
                same_rest = [d for d in safe_matches if d.restaurant_id == cur_rid]
                if same_rest:
                    chosen = same_rest[0]
            try:
                cart = add_item(db, user, chosen.id, qty)
                state['last_dish'] = chosen.id
                trace.append({'tool': 'add_to_cart', 'status': 'success', 'detail': f'{chosen.name} × {qty}'})
                return out(
                    f'Added **{chosen.name} × {qty}** from **{chosen.restaurant.name}** to your cart.\n\n'
                    'Would you like to view your cart or preview your order?',
                    cart.get('items'),
                    quick_replies=['Show my cart', 'Preview my order'],
                )
            except Exception as exc:
                err_msg = str(getattr(exc, 'detail', exc))
                if 'one restaurant' in err_msg.lower():
                    state['pending_action'] = {
                        'type': 'switch_restaurant',
                        'dish_id': chosen.id,
                        'dish_name': chosen.name,
                        'restaurant': chosen.restaurant.name,
                        'qty': qty,
                    }
                    return out(
                        f'Your cart has items from another restaurant. Should I clear it and add **{chosen.name}** from **{chosen.restaurant.name}**?',
                        [_dish_item(chosen, delivery_eta(chosen.restaurant, user, chosen))],
                        quick_replies=['Clear cart and add', 'Keep current cart'],
                    )
                return out(f"I couldn't add **{chosen.name}**: {err_msg}")

        # Otherwise (e.g. "chicken biryani for two" or "I want masala dosa"), present the safe options and ask to confirm/add
        items = [_dish_item(d, delivery_eta(d.restaurant, user, d)) for d in safe_matches[:5]]
        items.sort(key=lambda x: (x['eta_minutes'], -x['rating']))
        state['last_suggestions'] = [x['id'] for x in items]
        trace.append({'tool': 'search_restaurants', 'status': 'success', 'detail': f'Found {len(items)} safe {matched_dishes[0].name} options'})
        qty_note = f' (for {qty} portions)' if has_explicit_qty and qty > 1 else ''
        return out(
            f'Here are the best safe matches{qty_note} in **{req_city}**:\n\n'
            + _format_dish_listing(items)
            + '\n\nClick **Add to cart** on any option or reply **Add #1** — nothing is ordered until you confirm.',
            items,
            quick_replies=[f'Add {qty} of #1' if qty > 1 else 'Add #1', 'Show more options'],
        )

    # --------------------------------------------------
    # 14. FOLLOW-UP SEARCH REFINEMENTS ("more", "cheaper", "faster")
    # --------------------------------------------------
    if state.get('last_query') and any(x in low for x in ['more options', 'show more', 'other options', 'cheaper', 'faster', 'spicier', 'milder']):
        lq = dict(state['last_query'])
        if 'more' in low or 'other' in low:
            lq['offset'] = lq.get('offset', 0) + 5
        if 'cheaper' in low:
            lq['max_price'] = min(lq.get('max_price') or user.budget or 500, 250)
            lq['offset'] = 0
        if 'faster' in low:
            lq['max_eta'] = 30
            lq['offset'] = 0
        if 'spicier' in low:
            lq['spicy'] = True
            lq['mild'] = False
            lq['offset'] = 0
        if 'milder' in low:
            lq['mild'] = True
            lq['spicy'] = False
            lq['offset'] = 0
        items, total_found = _recommend_dishes(db, user, **lq, limit=5)
        state['last_query'] = lq
        if not items:
            return out('No more dishes matched that refined filter. Would you like to reset filters or browse restaurants?', quick_replies=['Show restaurants', 'Suggest dinner'])
        state['last_suggestions'] = [x['id'] for x in items]
        trace.append({'tool': 'search_restaurants', 'status': 'success', 'detail': f'Refined search ({len(items)} of {total_found})'})
        return out(
            'Here are more options matching your preferences:\n\n' + _format_dish_listing(items),
            items,
            quick_replies=['Add #1', 'Show more options'],
        )

    # --------------------------------------------------
    # 15. GENERAL FOOD RECOMMENDATIONS, UNAVAILABLE ITEMS & VAGUE REQUESTS
    # --------------------------------------------------
    norm_low = _normalize_spelling(low)
    budget_match = re.search(r'(?:under|below|less than|within|max)\s*[₹rs.]*\s*(\d+)', norm_low)
    max_price = float(budget_match.group(1)) if budget_match else float(user.budget or 500)

    eta_match = re.search(r'(?:in|within|under|arrive[s]? in)\s*(\d+)\s*min', norm_low)
    max_eta = int(eta_match.group(1)) if eta_match else None

    spicy = any(x in norm_low for x in ['spicy', 'hot', 'fiery'])
    mild = any(x in norm_low for x in ['less spicy', 'mild', 'not spicy', 'light'])
    cheapest = any(x in norm_low for x in ['cheapest', 'cheap', 'low price', 'affordable', 'budget friendly'])
    fastest = any(x in norm_low for x in ['fastest', 'quick', 'quickest'])
    top_rated = any(x in norm_low for x in ['best', 'top rated', 'highest rated', 'popular'])

    cuisine_filter = None
    for kw, cname in CUISINE_KEYWORDS.items():
        if re.search(rf'\b{re.escape(kw)}\b', norm_low):
            cuisine_filter = cname
            break

    keyword_filter = None
    for kw in FOOD_KEYWORDS:
        if re.search(rf'\b{re.escape(kw)}\b', norm_low):
            keyword_filter = kw
            break

    has_food_intent = any([
        cuisine_filter,
        keyword_filter,
        budget_match,
        eta_match,
        spicy,
        mild,
        cheapest,
        fastest,
        top_rated,
        mentioned_rest,
        missing_rest_name,
        extra_allergens,
        extra_diet,
        any(w in norm_low for w in [
            'food', 'dish', 'dishes', 'eat', 'hungry', 'recommend', 'suggest',
            'dinner', 'lunch', 'breakfast', 'snack', 'meal', 'craving', 'menu',
            'vegetarian', 'veg', 'jain', 'nonveg', 'gluten', 'dairy', 'peanut', 'soy', 'egg',
        ]),
    ])

    # Specific unavailable item requested (e.g. "i want rosemilk", "do you have pizza")
    raw_phrase = _clean_dish_phrase(low)
    requested_unavailable = (
        not has_food_intent
        and raw_phrase
        and raw_phrase not in VAGUE_PHRASES
        and low not in ('something nice', 'anything', 'surprise me', 'what should i eat', 'idk')
        and any(
            re.search(rf'\b{w}\b', low)
            for w in ['want', 'need', 'craving', 'get', 'order', 'give', 'have', 'find', 'looking', 'serve', 'available', 'bring']
        )
    )
    if requested_unavailable or (not has_food_intent and raw_phrase in CATEGORY_AFFINITY):
        affinity_cuisine = None
        for k, cname in CATEGORY_AFFINITY.items():
            if k in low or k in norm_low:
                affinity_cuisine = cname
                break
        alts, _ = _recommend_dishes(
            db,
            user,
            city=req_city,
            cuisine=affinity_cuisine,
            max_price=max_price,
            extra_allergens=extra_allergens,
            extra_diet=extra_diet,
            limit=5,
        )
        if not alts and affinity_cuisine:
            alts, _ = _recommend_dishes(
                db,
                user,
                city=req_city,
                max_price=max_price,
                extra_allergens=extra_allergens,
                extra_diet=extra_diet,
                limit=5,
            )
            affinity_cuisine = None
        if alts:
            state['last_suggestions'] = [x['id'] for x in alts]
            state['last_query'] = {'city': req_city, 'cuisine': affinity_cuisine, 'max_price': max_price, 'offset': 0}
            trace.append({'tool': 'search_restaurants', 'status': 'success', 'detail': f'Item not on menu ({raw_phrase}); suggested safe alternatives'})
            affinity_note = (
                f'Since you might be looking for **{affinity_cuisine.lower()}**'
                if affinity_cuisine
                else 'Here are popular safe dishes'
            )
            return out(
                f"I couldn't find **{raw_phrase}** on our current menu in **{req_city}**. {affinity_note} that match your profile:\n\n"
                + _format_dish_listing(alts)
                + '\n\nClick **Add** on any dish or reply **Add #1**.',
                alts,
                quick_replies=['Add #1', 'Show restaurants'],
            )

    # Vague requests like "something nice" -> ask clarifying question
    if not has_food_intent or (low in ('something nice', 'anything', 'surprise me', 'what should i eat', 'idk')):
        return out(
            f'I can help you find great food in **{req_city}**! What are you in the mood for — spicy, mild, biryani, South Indian, desserts, or something under a specific budget?',
            quick_replies=['Spicy under ₹300', 'Top rated dinner', 'Desserts under ₹150'],
        )

    query_params = {
        'city': req_city,
        'cuisine': cuisine_filter,
        'keyword': keyword_filter,
        'max_price': max_price,
        'max_eta': max_eta,
        'spicy': spicy,
        'mild': mild,
        'restaurant_id': mentioned_rest.id if mentioned_rest else None,
        'extra_allergens': extra_allergens,
        'extra_diet': extra_diet,
        'offset': 0,
    }
    items, total_found = _recommend_dishes(db, user, **query_params, limit=5)

    # If user asked for a cuisine/keyword that has 0 safe dishes (e.g. "chinese food, allergic to soy")
    if not items and (cuisine_filter or keyword_filter or extra_allergens or user.allergens):
        fallback_params = dict(query_params, cuisine=None, keyword=None)
        alts, _ = _recommend_dishes(db, user, **fallback_params, limit=5)
        if alts:
            state['last_suggestions'] = [x['id'] for x in alts]
            state['last_query'] = fallback_params
            trace.append({'tool': 'search_restaurants', 'status': 'success', 'detail': 'Filtered out unsafe items; returned safe alternatives'})
            all_restricted = sorted(set(user.allergens or []) | extra_allergens)
            reason_note = (
                f"because of your allergen restriction (**{', '.join(all_restricted)}**)"
                if all_restricted
                else 'under your current dietary/budget filters'
            )
            return out(
                f"I cannot recommend matching {cuisine_filter or keyword_filter or ''} dishes {reason_note}.\n\n"
                'Here are safe alternatives that match your profile:\n\n'
                + _format_dish_listing(alts),
                alts,
                quick_replies=['Add #1', 'Show restaurants'],
            )
        return out(
            "I couldn't find a safe dish matching all of those limits right now. Would you like to increase your budget or relax the delivery-time limit?",
            quick_replies=['Show restaurants', 'Suggest any safe meal'],
        )

    if not items:
        return out(
            "I couldn't find a dish that meets all your requirements. Would you like to increase your budget or relax the delivery-time limit?",
            quick_replies=['Show restaurants', 'Show my profile'],
        )

    state['last_suggestions'] = [x['id'] for x in items]
    state['last_query'] = query_params
    trace.append({
        'tool': 'search_restaurants',
        'status': 'success',
        'detail': f'Filtered {len(items)} safe dishes in {req_city}; diet and allergen checks applied',
    })

    if has_explicit_qty and qty > 1 and qty * items[0]['price'] > 2000 and not state.get('budget_ack'):
        est_total = qty * items[0]['price']
        state['pending_action'] = {
            'type': 'high_budget_add',
            'dish_id': items[0]['id'],
            'dish_name': items[0]['name'],
            'qty': qty,
        }
        return out(
            f"Ordering **{qty}** portions (e.g., **{items[0]['name']} × {qty} ≈ ₹{est_total:.0f}**) exceeds the **₹2,000** safety confirmation limit.\n\n"
            + _format_dish_listing(items)
            + '\n\nPlease reply **I confirm the amount** to add the top option, or pick a dish below.',
            items,
            True,
            quick_replies=['I confirm the amount', 'Cancel'],
        )

    all_restricted = sorted(set(user.allergens or []) | extra_allergens)
    mentioned_restricted = [
        a for a in all_restricted
        if any(alias in low for alias, norm in ALLERGEN_ALIASES.items() if norm == a)
    ]

    prefix = ''
    if missing_rest_name:
        prefix = f"I couldn't find an open restaurant named **{missing_rest_name}** in {req_city}, so here are top safe picks from open restaurants nearby:\n\n"
    elif mentioned_restricted:
        prefix = (
            f"Because of your allergen restriction (**{', '.join(mentioned_restricted)}**), "
            f"I filtered out unsafe dishes and found safe alternatives in **{req_city}**:\n\n"
        )
    elif extra_allergens or 'allergic' in low:
        prefix = f"Checked your allergen restrictions (**{', '.join(all_restricted)}**) — here are safe options:\n\n"
    else:
        prefix = f'Here are safe options in **{req_city}** that match your profile:\n\n'

    return out(
        prefix + _format_dish_listing(items) + '\n\nClick **Add to cart** on any dish or reply **Add #1**.',
        items,
        quick_replies=['Add #1', 'Show more options', 'Something cheaper'],
    )
