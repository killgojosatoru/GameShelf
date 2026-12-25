
cart = {}


def add_to_cart(game):
    if game.id in cart:
        cart[game.id]['quantity'] += 1
    else:
        cart[game.id] = {
            'game': game,
            'quantity': 1
        }


def remove_from_cart(game_id):
    if game_id in cart:
        del cart[game_id]


def clear_cart():
    cart.clear()


def get_cart_count():
    return sum(item['quantity'] for item in cart.values())
