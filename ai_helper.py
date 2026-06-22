import os
from google import genai

API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=API_KEY) if API_KEY else None

MODEL = "gemini-2.5-flash"


def get_recommendations(order_history):
    """order_history: list of product names the user has bought, e.g. ['iPhone 15', 'Sony WH-CH520']"""
    if not client:
        return "AI is not configured. Set GEMINI_API_KEY in your .env file."
    if not order_history:
        return "No order history found to make recommendations."

    prompt = f"""
    A customer has bought these products: {', '.join(order_history)}.
    Based on their purchase history, suggest 3 other products they might like.
    Keep it short, just list 3 product names with one line reason each.
    """
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        return response.text
    except Exception as e:
        return f"AI unavailable: {e}"


def smart_order_suggestion(budget, category, brand, catalog):
    """catalog: list of dicts with name/price, pulled from the products table."""
    if not client:
        return "AI is not configured. Set GEMINI_API_KEY in your .env file."

    catalog_text = ", ".join(f"{p['name']} (₹{p['price']})" for p in catalog)
    prompt = f"""
    A customer wants to buy a product with these preferences:
    - Budget: ₹{budget}
    - Category: {category}
    - Brand preference: {brand or 'no preference'}

    Suggest the best product for them from this list:
    {catalog_text}

    Give one recommendation with a short reason why it fits their needs.
    Also mention if their budget is too low for their category.
    """
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        return response.text
    except Exception as e:
        return f"AI unavailable: {e}"


def handle_complaint(email, complaint):
    if not client:
        return "AI is not configured. Set GEMINI_API_KEY in your .env file."

    prompt = f"""
    You are a customer support agent for Kartify, an online store.
    A customer with email {email} has raised this complaint:
    "{complaint}"

    Respond politely and professionally.
    Acknowledge their issue, apologize, and suggest a resolution.
    Keep response under 5 lines.
    End with "Thank you for your patience!"
    """
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        return response.text
    except Exception as e:
        if "429" in str(e):
            return "⏳ AI is busy right now. Please try again in a few minutes."
        return "❌ AI is unavailable right now."
