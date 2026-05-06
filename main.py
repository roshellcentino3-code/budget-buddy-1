import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
import hashlib, os, binascii
import matplotlib.pyplot as plt

# 🔥 FORCE CLEAN MATPLOTLIB THEME
plt.style.use("default")

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="BudgetBuddy", page_icon="💰", layout="wide")

# ---------------- THEME MANAGER & BACKGROUND ----------------
text_color = "black"
content_bg_color = "rgba(255, 255, 255, 1.0)"
input_bg = "#ffffff"
metric_bg = "#fff9c4"

st.markdown(f"""
<style>

/* GLOBAL TEXT COLOR */
html, body, [class*="css"]  {{
    color: {text_color} !important;
}}

/* APP BACKGROUND - FORCE WHITE */
.stApp {{
    background-color: #ffffff !important;
    color: {text_color} !important;
}}

/* SIDEBAR */
section[data-testid="stSidebar"] {{
    background-color: #fff9c4 !important;
    color: {text_color} !important;
}}

/* TEXT */
p, span, label, div, h1, h2, h3, h4, h5, h6 {{
    color: {text_color} !important;
}}

/* SIDEBAR TEXT OVERRIDE FOR READABILITY */
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label {{
    color: {text_color} !important;
}}

/* SIDEBAR TITLE */
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] .css-10trblm, [data-testid="stSidebar"] .css-1aegept {{
    font-size: 1.4rem !important;
}}

/* LARGE BUDGETBUDDY HEADER SIZE */
.large-header {{
    font-size: 2.8rem !important;
    text-align: center;
    font-weight: bold;
    margin-bottom: 20px;
    width: 100%;
}}

.centered-header {{
    text-align: center;
    font-weight: bold;
    margin-bottom: 20px;
    width: 100%;
}}

/* BUTTONS */
.stButton>button {{
    background-color: #fbc02d;
    color: black !important;
    border-radius: 10px;
    font-weight: bold;
    border: none;
}}

.stButton>button:hover {{
    background-color: #fdd835;
}}

/* SHORTENED INPUTS FOR LANDSCAPE */
div[data-testid="stDateInput"], div[data-testid="stTextInput"], div[data-testid="stNumberInput"] {{
    max-width: 250px !important;
}}

input, textarea {{
    background-color: {input_bg} !important;
    color: {text_color} !important;
    border: 1px solid #cccccc;
    max-width: 250px !important;
}}

/* METRICS */
[data-testid="stMetric"] {{
    background-color: {metric_bg} !important;
    padding: 12px;
    border-radius: 12px;
    color: {text_color} !important;
    border: 1px solid #fbc02d;
}}

/* TABLE */
th, td {{
    color: {text_color} !important;
}}

/* EXCEL-LIKE GRID STYLES */
.excel-header {{
    background-color: #f1f3f5;
    font-weight: bold;
    padding: 8px;
    border-bottom: 2px solid #cbd5e1;
}}

.excel-row {{
    border-bottom: 1px solid #e2e8f0;
    padding: 8px 0px;
    display: flex;
    align-items: center;
}}

.excel-row:hover {{
    background-color: #f8fafc;
}}

/* CHART AREA FIXES */
[data-testid="stVegaLiteChart"] {{
    background-color: transparent !important;
    border: none !important;
}}

</style>
""", unsafe_allow_html=True)

