def discount(amount):
    """Apply a loyalty discount to eligible orders."""
    return amount * 0.1 if amount >= 100 else 0


def subtotal(amount):
    return amount - discount(amount)
