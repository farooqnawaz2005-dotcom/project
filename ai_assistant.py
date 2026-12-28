import os
import streamlit as st

def get_ai_insights(transactions):
    """Return AI-generated spending observations, or a helpful setup message."""
    try:
        api_key = st.secrets.get("GROQ_API_KEY", "") or os.getenv("GROQ_API_KEY", "")
    except Exception:
        api_key = os.getenv("GROQ_API_KEY", "")

    if not api_key:
        return (
            "**Groq AI is not configured yet.** The rest of the Expense Tracker works without it.\n\n"
            "To enable AI, add `GROQ_API_KEY` to Streamlit Community Cloud → App → Settings → Secrets. "
            "Keep the key private and never commit it to GitHub."
        )

    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        # Choose a currently supported model from your Groq console if this default is unavailable.
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        compact = [
            {"amount": round(float(t["amount"]), 2),
             "category": str(t["category"]),
             "date": str(t["spent_on"])}
            for t in transactions
        ]
        completion = client.chat.completions.create(
            model=model,
            temperature=0.3,
            max_tokens=700,
            messages=[
                {"role": "system", "content": (
                    "You are a careful personal budgeting educator. Analyse the supplied expense records. "
                    "Give a concise summary, the largest spending categories, and 3 practical non-judgmental "
                    "ways to budget better. Do not claim to know income or savings. Do not give investment advice. "
                    "Mention that the analysis is based only on the supplied records."
                )},
                {"role": "user", "content": f"Analyse these expense records (currency PKR): {compact}"}
            ]
        )
        return completion.choices[0].message.content
    except Exception as exc:
        return f"AI analysis could not be completed: `{type(exc).__name__}`. Check your Groq key, model name, internet connection and free-tier limits."
