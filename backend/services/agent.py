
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


def handle_chat(db, user, message):
    state = SESSIONS.setdefault(
        user.id,
        {
            "pending": None,
            "last_dish": None,
            "last_order": None,
            "budget_ack": False,
            "last_suggestions": [],
        },
    )

    text = message.strip()
    low = text.lower()
    trace = []

    def out(reply, items=None, confirm=False):
        rows = cart_rows(db, user)

        return {
            "reply": reply,
            "items": items or [],
            "cart": {
                "items": rows,
                "total": cart_total(rows),
            },
            "tool_trace": trace,
            "needs_confirmation": confirm,
        }

    if not text:
        return out("Please enter a message. I can help you find food, manage your cart and place orders.")

    # --------------------------------------------------
    # 1. CANCEL A PENDING ORDER
    # --------------------------------------------------

    if low in ("no", "no thanks", "not now", "cancel", "cancel order") and state["pending"]:
        state["pending"] = None
        state["budget_ack"] = False
        return out("No order placed. Your cart is unchanged.")

    # --------------------------------------------------
    # 2. CONFIRM A PENDING ORDER
    # --------------------------------------------------

    if low in ("yes", "yes please", "confirm", "confirm order", "place it") and state["pending"]:
        try:
            order = place(db, user, state["pending"])
            state["pending"] = None
            state["last_order"] = order["order_id"]

            trace.append({
                "tool": "place_order",
                "status": "success",
                "detail": order["order_id"],
            })

            return out(
                f"Order **{order['order_id']}** placed successfully. "
                f"Status: {order['status']}. "
                f"ETA: {order['delivery_eta_minutes']} minutes."
            )

        except Exception as exc:
            state["pending"] = None
            return out(f"I couldn't place the order: {str(exc)}")

    # --------------------------------------------------
    # 3. GREETINGS
    # --------------------------------------------------

    if low in ("hi", "hello", "hey", "good morning", "good afternoon", "good evening"):
        return out(
            "Hello! Welcome to Twiggy Genie. 😊\n\n"
            "I can help you:\n"
            "- Find restaurants and dishes.\n"
            "- Recommend food based on your diet and allergies.\n"
            "- Find dishes within your budget.\n"
            "- Add and remove items from your cart.\n"
            "- Preview, confirm and track orders.\n\n"
            "What would you like to eat today?"
        )

    # --------------------------------------------------
    # 4. HELP
    # --------------------------------------------------

    if any(x in low for x in [
        "what can you do",
        "help",
        "your features",
        "how can you help",
        "what are your features",
    ]):
        return out(
            "**I'm Twiggy Genie, your food ordering assistant!**\n\n"
            "You can ask me things like:\n\n"
            "- Suggest vegetarian food under ₹300.\n"
            "- Find mild dishes without peanuts.\n"
            "- Show restaurants in Bengaluru.\n"
            "- Add Masala Dosa to my cart.\n"
            "- Show my cart.\n"
            "- Preview my order.\n"
            "- Track my order.\n\n"
            "I'll check your food preferences and safety restrictions before adding dishes."
        )

    # --------------------------------------------------
    # 5. BUDGET ACKNOWLEDGEMENT
    # --------------------------------------------------

    if "confirm the amount" in low or "i confirm amount" in low:
        state["budget_ack"] = True

        try:
            p = preview(db, user, confirm_high_budget=True)

            if p.get("requires_budget_confirmation"):
                return out(
                    f"{p['message']} Total: ₹{p['total']:.0f}. "
                    "Please acknowledge the higher amount."
                )

            state["pending"] = p.get("confirmation_id")

            return out(
                f"The higher amount is confirmed.\n\n"
                f"Final total: ₹{p['total']:.0f}\n"
                f"ETA: {p['estimated_delivery_minutes']} minutes.\n\n"
                "Reply **YES** to place the order. Nothing has been ordered yet.",
                p.get("items"),
                True,
            )

        except Exception as exc:
            return out(f"I couldn't prepare the order preview: {str(exc)}")

    # --------------------------------------------------
    # 6. TRACK ORDER
    # --------------------------------------------------

    if any(x in low for x in [
        "track order",
        "track my order",
        "where is my order",
        "order status",
        "track it",
    ]):
        oid = state.get("last_order")

        order = (
            db.query(Order)
            .filter(Order.id == oid, Order.user_id == user.id)
            .first()
            if oid
            else db.query(Order)
            .filter(Order.user_id == user.id)
            .order_by(Order.created_at.desc())
            .first()
        )

        if not order:
            return out("You don't have an order to track yet.")

        trace.append({
            "tool": "track_order",
            "status": "success",
            "detail": order.id,
        })

        return out(
            f"**Order tracking**\n\n"
            f"Order ID: {order.id}\n"
            f"Status: {current_status(order)}\n"
            f"Estimated delivery time: {order.delivery_eta_minutes} minutes."
        )

    # --------------------------------------------------
    # 7. PREVIEW ORDER
    # MUST BE BEFORE THE VIEW CART CONDITION
    # --------------------------------------------------

    if any(x in low for x in [
        "preview",
        "checkout",
        "place order",
        "order it",
        "proceed to payment",
    ]):
        try:
            p = preview(
                db,
                user,
                confirm_high_budget=state.get("budget_ack", False),
            )

            trace.append({
                "tool": "preview_order",
                "status": "success",
                "detail": "Checked safety, restaurant status and total",
            })

            if p.get("requires_budget_confirmation"):
                return out(
                    f"{p['message']} Total: ₹{p['total']:.0f}.\n\n"
                    "Reply **I confirm the amount** if you want to continue."
                )

            state["pending"] = p["confirmation_id"]
            state["budget_ack"] = False

            return out(
                f"**Order Preview**\n\n"
                f"Total: ₹{p['total']:.0f}\n"
                f"Estimated delivery: {p['estimated_delivery_minutes']} minutes.\n\n"
                "Please review your order. Reply **YES** to place it. "
                "Nothing has been ordered yet.",
                p.get("items"),
                True,
            )

        except Exception as exc:
            return out(f"I couldn't prepare your order preview: {str(exc)}")

    # --------------------------------------------------
    # 8. IDENTIFY DISH ID
    # --------------------------------------------------

    id_match = re.search(r"\bD\d{1,4}\b", text, re.I)
    dish = None

    if id_match:
        normalized_id = f"D{int(id_match.group(0)[1:]):04d}"
        dish = db.query(Dish).filter(Dish.id == normalized_id).first()
    elif any(x in low for x in ["add", "remove", "delete", "get", "buy", "want"]):
        # Resolve customer-facing dish names; never require customers to know IDs.
        cleaned = re.sub(r"\b(add|remove|delete|get|buy|want|please|to my cart|from my cart|in my cart|cart)\b", " ", low)
        cleaned = re.sub(r"\b(\d+)\b", " ", cleaned).strip(" .,!?")
        matches = db.query(Dish).filter(Dish.name.ilike(cleaned)).all() if cleaned else []
        if len(matches) == 1:
            dish = matches[0]
        elif len(matches) > 1:
            choices = sorted({d.restaurant.name for d in matches})
            return out(f"I found **{matches[0].name}** at more than one restaurant. Which restaurant did you mean?\n\n" + "\n".join(f"- {name}" for name in choices[:6]))

    # --------------------------------------------------
    # 9. ADD DISH TO CART
    # MUST BE BEFORE VIEW CART
    # --------------------------------------------------

    add_words = [
        "add",
        "want",
        "get",
        "buy",
        "order",
        "put",
    ]

    if dish and any(x in low for x in add_words):
        qty_match = re.search(
            r"\b(\d+)\s*(?:pieces?|plates?|portions?|items?|quantity|qty)?\b",
            low,
        )

        qty = int(qty_match.group(1)) if qty_match else 1

        if qty <= 0 or qty > 50:
            return out("Please choose a quantity between 1 and 50.")

        try:
            cart = add_item(db, user, dish.id, qty)

            state["last_dish"] = dish.id

            trace.append({
                "tool": "add_to_cart",
                "status": "success",
                "detail": f"{dish.name} × {qty}",
            })

            return out(
                f"Successfully added **{dish.name} × {qty}** to your cart.\n\n"
                "Would you like to view your cart or preview your order?",
                cart.get("items"),
            )

        except Exception as exc:
            trace.append({
                "tool": "add_to_cart",
                "status": "error",
                "detail": str(exc),
            })

            return out(f"I couldn't add this dish: {str(exc)}")

    # --------------------------------------------------
    # 10. ADD LAST SUGGESTED DISH BY POSITION
    # --------------------------------------------------

    number_match = re.search(r"\b(first|second|third|fourth|fifth)\b", low)

    if number_match and any(x in low for x in ["add", "want", "get", "that one"]):
        positions = {
            "first": 0,
            "second": 1,
            "third": 2,
            "fourth": 3,
            "fifth": 4,
        }

        index = positions[number_match.group(1)]
        suggestions = state.get("last_suggestions", [])

        if index < len(suggestions):
            selected_id = suggestions[index]
            selected_dish = (
                db.query(Dish)
                .filter(Dish.id == selected_id)
                .first()
            )

            if selected_dish:
                try:
                    cart = add_item(db, user, selected_dish.id, 1)
                    state["last_dish"] = selected_dish.id

                    trace.append({
                        "tool": "add_to_cart",
                        "status": "success",
                        "detail": selected_dish.id,
                    })

                    return out(
                        f"Added **{selected_dish.name}** to your cart.",
                        cart.get("items"),
                    )

                except Exception as exc:
                    return out(f"I couldn't add the dish: {str(exc)}")

        return out("I couldn't identify that selection. Please tell me the dish name, or choose one of the suggested options.")

    # --------------------------------------------------
    # 11. MAKE LAST DISH QUANTITY TWO
    # --------------------------------------------------

    if any(x in low for x in ["make it two", "make it 2", "two please"]):
        if not state.get("last_dish"):
            return out("Which dish would you like two of? Please provide its name or ID.")

        row = (
            db.query(CartItem)
            .filter(
                CartItem.user_id == user.id,
                CartItem.dish_id == state["last_dish"],
            )
            .first()
        )

        if row:
            row.quantity = 2
            db.commit()

            trace.append({
                "tool": "view_cart",
                "status": "success",
                "detail": "Updated quantity to two",
            })

            return out("Done! I updated the last selected dish to quantity 2.")

        return out("That dish isn't currently in your cart. Please add it first.")

    # --------------------------------------------------
    # 12. VIEW CART
    # AFTER ADD AND PREVIEW CONDITIONS
    # --------------------------------------------------

    if any(x in low for x in [
        "show cart",
        "view cart",
        "my cart",
        "display cart",
        "cart contents",
    ]):
        rows = cart_rows(db, user)

        trace.append({
            "tool": "view_cart",
            "status": "success",
            "detail": "Loaded your cart",
        })

        if not rows:
            return out("Your cart is empty. Ask me to recommend food or add a dish by ID.")

        return out("Here is your current cart.")

    # --------------------------------------------------
    # 13. REMOVE DISH FROM CART
    # --------------------------------------------------

    if any(x in low for x in ["remove", "delete", "take out"]):
        if dish:
            row = (
                db.query(CartItem)
                .filter(
                    CartItem.user_id == user.id,
                    CartItem.dish_id == dish.id,
                )
                .first()
            )

            if row:
                db.delete(row)
                db.commit()

                trace.append({
                    "tool": "remove_from_cart",
                    "status": "success",
                    "detail": dish.name,
                })

                return out(f"Removed **{dish.name}** from your cart.")

            return out("That dish is not in your cart.")

        return out("Please tell me the dish name you want to remove.")

    # --------------------------------------------------
    # 14. EXPLAIN FOOD SAFETY
    # --------------------------------------------------

    if any(x in low for x in [
        "why unsafe",
        "why is it unsafe",
        "why is this unsafe",
        "why can't i eat",
        "why cannot i eat",
        "why not safe",
        "allergen",
        "allergy",
        "diet restriction",
    ]):
        if dish:
            safe, reason = is_safe_dish(dish, user)

            if safe:
                return out(
                    f"**{dish.name}** currently passes your profile safety check.\n\n"
                    "It still depends on the accuracy of the restaurant's ingredient and allergen information."
                )

            return out(
                f"**{dish.name}** is not suitable for your profile.\n\n"
                f"Reason: {reason}\n\n"
                "I recommend choosing another dish."
            )

        return out(
            f"Your current food profile is:\n\n"
            f"- Diet: {user.diet}\n"
            f"- Allergens: {', '.join(user.allergens or []) or 'None specified'}\n\n"
            "I check dish diet type and listed allergens before adding food to your cart."
        )

    # --------------------------------------------------
    # 15. SWAP PANEER
    # --------------------------------------------------

    if "swap" in low and "paneer" in low:
        removed = False

        for row in db.query(CartItem).filter(
            CartItem.user_id == user.id
        ).all():
            d = db.query(Dish).filter(Dish.id == row.dish_id).first()

            if d and "paneer" in d.name.lower():
                db.delete(row)
                removed = True

        db.commit()

        if removed:
            return out(
                "I removed the paneer dishes from your cart. "
                "Would you like me to suggest alternatives?"
            )

        return out("I couldn't find a paneer dish in your cart.")

    # --------------------------------------------------
    # 16. FOOD RECOMMENDATION FILTERS
    # --------------------------------------------------

    budget_match = re.search(
        r"(?:under|below|less than|within)\s*[₹rs.]*\s*(\d+)",
        low,
    )

    budget = (
        float(budget_match.group(1))
        if budget_match
        else float(user.budget or 500)
    )

    eta_match = re.search(
        r"(?:in|within|arrive[s]? in)\s*(\d+)\s*min",
        low,
    )

    max_eta = int(eta_match.group(1)) if eta_match else None

    spicy = any(x in low for x in ["spicy", "hot", "fiery"])
    less_spicy = any(x in low for x in ["less spicy", "mild", "not spicy"])

    q = (
        db.query(Dish)
        .join(Restaurant)
        .filter(
            Restaurant.city.ilike(f"%{user.city}%"),
            Restaurant.is_open.is_(True),
            Dish.price <= budget,
        )
    )

    if "biryani" in low:
        q = q.filter(Dish.name.ilike("%biryani%"))

    elif "prawn" in low or "shrimp" in low:
        q = q.filter(Dish.name.ilike("%prawn%"))

    elif "chicken" in low:
        q = q.filter(Dish.name.ilike("%chicken%"))

    elif "paneer" in low:
        q = q.filter(Dish.name.ilike("%paneer%"))

    if spicy:
        q = q.filter(Dish.spice_level >= 4)

    if less_spicy:
        q = q.filter(Dish.spice_level <= 2)

    candidates = []

    for d in q.limit(600).all():
        safe, reason = is_safe_dish(d, user)

        if not safe:
            continue

        eta = delivery_eta(d.restaurant, user, d)

        if max_eta and eta > max_eta:
            continue

        candidates.append({
            "id": d.id,
            "name": d.name,
            "restaurant": d.restaurant.name,
            "restaurant_id": d.restaurant_id,
            "price": d.price,
            "spice_level": d.spice_level,
            "rating": d.rating,
            "eta_minutes": eta,
            "veg_type": d.veg_type,
            "jain_friendly": d.jain_friendly,
            "allergens": d.allergens or [],
        })

    candidates.sort(
        key=lambda x: (x["eta_minutes"], -x["rating"])
    )

    candidates = candidates[:5]

    # --------------------------------------------------
    # 17. ONLY SEARCH WHEN THE USER ASKS FOR FOOD
    # --------------------------------------------------

    food_words = [
        "food",
        "dish",
        "dishes",
        "restaurant",
        "restaurants",
        "recommend",
        "suggest",
        "eat",
        "order",
        "biryani",
        "dosa",
        "chicken",
        "paneer",
        "prawn",
        "shrimp",
        "breakfast",
        "lunch",
        "dinner",
        "snack",
        "spicy",
        "mild",
        "vegetarian",
        "vegan",
        "jain",
    ]

    food_request = any(word in low for word in food_words)

    if not food_request:
        return out(
            "I can help with food recommendations, restaurants, dietary preferences, "
            "allergens, your cart and orders.\n\n"
            "For example, try: **Suggest vegetarian food under ₹300 without peanuts.**"
        )

    # --------------------------------------------------
    # 18. RETURN FOOD RECOMMENDATIONS
    # --------------------------------------------------

    trace.append({
        "tool": "search_restaurants",
        "status": "success",
        "detail": (
            f"Filtered {len(candidates)} suitable dishes "
            f"for {user.city}; diet and allergen checks applied"
        ),
    })

    if not candidates:
        return out(
            "I couldn't find a dish that meets all your requirements.\n\n"
            "Would you like to increase your budget or relax the delivery-time limit?"
        )

    state["last_suggestions"] = [
        x["id"] for x in candidates
    ]

    listing = "\n".join(
        [
            f"{i + 1}. **{x['name']}** — "
            f"{x['restaurant']} · ₹{x['price']} · "
            f"{x['eta_minutes']} min · "
            f"spice {x['spice_level']}/5 "
            ""
            for i, x in enumerate(candidates)
        ]
    )

    return out(
        "Here are food options that match your profile:\n\n"
        + listing
        + "\n\nTell me the dish name to add it to your cart.",
        candidates,
    )
