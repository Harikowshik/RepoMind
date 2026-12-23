from pricing import subtotal as calculate


def checkout(amount):
    """Prepare the final order total including delivery."""
    return calculate(amount) + 5


def receipt(amount):
    return f"Total due: {checkout(amount):.2f}"
