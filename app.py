import streamlit as st
import sqlite3
import hashlib
import secrets
import pickle
import pandas as pd
import time
from datetime import datetime

# =====================================
# PAGE CONFIG
# =====================================

st.set_page_config(
    page_title="SpamShield AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB_NAME = "spamshield.db"


# =====================================
# DATABASE
# =====================================

def get_connection():
    return sqlite3.connect(DB_NAME)


def create_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            date TEXT,
            message TEXT,
            result TEXT,
            probability REAL
        )
    """)

    conn.commit()
    conn.close()


create_database()


# =====================================
# PASSWORD SECURITY
# =====================================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        200000
    ).hex()

    return hashed, salt


def register_user(username, password):

    conn = get_connection()
    cursor = conn.cursor()

    hashed, salt = hash_password(password)

    try:
        cursor.execute(
            "INSERT INTO users (username, password, salt) VALUES (?, ?, ?)",
            (username, hashed, salt)
        )

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def login_user(username, password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT password, salt FROM users WHERE username = ?",
        (username,)
    )

    user = cursor.fetchone()
    conn.close()

    if user is None:
        return False

    stored_password, salt = user
    entered_password, _ = hash_password(password, salt)

    return secrets.compare_digest(
        stored_password,
        entered_password
    )


# =====================================
# LOAD ML MODEL
# =====================================

@st.cache_resource
def load_model():

    with open("spam_model.pkl", "rb") as f:
        model = pickle.load(f)

    with open("vectorizer.pkl", "rb") as f:
        vectorizer = pickle.load(f)

    return model, vectorizer


# =====================================
# SESSION STATE
# =====================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "last_result" not in st.session_state:
    st.session_state.last_result = None


# =====================================
# BEAUTIFUL CSS
# =====================================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #090d1b, #15132b);
    color: white;
}

.block-container {
    padding-top: 2rem;
    max-width: 1250px;
}

[data-testid="stSidebar"] {
    background: #111a30;
    border-right: 1px solid #334155;
}

.brand {
    font-size: 32px;
    font-weight: 900;
    color: #67e8f9;
    letter-spacing: 2px;
}

.hero {
    font-size: 43px;
    font-weight: 900;
    color: #f8fafc;
}

.subtitle {
    font-size: 17px;
    color: #a5b4fc;
}

.login-card {
    background: linear-gradient(145deg, #192844, #17152e);
    border: 1px solid #5362a0;
    border-radius: 22px;
    padding: 30px;
}

.stTextInput input {
    background: #101b30 !important;
    color: white !important;
    border: 1px solid #5362a0 !important;
    border-radius: 10px !important;
}

.stTextArea textarea {
    background: #101b30 !important;
    color: white !important;
    border-radius: 12px !important;
}

.stButton button {
    background: linear-gradient(90deg, #06b6d4, #8b5cf6);
    color: white;
    border: none;
    border-radius: 12px;
    font-weight: bold;
    min-height: 45px;
}

.stButton button:hover {
    border: 1px solid #67e8f9;
    color: white;
}

.card {
    background: linear-gradient(145deg, #1b2943, #151b30);
    border: 1px solid #344966;
    padding: 23px;
    border-radius: 18px;
    text-align: center;
}

.card h2 {
    color: #67e8f9;
}

.card p {
    color: #cbd5e1;
}

.footer {
    text-align: center;
    color: #64748b;
    padding: 25px;
}

</style>
""", unsafe_allow_html=True)


# =====================================
# LOGIN / SIGN UP PAGE
# =====================================

