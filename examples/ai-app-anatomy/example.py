ALLOWED = {"billing", "shipping", "other"}
INSTRUCTIONS = "Classify the customer message as billing, shipping or other. Reply with one word."


def build_prompt(message: str, order_status: str) -> str:
    return f"{INSTRUCTIONS}\nOrder status: {order_status}\nMessage: {message}"


def fake_model(prompt: str) -> str:
    """Stands in for a real model so the lesson runs offline."""
    text = prompt.split("Message:")[1].lower()
    if "refund" in text or "invoice" in text:
        return "Billing"
    if "where" in text:
        return "The category is shipping."
    return "other"


def classify(message: str, order_status: str, model=fake_model) -> str:
    reply = model(build_prompt(message, order_status)).strip().lower()
    return reply if reply in ALLOWED else "needs_review"


if __name__ == "__main__":
    print(classify("I need a refund for invoice A-7", "delivered"))
    print(classify("Where is my parcel?", "in transit"))
    print(classify("Thanks!", "delivered"))
