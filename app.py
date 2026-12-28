import html
import random
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from ai_assistant import get_ai_insights
from database import init_db, add_expense, get_expenses, update_expense, delete_expense
from demo_data import generate

COLS = ["id", "amount", "category", "spent_on", "description"]
CATEGORIES = ["Food", "Transport", "Education", "Shopping", "Bills", "Health", "Entertainment", "Other"]
COLORS = dict(zip(CATEGORIES, ["#fbbf24", "#38bdf8", "#a78bfa", "#fb7185", "#2dd4bf", "#4ade80", "#f472b6", "#94a3b8"]))
SAMPLE = Path(__file__).with_name("demo_expenses.csv")

st.set_page_config(page_title="PaisaPilot | Expense Tracker", page_icon="💸", layout="wide")

# Dark theme, set here so no config.toml is needed
THEME = {"theme.base": "dark", "theme.primaryColor": "#8b5cf6", "theme.backgroundColor": "#0d0f1e",
         "theme.secondaryBackgroundColor": "#1b1e3a", "theme.textColor": "#eef0ff"}
if any(st.get_option(k) != v for k, v in THEME.items()):
    for k, v in THEME.items():
        st._config.set_option(k, v)
    st.rerun()

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&display=swap');
.stApp {background:radial-gradient(900px 500px at 85% -5%,rgba(139,92,246,.28),transparent 65%),radial-gradient(700px 500px at 10% 100%,rgba(45,212,191,.16),transparent 65%),#0d0f1e;}
header[data-testid="stHeader"] {background:transparent;}
h1,h2,h3,.big {font-family:'Bricolage Grotesque',sans-serif; letter-spacing:-.01em;}
.block-container {max-width:1180px; padding-top:3.5rem;}
section[data-testid="stSidebar"] {background:#12142a; border-right:1px solid #2a2e52;}
.summary {background:linear-gradient(120deg,#5b21b6,#7c3aed 45%,#0d9488); color:#fff; border-radius:24px; padding:30px 34px; margin-bottom:18px; box-shadow:0 18px 50px rgba(124,58,237,.35);}
.summary .big {font-size:clamp(2.4rem,7vw,4.2rem); font-weight:700; line-height:1.15;}
.row {display:flex; justify-content:space-between; gap:12px; padding:12px 14px; margin-bottom:8px; background:#171a33; border-radius:12px; border-left:4px solid #8b5cf6;}
.row small {display:block; color:#9aa0c3;}
div[data-testid="stMetric"], div[data-testid="stForm"] {background:rgba(27,30,58,.85); border:1px solid #2f3461; border-radius:16px; padding:18px;}
div[data-testid="stMetric"] {border-top:3px solid #2dd4bf;}
.stButton>button, .stFormSubmitButton>button {border-radius:12px; font-weight:700;}
</style>""", unsafe_allow_html=True)


def money(v):
    return f"Rs. {float(v):,.0f}"


def load_demo(source):
    if source == "Sample dataset" and SAMPLE.exists():
        d = pd.read_csv(SAMPLE)
        dates = pd.to_datetime(d["spent_on"])
        # Shift so the sample always ends today and "this month" is never empty
        d["spent_on"] = (dates + (pd.Timestamp(date.today()) - dates.max())).dt.strftime("%Y-%m-%d")
        return d
    return generate(months=6, seed=random.randrange(10**6))


# ---------- Sidebar ----------
st.sidebar.title("💸 PaisaPilot")
page = st.sidebar.radio("Go to", ["Overview", "Transactions", "AI Money Coach", "About"])
st.sidebar.divider()
demo = st.sidebar.toggle("Demo mode", help="Use made-up data. Your saved records are not touched.")

if demo:
    source = st.sidebar.radio("Demo data", ["Sample dataset", "Random synthetic"])
    again = st.sidebar.button("Reset demo data", use_container_width=True)
    if again or st.session_state.get("source") != source:
        st.session_state.source = source
        st.session_state.demo_df = load_demo(source)
    data = st.session_state.demo_df
else:
    init_db()
    data = pd.DataFrame(get_expenses() or [], columns=COLS)
    st.sidebar.caption("Records are stored in a local SQLite database.")

df = data.copy()
df["spent_on"] = pd.to_datetime(df["spent_on"], errors="coerce")
df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
df["description"] = df["description"].fillna("")
df = df.sort_values(["spent_on", "id"], ascending=False)


# ---------- Writes go to the session in demo mode, to SQLite otherwise ----------
def save_new(amount, category, day, text):
    if demo:
        d = st.session_state.demo_df
        new_id = 1 if d.empty else int(d["id"].max()) + 1
        st.session_state.demo_df = pd.concat([d, pd.DataFrame([[new_id, amount, category, day, text]], columns=COLS)], ignore_index=True)
    else:
        add_expense(amount, category, day, text)


def save_edit(i, amount, category, day, text):
    if demo:
        d = st.session_state.demo_df
        d.loc[d["id"] == i, COLS[1:]] = [amount, category, day, text]
    else:
        update_expense(i, amount, category, day, text)


def remove(i):
    if demo:
        d = st.session_state.demo_df
        st.session_state.demo_df = d[d["id"] != i]
    else:
        delete_expense(i)


def done(message):
    st.session_state.flash = message
    st.rerun()


if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"), icon="✅")
if demo:
    st.info("Demo mode: everything here is made-up data. Changes are not saved.")

# ---------- Pages ----------
if page == "Overview":
    st.title("Where your money went")
    if df.empty:
        st.info("No expenses yet. Add one in Transactions, or turn on Demo mode in the sidebar.")
    else:
        today = pd.Timestamp(date.today())
        start = today.replace(day=1)
        month = df[df["spent_on"].between(start, today)]
        prev_start = start - pd.DateOffset(months=1)
        prev_end = min(today - pd.DateOffset(months=1), start - pd.Timedelta(days=1))
        prev = df[df["spent_on"].between(prev_start, prev_end)]["amount"].sum()
        now = month["amount"].sum()
        if prev:
            change = (now - prev) / prev * 100
            note = f"{abs(change):.0f}% {'more' if change > 0 else 'less'} than the same days last month"
        else:
            note = "No spending last month to compare with"
        st.markdown(f'<div class="summary">Spent in {today:%B}<div class="big">{money(now)}</div>{note}</div>', unsafe_allow_html=True)

        a, b, c = st.columns(3)
        a.metric("All-time total", money(df["amount"].sum()))
        b.metric("Transactions", f"{len(df):,}")
        c.metric("Average expense", money(df["amount"].mean()))

        left, right = st.columns([1.3, 1])
        with left:
            st.subheader("By category")
            period = st.radio("Period", ["This month", "All time"], horizontal=True, label_visibility="collapsed")
            chosen = month if period == "This month" else df
            if chosen.empty:
                st.caption("Nothing recorded this month yet.")
            else:
                cat = chosen.groupby("category", as_index=False)["amount"].sum().sort_values("amount")
                fig = px.bar(cat, x="amount", y="category", orientation="h", color="category", color_discrete_map=COLORS, text_auto=",.0f")
                fig.update_layout(showlegend=False, xaxis_title="PKR", yaxis_title="", margin=dict(t=5, b=5, l=5, r=5), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, use_container_width=True)
        with right:
            st.subheader("Recent")
            for r in df.head(6).itertuples():
                when = f"{r.spent_on:%d %b}" if pd.notna(r.spent_on) else "No date"
                st.markdown(f'<div class="row"><div>{html.escape(str(r.description) or str(r.category))}<small>{html.escape(str(r.category))}, {when}</small></div><b>{money(r.amount)}</b></div>', unsafe_allow_html=True)

        st.subheader("Month by month")
        trend = df.dropna(subset=["spent_on"])
        trend = trend.groupby(trend["spent_on"].dt.to_period("M"))["amount"].sum()
        fig = px.bar(x=trend.index.strftime("%b %Y"), y=trend.values, color_discrete_sequence=["#8b5cf6"])
        fig.update_layout(xaxis_title="", yaxis_title="PKR", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

elif page == "Transactions":
    st.title("Transactions")
    add_tab, list_tab, edit_tab = st.tabs(["Add", "History", "Edit or delete"])
    with add_tab:
        with st.form("add", clear_on_submit=True):
            c1, c2 = st.columns(2)
            amount = c1.number_input("Amount (PKR)", min_value=1.0, value=None, placeholder="500")
            category = c2.selectbox("Category", CATEGORIES)
            day = c1.date_input("Date", value=date.today())
            text = c2.text_input("Description", placeholder="Lunch with friends")
            if st.form_submit_button("Save expense", type="primary", use_container_width=True):
                if amount is None:
                    st.error("Enter an amount first.")
                else:
                    save_new(amount, category, day.isoformat(), text.strip())
                    done("Expense saved")
    with list_tab:
        f1, f2 = st.columns(2)
        pick = f1.multiselect("Categories", sorted(df["category"].dropna().unique()))
        query = f2.text_input("Search description")
        view = df[df["category"].isin(pick)] if pick else df
        if query:
            view = view[view["description"].str.contains(query, case=False, regex=False)]
        st.caption(f"{len(view)} expenses, {money(view['amount'].sum())}")
        st.dataframe(view[COLS], hide_index=True, use_container_width=True, column_config={
            "id": "ID", "category": "Category", "description": "Description",
            "amount": st.column_config.NumberColumn("Amount (PKR)", format="%.0f"),
            "spent_on": st.column_config.DateColumn("Date", format="DD MMM YYYY")})
        st.download_button("Download as CSV", view[COLS].to_csv(index=False), "expenses.csv", "text/csv")
    with edit_tab:
        if df.empty:
            st.info("Nothing to edit yet.")
        else:
            labels = {int(r.id): f"#{r.id}  {r.category}, {money(r.amount)}, {r.description}" for r in df.itertuples()}
            i = st.selectbox("Choose an expense", list(labels), format_func=labels.get)
            r = df[df["id"] == i].iloc[0]
            options = CATEGORIES if r["category"] in CATEGORIES else CATEGORIES + [r["category"]]
            with st.form(f"edit_{i}"):
                amount = st.number_input("Amount (PKR)", min_value=1.0, value=max(float(r["amount"]), 1.0))
                category = st.selectbox("Category", options, index=options.index(r["category"]))
                day = st.date_input("Date", value=r["spent_on"].date() if pd.notna(r["spent_on"]) else date.today())
                text = st.text_input("Description", value=r["description"])
                sure = st.checkbox("I want to delete this expense")
                x, y = st.columns(2)
                if x.form_submit_button("Save changes", type="primary"):
                    save_edit(i, amount, category, day.isoformat(), text.strip())
                    done("Changes saved")
                if y.form_submit_button("Delete expense"):
                    if sure:
                        remove(i)
                        done("Expense deleted")
                    else:
                        st.warning("Tick the box to confirm deleting.")

elif page == "AI Money Coach":
    st.title("AI Money Coach")
    st.write("Get a plain-language summary of your spending. Amounts, categories, dates and descriptions are passed to the assistant.")
    if df.empty:
        st.info("Add a few expenses or turn on Demo mode first.")
    elif st.button("Analyse my spending", type="primary"):
        with st.spinner("Looking through your expenses..."):
            records = df[COLS[1:]].assign(spent_on=df["spent_on"].dt.strftime("%Y-%m-%d")).to_dict("records")
            st.markdown(get_ai_insights(records))
    st.caption("AI suggestions can be wrong. Check the numbers against your records.")

else:
    st.title("About PaisaPilot")
    st.write("A student-built expense tracker using Streamlit, SQLite, Plotly and an optional Groq-powered AI assistant.")
    st.info("This app stores transactions in a local SQLite database. Do not enter passwords or card numbers.")