if not st.session_state.logged_in:

    st.markdown("<br><br>", unsafe_allow_html=True)

    left, right = st.columns([1.1, 1])

    with left:

        st.markdown(
            '<div class="brand">🛡️ SPAMSHIELD AI</div>',
            unsafe_allow_html=True
        )

        st.markdown("<br>", unsafe_allow_html=True)

        st.markdown(
            '<div class="hero">Your Inbox.<br>Your Security.</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="subtitle">'
            'Smart AI-powered spam detection system.'
            '</div>',
            unsafe_allow_html=True
        )

        st.markdown("<br>", unsafe_allow_html=True)

        st.info("🔐 Secure Login System")

        st.success("🤖 AI Powered Spam Detection")

        st.info("✨ Smart Message Analysis")

        st.markdown(
            "<br><br>💜 Stay Smart. Stay Safe.",
            unsafe_allow_html=True
        )

    with right:

        st.markdown(
            '<div class="login-card">',
            unsafe_allow_html=True
        )

        st.markdown(
            "<h2 style='text-align:center;color:#67e8f9;'>"
            "Welcome! ✨</h2>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<p style='text-align:center;color:#a5b4fc;'>"
            "Access your SpamShield dashboard</p>",
            unsafe_allow_html=True
        )

        login_tab, signup_tab = st.tabs(
            ["🔑 Login", "🌸 Sign Up"]
        )

        # LOGIN

        with login_tab:

            with st.form("login_form"):

                username = st.text_input(
                    "Username",
                    placeholder="Enter your username"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password"
                )

                login_button = st.form_submit_button(
                    "LOGIN →",
                    use_container_width=True
                )

                if login_button:

                    if not username.strip() or not password:
                        st.warning("Please enter username and password.")

                    elif login_user(username.strip(), password):

                        st.session_state.logged_in = True
                        st.session_state.username = username.strip()

                        st.success("Login successful! 💜")
                        st.rerun()

                    else:
                        st.error("Invalid username or password.")

        # SIGN UP

        with signup_tab:

            with st.form("signup_form"):

                new_username = st.text_input(
                    "Create Username",
                    placeholder="Choose a username"
                )

                new_password = st.text_input(
                    "Create Password",
                    type="password",
                    placeholder="Minimum 8 characters"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password",
                    placeholder="Re-enter password"
                )

                signup_button = st.form_submit_button(
                    "CREATE ACCOUNT ✨",
                    use_container_width=True
                )

                if signup_button:

                    if not new_username.strip():
                        st.warning("Please enter a username.")

                    elif len(new_password) < 8:
                        st.warning("Password must contain at least 8 characters.")

                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")

                    else:

                        success = register_user(
                            new_username.strip(),
                            new_password
                        )

                        if success:

                            st.session_state.logged_in = True
                            st.session_state.username = new_username.strip()

                            st.success("Account created successfully! 🎉")
                            st.rerun()

                        else:
                            st.error("Username already exists.")

        st.markdown("</div>", unsafe_allow_html=True)

    st.stop()


# =====================================
# AUTHENTICATED DASHBOARD
# =====================================

model, vectorizer = load_model()

username = st.session_state.username


# =====================================
# SIDEBAR
# =====================================

with st.sidebar:

    st.markdown(
        '<h1 style="color:#67e8f9;">🛡️ SPAMSHIELD</h1>',
        unsafe_allow_html=True
    )

    st.caption("NEXT GENERATION EMAIL SECURITY")

    st.divider()

    st.success(f"Welcome, {username}! 💜")

    page = st.radio(
        "Navigation",
        [
            "🏠 Overview",
            "🔍 Email Scanner",
            "📊 Analytics",
            "📜 Email History",
            "⚙️ About System"
        ]
    )

    st.divider()

    st.caption("AI Engine: Online")

    if st.button("🚪 LOGOUT", use_container_width=True):

        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.last_result = None

        st.rerun()


# =====================================
# DATABASE HISTORY
# =====================================

def get_history():

    conn = get_connection()

    df = pd.read_sql_query(
        "SELECT date AS Date, message AS Message, "
        "result AS Result, probability AS Probability "
        "FROM history WHERE username = ? ORDER BY id DESC",
        conn,
        params=(username,)
    )

    conn.close()

    return df


# =====================================
# HEADER
# =====================================

st.markdown(
    '<div class="brand">🛡️ SPAMSHIELD AI</div>',
    unsafe_allow_html=True
)

st.divider()


# =====================================
# OVERVIEW
# =====================================