# ---------------- DATABASE ----------------
conn = sqlite3.connect("expenses.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    date TEXT,
    item TEXT,
    category TEXT,
    amount REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS incomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    date TEXT,
    source TEXT,
    amount REAL
)
""")
conn.commit()


# ---------------- SECURITY ----------------
def hash_password(password, salt=None):
    if not salt:
        salt = os.urandom(16)
    pwdhash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
    return binascii.hexlify(salt + pwdhash[16:] + pwdhash).decode()


def verify_password(stored_password, provided_password):
    data = binascii.unhexlify(stored_password.encode())
    salt = data[:16]
    stored_hash = data[16:]
    pwdhash = hashlib.pbkdf2_hmac('sha256', provided_password.encode(), salt, 100000)
    return pwdhash == stored_hash


# ---------------- FUNCTIONS ----------------
def add_expense(user, date, item, category, amount):
    cursor.execute(
        "INSERT INTO expenses (username, date, item, category, amount) VALUES (?, ?, ?, ?, ?)",
        (user, date, item, category, amount)
    )
    conn.commit()


def add_income(user, date, source, amount):
    cursor.execute(
        "INSERT INTO incomes (username, date, source, amount) VALUES (?, ?, ?, ?)",
        (user, date, source, amount)
    )
    conn.commit()


def get_expenses(user):
    return pd.read_sql(
        "SELECT * FROM expenses WHERE username=?",
        conn,
        params=(user,)
    )


def get_incomes(user):
    return pd.read_sql(
        "SELECT * FROM incomes WHERE username=?",
        conn,
        params=(user,)
    )


def delete_expense(expense_id, user):
    cursor.execute(
        "DELETE FROM expenses WHERE id=? AND username=?",
        (expense_id, user)
    )
    conn.commit()


def delete_income(income_id, user):
    cursor.execute(
        "DELETE FROM incomes WHERE id=? AND username=?",
        (income_id, user)
    )
    conn.commit()


# ---------------- SESSION ----------------
if "user" not in st.session_state:
    st.session_state.user = None

# ---------------- LOGIN ----------------
if not st.session_state.user:
    left_space, center_column, right_space = st.columns([1, 4, 1])

    with center_column:
        st.markdown("<h1 class='large-header'>BudgetBuddy</h1>", unsafe_allow_html=True)
        st.subheader("Sign In or Register")

        # Placed horizontally with original length constraints intact
        log_col1, log_col2 = st.columns(2)
        with log_col1:
            username = st.text_input("Username")
        with log_col2:
            password = st.text_input("Password", type="password")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("Register", use_container_width=True):
                try:
                    cursor.execute(
                        "INSERT INTO users VALUES (?, ?)",
                        (username, hash_password(password))
                    )
                    conn.commit()
                    st.success("Registered!")
                except:
                    st.error("Username already exists")

        with col2:
            if st.button("Login", use_container_width=True):
                user = cursor.execute(
                    "SELECT * FROM users WHERE username=?",
                    (username,)
                ).fetchone()

                if user and verify_password(user[1], password):
                    st.session_state.user = username
                    st.rerun()
                else:
                    st.error("Invalid login")

# ---------------- MAIN APP ----------------
else:
    with st.sidebar:
        st.markdown("### BudgetBuddy")
        st.write(f"Logged in as {st.session_state.user}")

        menu = st.radio(
            "Menu",
            ["Add Expense", "Income", "View Expenses", "Analytics", "Logout"]
        )

    # ---------------- ADD EXPENSE ----------------
    if menu == "Add Expense":
        st.markdown("<h2 class='centered-header'>Add Expense</h2>", unsafe_allow_html=True)

        # Retrieve expenses and incomes for checking current balance limits
        expenses_df = get_expenses(st.session_state.user)
        income_df = get_incomes(st.session_state.user)

        total_income = income_df['amount'].sum() if not income_df.empty else 0.0
        total_expense = expenses_df['amount'].sum() if not expenses_df.empty else 0.0
        current_balance = total_income - total_expense

        _, center_panel, _ = st.columns([1, 6, 1])

        with center_panel:
            # Display current balance on the expense page
            st.info(f"Your current available balance is: ₱ {current_balance:.2f}")

            col1, col2 = st.columns(2)

            with col1:
                date = st.date_input("Date", datetime.now())
                item = st.text_input("Item")

            with col2:
                category = st.text_input("Category")
                amount = st.number_input("Amount", min_value=0.0)

            if st.button("Add Expense", use_container_width=True):
                if item and category:
                    # Validate if current balance is enough to cover the expense
                    if amount > current_balance:
                        st.error("❌ Expense exceeds your current balance! Transaction canceled.")
                    else:
                        add_expense(st.session_state.user, str(date), item, category, amount)
                        st.success("Added Expense Successfully!")

    # ---------------- INCOME ----------------
    elif menu == "Income":
        st.markdown("<h2 class='centered-header'>Income & Total Balance</h2>", unsafe_allow_html=True)

        expenses_df = get_expenses(st.session_state.user)
        income_df = get_incomes(st.session_state.user)

        total_income = income_df['amount'].sum() if not income_df.empty else 0.0
        total_expense = expenses_df['amount'].sum() if not expenses_df.empty else 0.0
        current_balance = total_income - total_expense

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Income", f"₱ {total_income:.2f}")
        with col2:
            st.metric("Total Expenses", f"₱ {total_expense:.2f}")
        with col3:
            st.metric("Current Balance", f"₱ {current_balance:.2f}")

        st.markdown("---")

        st.subheader("Deposit New Income")

        col1, col2 = st.columns(2)
        with col1:
            inc_date = st.date_input("Income Date", datetime.now(), key="inc_date")
            inc_source = st.text_input("Source/Description", key="inc_source")
        with col2:
            inc_amount = st.number_input("Amount", min_value=0.0, key="inc_amount")

        if st.button("Deposit Income", use_container_width=True):
            if inc_source:
                add_income(st.session_state.user, str(inc_date), inc_source, inc_amount)
                st.success("Income deposited successfully!")
                st.rerun()

        st.markdown("### Deposit History")
        if not income_df.empty:
            h_cols = st.columns([1, 2, 3, 2, 1])
            h_cols[0].markdown("<div class='excel-header'>#</div>", unsafe_allow_html=True)
            h_cols[1].markdown("<div class='excel-header'>Date</div>", unsafe_allow_html=True)
            h_cols[2].markdown("<div class='excel-header'>Source</div>", unsafe_allow_html=True)
            h_cols[3].markdown("<div class='excel-header'>Amount</div>", unsafe_allow_html=True)
            h_cols[4].markdown("<div class='excel-header'>Delete</div>", unsafe_allow_html=True)

            for i, (_, row) in enumerate(income_df.iterrows(), start=1):
                d_cols = st.columns([1, 2, 3, 2, 1])

                with d_cols[0]:
                    st.write(f"<div class='excel-row'>{i}</div>", unsafe_allow_html=True)
                with d_cols[1]:
                    st.write(f"<div class='excel-row'>{row['date']}</div>", unsafe_allow_html=True)
                with d_cols[2]:
                    st.write(f"<div class='excel-row'>{row['source']}</div>", unsafe_allow_html=True)
                with d_cols[3]:
                    st.write(f"<div class='excel-row'>₱ {row['amount']:.2f}</div>", unsafe_allow_html=True)

                with d_cols[4]:
                    if st.button("🗑️", key=f"del_inc{row['id']}"):
                        delete_income(row['id'], st.session_state.user)
                        st.success("Record deleted!")
                        st.rerun()

                st.markdown("<hr style='margin: 0px 0; border: 0; border-top: 1px solid #e2e8f0;'>",
                            unsafe_allow_html=True)
        else:
            st.info("No income records found.")

    # ---------------- VIEW ----------------
    elif menu == "View Expenses":
        st.header("Your Expenses")

        df = get_expenses(st.session_state.user)

        if df.empty:
            st.info("No expenses yet.")
            st.stop()

        st.markdown(f"""
        <div style="background-color:{content_bg_color}; padding:20px; border-radius:15px; margin-bottom: 20px;">
        """, unsafe_allow_html=True)

        st.metric("Total Spent", f"{df['amount'].sum():.2f}")

        st.markdown("### Records")

        header = st.columns([1, 2, 2, 2, 2, 1, 1])
        header[0].markdown("<div class='excel-header'>#</div>", unsafe_allow_html=True)
        header[1].markdown("<div class='excel-header'>Date</div>", unsafe_allow_html=True)
        header[2].markdown("<div class='excel-header'>Item</div>", unsafe_allow_html=True)
        header[3].markdown("<div class='excel-header'>Category</div>", unsafe_allow_html=True)
        header[4].markdown("<div class='excel-header'>Amount</div>", unsafe_allow_html=True)
        header[5].markdown("<div class='excel-header'>Edit</div>", unsafe_allow_html=True)
        header[6].markdown("<div class='excel-header'>Delete</div>", unsafe_allow_html=True)

        for i, (_, row) in enumerate(df.iterrows(), start=1):
            cols = st.columns([1, 2, 2, 2, 2, 1, 1])

            with cols[0]:
                st.write(f"<div class='excel-row'>{i}</div>", unsafe_allow_html=True)
            with cols[1]:
                st.write(f"<div class='excel-row'>{row['date']}</div>", unsafe_allow_html=True)
            with cols[2]:
                st.write(f"<div class='excel-row'>{row['item']}</div>", unsafe_allow_html=True)
            with cols[3]:
                st.write(f"<div class='excel-row'>{row['category']}</div>", unsafe_allow_html=True)
            with cols[4]:
                st.write(f"<div class='excel-row'>₱ {row['amount']:.2f}</div>", unsafe_allow_html=True)

            with cols[5]:
                if st.button("✏️", key=f"edit{row['id']}"):
                    st.session_state.edit_id = row["id"]

            with cols[6]:
                if st.button("🗑️", key=f"del{row['id']}"):
                    delete_expense(row["id"], st.session_state.user)
                    st.success("Deleted!")
                    st.rerun()

            st.markdown("<hr style='margin: 0px 0; border: 0; border-top: 1px solid #e2e8f0;'>", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    # ---------------- ANALYTICS ----------------
    elif menu == "Analytics":
        st.header("Analytics")

        df = get_expenses(st.session_state.user)

        if not df.empty:
            df["date"] = pd.to_datetime(df["date"])
            df["month"] = df["date"].dt.to_period("M").astype(str)

            st.markdown("""
            <div style="
                background-color:#fff9c4;
                padding:15px;
                border-radius:12px;
                margin-bottom:20px;
                color:black;
            ">
            This section helps you understand your spending patterns clearly.
            </div>
            """, unsafe_allow_html=True)

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Spending by Category")
                st.bar_chart(df.groupby("category")["amount"].sum())

            with col2:
                st.subheader("Category Distribution")

                pie_data = df.groupby("category")["amount"].sum()

                st.markdown(f"""
                <div style="background-color:transparent; padding:0; margin:0;">
                """, unsafe_allow_html=True)

                fig, ax = plt.subplots()

                fig.patch.set_facecolor("white")
                ax.set_facecolor("white")

                ax.pie(pie_data, labels=pie_data.index, autopct='%1.1f%%')

                for text in ax.texts:
                    text.set_color("black")

                st.pyplot(fig)
                st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("---")

            st.subheader("Monthly Spending Trend")
            st.line_chart(df.groupby("month")["amount"].sum())

        else:
            st.info("No data yet.")

    # ---------------- LOGOUT ----------------
    elif menu == "Logout":
        st.session_state.user = None
        st.rerun()