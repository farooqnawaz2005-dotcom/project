"""Synthetic expense data for demos. No real people or transactions."""
import random
from datetime import date, timedelta
import pandas as pd

# category: (min Rs, max Rs, weight, descriptions)
PROFILE = {
    "Food": (150, 1800, 34, ["Canteen lunch", "Chai and paratha", "Biryani with friends", "Groceries"]),
    "Transport": (80, 900, 26, ["Ride to campus", "Bus fare", "Bike fuel", "Rickshaw"]),
    "Education": (100, 3500, 10, ["Photocopies", "Lab manual", "Stationery", "Online course"]),
    "Shopping": (500, 6000, 8, ["Clothes", "Shoes", "Phone accessories"]),
    "Entertainment": (250, 2500, 8, ["Cinema ticket", "Cricket ground share", "Game top-up"]),
    "Health": (200, 3000, 4, ["Pharmacy", "Clinic visit"]),
    "Other": (100, 2000, 5, ["Gift", "Donation", "Haircut"]),
}
# Monthly bills: (day of month, min, max, description)
BILLS = [(3, 1800, 2500, "Internet bill"), (7, 1000, 1500, "Mobile package"), (12, 3000, 6500, "Electricity share")]

def generate(months=6, seed=None, end=None):
    rng = random.Random(seed)
    end = end or date.today()
    day = end - timedelta(days=months * 30)
    names, weights = list(PROFILE), [v[2] for v in PROFILE.values()]
    rows = []
    while day <= end:
        for due, lo, hi, text in BILLS:
            if day.day == due:
                rows.append((rng.randrange(lo, hi, 50), "Bills", day.isoformat(), text))
        for _ in range(rng.choices([0, 1, 2, 3], [20, 40, 28, 12])[0]):
            cat = rng.choices(names, weights)[0]
            lo, hi, _, texts = PROFILE[cat]
            amount = round(rng.triangular(lo, hi, lo + (hi - lo) * .25) / 10) * 10
            rows.append((amount, cat, day.isoformat(), rng.choice(texts)))
        day += timedelta(days=1)
    df = pd.DataFrame(rows, columns=["amount", "category", "spent_on", "description"])
    df.insert(0, "id", range(1, len(df) + 1))
    return df