if page == "🏠 Overview":

    st.markdown(
        '<div class="hero">Think Before You Click.</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Welcome to your personal AI security dashboard.'
        '</div>',
        unsafe_allow_html=True
    )

    df = get_history()

    total = len(df)
    spam = len(df[df["Result"] == "SPAM"]) if total else 0
    genuine = total - spam

    st.write("")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(f"""
        <div class="card">
            <h2>{total}</h2>
            <p>TOTAL SCANNED</p>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="card">
            <h2>{spam}</h2>
            <p>SPAM DETECTED</p>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="card">
            <h2>{genuine}</h2>
            <p>GENUINE MESSAGES</p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    st.subheader("✨ Your AI Security Center")

    st.write(
        "Analyze suspicious messages, detect spam and "
        "view your personal scanning history."
    )

    st.info("Select Email Scanner from the sidebar to get started.")


# =====================================
# EMAIL SCANNER
# =====================================

elif page == "🔍 Email Scanner":

    st.markdown(
        '<div class="hero">Email Intelligence Scanner</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Let AI analyze your message ✨</div>',
        unsafe_allow_html=True
    )

    with st.container(border=True):

        email_text = st.text_area(
            "Enter your Email / Message",
            placeholder="Paste your message here...",
            height=200
        )

        analyze = st.button(
            "⚡ SCAN MESSAGE",
            use_container_width=True
        )

    if analyze:

        if not email_text.strip():

            st.warning("Please enter a message.")

        else:

            progress = st.progress(0)
            status = st.empty()

            for value in range(0, 101, 20):

                progress.progress(value)
                status.caption(f"Analyzing... {value}%")
                time.sleep(0.1)

            transformed = vectorizer.transform([email_text])

            prediction = model.predict(transformed)[0]

            probabilities = model.predict_proba(transformed)[0]

            classes = list(model.classes_)
            spam_index = classes.index(1)

            spam_score = float(
                probabilities[spam_index] * 100
            )

            result = "SPAM" if prediction == 1 else "GENUINE"

            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO history
                (username, date, message, result, probability)
                VALUES (?, ?, ?, ?, ?)
            """, (
                username,
                datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                email_text[:500],
                result,
                round(spam_score, 2)
            ))

            conn.commit()
            conn.close()

            st.session_state.last_result = {
                "result": result,
                "score": spam_score
            }

            progress.empty()
            status.empty()

    if st.session_state.last_result:

        result = st.session_state.last_result["result"]
        score = st.session_state.last_result["score"]

        st.divider()

        if result == "SPAM":

            st.error("🚨 SPAM DETECTED")

            st.write("This message is classified as potential spam.")

        else:

            st.success("🛡️ MESSAGE APPEARS GENUINE")

            st.write("The model classified this message as genuine.")

        st.subheader("Spam Probability")

        st.progress(score / 100)

        st.metric(
            "Estimated Spam Probability",
            f"{score:.2f}%"
        )

        st.caption(
            "Model estimate only. Always verify suspicious "
            "links and requests independently."
        )


# =====================================
# ANALYTICS
# =====================================

elif page == "📊 Analytics":

    st.markdown(
        '<div class="hero">Security Analytics</div>',
        unsafe_allow_html=True
    )

    df = get_history()

    total = len(df)

    spam = len(df[df["Result"] == "SPAM"]) if total else 0

    genuine = total - spam

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Scanned", total)
    c2.metric("Spam Detected", spam)
    c3.metric("Genuine", genuine)

    st.divider()

    if total > 0:

        chart = pd.DataFrame({
            "Category": ["Spam", "Genuine"],
            "Count": [spam, genuine]
        })

        st.subheader("📊 Detection Distribution")

        st.bar_chart(
            chart.set_index("Category")
        )

    else:

        st.info("Scan messages to view analytics.")


# =====================================
# EMAIL HISTORY
# =====================================

elif page == "📜 Email History":

    st.markdown(
        '<div class="hero">Your Scan History</div>',
        unsafe_allow_html=True
    )

    df = get_history()

    if not df.empty:

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "📥 DOWNLOAD CSV REPORT",
            data=csv,
            file_name="spamshield_history.csv",
            mime="text/csv"
        )

        if st.button("🗑️ CLEAR MY HISTORY"):

            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                "DELETE FROM history WHERE username = ?",
                (username,)
            )

            conn.commit()
            conn.close()

            st.success("Your history has been cleared.")
            st.rerun()

    else:

        st.info("No scan history available. Start scanning!")


# =====================================
# ABOUT
# =====================================

elif page == "⚙️ About System":

    st.markdown(
        '<div class="hero">About SpamShield AI</div>',
        unsafe_allow_html=True
    )

    st.subheader("🎯 Project Objective")

    st.write(
        "SpamShield AI is a machine learning application "
        "designed to classify messages as spam or genuine."
    )

    st.subheader("🧠 Machine Learning")

    st.write("01 - Dataset Collection")
    st.write("02 - Text Preprocessing")
    st.write("03 - TF-IDF Feature Extraction")
    st.write("04 - Multinomial Naive Bayes")
    st.write("05 - Spam Prediction")

    st.subheader("⚙️ Technologies")

    st.write(
        "Python | Pandas | Scikit-learn | SQLite | Streamlit"
    )


# =====================================
# FOOTER
# =====================================

st.markdown("---")

st.markdown(
    """
    <div class="footer">
        🛡️ SPAMSHIELD AI<br><br>
        Stay Smart. Stay Safe. 💜<br><br>
        Built with Python | Machine Learning | NLP
    </div>
    """,
    unsafe_allow_html=True
)