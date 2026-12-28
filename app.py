import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date
from database import init_db, add_expense, get_expenses, update_expense, delete_expense, get_summary
from ai_assistant import get_ai_insights

st.set_page_config(page_title="PaisaPilot | Expense Tracker", page_icon="💸", layout="wide")

# Polished styling with lightweight transitions and responsive layout.
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#172033; --muted:#718096; --line:#e8edf4; --brand:#635bff; --mint:#dff8ef; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:linear-gradient(135deg,#f7f8ff 0%,#f8fbff 52%,#f3fbf8 100%); color:var(--ink); }
.block-container { max-width:1280px; padding-top:2rem; padding-bottom:3rem; }
.hero { padding:28px 32px; border-radius:24px; color:white; background:linear-gradient(115deg,#25265e,#635bff 58%,#20b99a); box-shadow:0 18px 45px rgba(65,70,170,.18); margin-bottom:22px; }
.hero h1 {font-family:Manrope,sans-serif; font-size:2.2rem; font-weight:800; margin:0;}
.hero p {opacity:.88; margin:.45rem 0 0 0;}
.metric-card {background:rgba(255,255,255,.88); border:1px solid var(--line); border-radius:18px; padding:19px 20px; box-shadow:0 7px 24px rgba(25,35,70,.045); transition:transform .22s ease,box-shadow .22s ease;}
.metric-card:hover {transform:translateY(-4px);box-shadow:0 14px 30px rgba(25,35,70,.10);}
.metric-label {color:#78849a;font-size:.82rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;}
.metric-value {font-family:Manrope,sans-serif;font-size:1.8rem;font-weight:800;color:#202943;margin-top:7px;}
div[data-testid="stForm"] {background:white;border:1px solid var(--line);padding:20px;border-radius:18px;}
.stButton>button {border-radius:12px;font-weight:700;transition:all .2s ease;}
.stButton>button:hover {transform:translateY(-2px);box-shadow:0 7px 16px rgba(99,91,255,.18);}
section[data-testid="stSidebar"] {background:#fff;border-right:1px solid var(--line);}
h2,h3 {font-family:Manrope,sans-serif;}
div[data-testid="stDataFrame"] {border-radius:16px;overflow:hidden;}
.small-note {color:#77839a;font-size:.85rem;}
</style>
""", unsafe_allow_html=True)

init_db()
st.sidebar.markdown("## 💸 PaisaPilot")
st.sidebar.caption("A clearer view of your money")
page = st.sidebar.radio("Navigate", ["Overview", "Transactions", "AI Money Coach", "About"])
st.sidebar.divider()
st.sidebar.caption("Your records are stored in a local SQLite database.")

def money(v):
    return f"Rs. {float(v or 0):,.2f}"

def metric(label, value, hint):
    st.markdown(f"""<div class="metric-card"><div class="metric-label">{label}</div>
    <div class="metric-value">{value}</div><div class="small-note">{hint}</div></div>""", unsafe_allow_html=True)

st.markdown("""<div class="hero"><h1>Good money habits start here. ✨</h1>
<p>Track spending, spot patterns, and make more confident everyday decisions.</p></div>""", unsafe_allow_html=True)

all_rows = get_expenses()
df = pd.DataFrame(all_rows, columns=["id","amount","category","spent_on","description"]) if all_rows else pd.DataFrame(columns=["id","amount","category","spent_on","description"])
if not df.empty:
    df["spent_on"] = pd.to_datetime(df["spent_on"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    df = df.sort_values("spent_on", ascending=False)

if page == "Overview":
    today = date.today()
    month_start = today.replace(day=1)
    month_df = df[df["spent_on"].dt.date >= month_start] if not df.empty else df
    total = float(df["amount"].sum()) if not df.empty else 0
    monthly = float(month_df["amount"].sum()) if not month_df.empty else 0
    count = len(df)
    average = total/count if count else 0
    cols = st.columns(4)
    for col, args in zip(cols, [
        ("Total spent",money(total),"Across all recorded transactions"),
        ("This month",money(monthly),"From the first day of this month"),
        ("Transactions",f"{count:,}","Expenses recorded so far"),
        ("Average expense",money(average),"Average per transaction")]):
        with col: metric(*args)
    st.write("")
    left,right = st.columns([1.35,1])
    with left:
        st.subheader("Spending by category")
        if df.empty:
            st.info("Your chart will appear after you add your first expense.")
        else:
            cat = df.groupby("category",as_index=False)["amount"].sum().sort_values("amount",ascending=False)
            fig = px.pie(cat, names="category", values="amount", hole=.62,
                         color_discrete_sequence=px.colors.qualitative.Pastel)
            fig.update_layout(margin=dict(t=10,b=10,l=5,r=5),legend_title_text="",paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig,use_container_width=True)
    with right:
        st.subheader("Recent activity")
        if df.empty: st.info("No transactions yet. Add one from the Transactions page.")
        else:
            for _,r in df.head(5).iterrows():
                st.markdown(f"""<div class="metric-card" style="padding:12px 15px;margin-bottom:9px">
                <b>{r['category']}</b><span style="float:right;font-weight:800">{money(r['amount'])}</span>
                <div class="small-note">{r['spent_on'].strftime('%d %b %Y') if pd.notna(r['spent_on']) else ''} · {r['description']}</div></div>""",unsafe_allow_html=True)
    st.subheader("Monthly spending trend")
    if df.empty: st.caption("Add transactions to see your spending trend.")
    else:
        trend=df.dropna(subset=["spent_on"]).assign(month=lambda x:x["spent_on"].dt.to_period("M").astype(str)).groupby("month",as_index=False)["amount"].sum()
        fig=px.bar(trend,x="month",y="amount",text_auto=".2s",color_discrete_sequence=["#635bff"])
        fig.update_layout(xaxis_title="",yaxis_title="Amount (PKR)",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig,use_container_width=True)

elif page == "Transactions":
    st.subheader("Add a transaction")
    with st.form("add_expense_form",clear_on_submit=True):
        c1,c2=st.columns(2)
        amount=c1.number_input("Amount (PKR)",min_value=1.0,step=50.0,format="%.2f")
        category=c2.selectbox("Category",["Food","Transport","Education","Shopping","Bills","Health","Entertainment","Other"])
        spent_on=st.date_input("Date",value=date.today())
        description=st.text_input("Description",placeholder="e.g. Lunch with friends")
        submitted=st.form_submit_button("＋ Save expense",use_container_width=True)
        if submitted:
            add_expense(amount,category,spent_on.isoformat(),description.strip())
            st.success("Expense saved. Your dashboard is up to date.")
            st.rerun()
    st.divider()
    st.subheader("Your transactions")
    if df.empty: st.info("No expenses yet.")
    else:
        f1,f2=st.columns(2)
        categories=["All"]+sorted(df["category"].dropna().unique().tolist())
        chosen=f1.selectbox("Filter category",categories)
        search=f2.text_input("Search description")
        view=df.copy()
        if chosen!="All": view=view[view["category"]==chosen]
        if search: view=view[view["description"].str.contains(search,case=False,na=False)]
        st.dataframe(view[["id","spent_on","category","description","amount"]].rename(columns={"id":"ID","spent_on":"Date","category":"Category","description":"Description","amount":"Amount (PKR)"}),use_container_width=True,hide_index=True)
        st.caption("Edit or delete a transaction by its ID.")
        with st.expander("Manage a transaction"):
            selected=st.number_input("Transaction ID",min_value=1,step=1)
            record=next((r for r in all_rows if r[0]==selected),None)
            if record:
                with st.form("edit_form"):
                    new_amount=st.number_input("Amount",min_value=1.0,value=float(record[1]))
                    new_cat=st.text_input("Category",value=record[2])
                    new_date=st.date_input("Date",value=date.fromisoformat(record[3]))
                    new_desc=st.text_input("Description",value=record[4] or "")
                    a,b=st.columns(2)
                    save=a.form_submit_button("Update")
                    remove=b.form_submit_button("Delete")
                    if save:
                        update_expense(selected,new_amount,new_cat,new_date.isoformat(),new_desc)
                        st.success("Transaction updated."); st.rerun()
                    if remove:
                        delete_expense(selected); st.success("Transaction deleted."); st.rerun()
            else: st.caption("Enter an existing transaction ID to edit or delete it.")

elif page == "AI Money Coach":
    st.subheader("Your personal spending assistant")
    st.write("Ask for a plain-language summary of your spending. The AI receives transaction totals and categories, not your API key.")
    if df.empty:
        st.info("Add a few expenses first, then ask the AI Money Coach to analyse them.")
    else:
        if st.button("✨ Analyse my spending",type="primary"):
            with st.spinner("Preparing your spending insights..."):
                result=get_ai_insights(df[["amount","category","spent_on","description"]].to_dict("records"))
            st.markdown(result)
        st.caption("AI suggestions are educational and may be inaccurate. Check calculations against your records.")

else:
    st.subheader("About PaisaPilot")
    st.write("PaisaPilot is a student-built personal expense tracker using Streamlit, Python, SQLite, Plotly and an optional Groq-powered AI assistant.")
    st.info("Privacy: this demo stores transactions in the app's SQLite database. Do not enter bank passwords, card numbers or other sensitive information.")
