"""
Simple FinBot NLP Engine
"""
import re, random, string
import pandas as pd
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer, WordNetLemmatizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split

for pkg in ["punkt", "stopwords", "wordnet", "punkt_tab", "averaged_perceptron_tagger_eng"]:
    try: nltk.download(pkg, quiet=True)
    except: pass


# ── Mock User Data ────────────────────────────────────────
MOCK_USER = {
    "name": "Arjun Sharma",
    "balance": 12450.75,
    "wallet": 850.00,
    "orders": [
        {"id": "ORD-9821", "item": "Sony WH-1000XM5", "status": "Out for Delivery", "date": "2024-03-20", "amount": 24990},
        {"id": "ORD-8834", "item": "Mechanical Keyboard", "status": "Delivered", "date": "2024-03-15", "amount": 4299},
        {"id": "ORD-7712", "item": "Wireless Mouse", "status": "Processing", "date": "2024-03-22", "amount": 1299},
    ],
    "transactions": [
        {"date": "2024-03-20", "desc": "Sony Headphones", "amount": -24990, "type": "Debit"},
        {"date": "2024-03-18", "desc": "Wallet Top-up", "amount": +5000, "type": "Credit"},
        {"date": "2024-03-15", "desc": "Keyboard Purchase", "amount": -4299, "type": "Debit"},
        {"date": "2024-03-12", "desc": "Cashback Reward", "amount": +250, "type": "Credit"},
        {"date": "2024-03-10", "desc": "Refund – Shoes", "amount": +799, "type": "Credit"},
    ],
    "coupons": {
        "SAVE20": "20% off (max ₹500)",
        "FLAT100": "Flat ₹100 off",
        "EMI0": "No-Cost EMI enabled",
    },
}

INTENT_LABELS = {
    "check_balance": "💰 Balance Check",
    "track_order": "📦 Order Tracking",
    "transaction_history": "📊 Transactions",
    "apply_coupon": "🎟️ Coupon Apply",
    "request_refund": "🔄 Refund Request",
    "emi_enquiry": "📅 EMI Enquiry",
    "purchase_product": "🛒 Purchase",
    "greeting": "👋 Greeting",
    "farewell": "👋 Farewell",
}


class FinBot:
    def __init__(self, dataset_path="dataset.csv"):
        self.user = MOCK_USER
        self.history = []

        # Train model
        df = pd.read_csv(dataset_path)
        X, y = df["utterance"].tolist(), df["intent"].tolist()
        X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

        self.model = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=1000, sublinear_tf=True, min_df=1)),
            ("clf", LogisticRegression(max_iter=500, C=5.0)),
        ])
        self.model.fit(X_tr, y_tr)
        self.accuracy = self.model.score(X_te, y_te)

    def predict(self, text):
        intent = self.model.predict([text])[0]
        conf = float(self.model.predict_proba([text]).max())
        return intent, round(conf, 3)

    def extract_coupon(self, text):
        skip = {"HAVE", "WANT", "APPLY", "CODE", "COUPON", "WITH", "PROMO", "ENTER", "USE", "MY", "THIS"}
        for m in re.findall(r"\b[A-Z0-9]{4,12}\b", text.upper()):
            if m not in skip:
                return m
        return None

    def extract_amount(self, text):
        m = re.search(r"₹?\s*(\d[\d,]*)", text)
        return float(m.group(1).replace(",", "")) if m else 6000.0

    def respond(self, text):
        intent, conf = self.predict(text)
        u = self.user

        if conf < 0.15:
            response = "🤔 I didn't understand that. Try asking about your **balance**, **orders**, **refunds**, **coupons**, or **EMI**."
            intent = "unknown"
        elif intent == "check_balance":
            response = f"💰 Your account balance is **₹{u['balance']:,.2f}** and wallet balance is **₹{u['wallet']:,.2f}**."
        elif intent == "track_order":
            o = u["orders"][0]
            response = f"📦 Your latest order **{o['id']}** — *{o['item']}* is **{o['status']}**\n📅 Placed on {o['date']} | ₹{o['amount']:,}"
        elif intent == "transaction_history":
            lines = "\n".join(
                f"{'🟢' if t['type'] == 'Credit' else '🔴'} {t['date']} | {t['desc']:<22} | ₹{t['amount']:+,}"
                for t in u["transactions"]
            )
            response = f"📊 Your recent transactions:\n\n{lines}"
        elif intent == "apply_coupon":
            code = self.extract_coupon(text) or "UNKNOWN"
            if code in u["coupons"]:
                response = f"✅ Coupon **{code}** applied! — {u['coupons'][code]}"
            else:
                response = f"❌ Coupon **{code}** not found. Valid codes: SAVE20, FLAT100, EMI0"
        elif intent == "request_refund":
            o = u["orders"][0]
            response = f"🔄 Refund initiated for **{o['item']}** (₹{o['amount']:,}). Amount credited in 3–5 business days."
        elif intent == "emi_enquiry":
            amt = self.extract_amount(text)
            response = f"📅 EMI options for ₹{amt:,.0f}:\n- 3 months → **₹{amt/3:,.0f}/mo**\n- 6 months → **₹{amt/6:,.0f}/mo**\n- 12 months → **₹{amt/12:,.0f}/mo**"
        elif intent == "purchase_product":
            response = "🛒 I'll help you find the best deals! Please visit our product catalogue or search by product name."
        elif intent == "greeting":
            response = f"👋 Hello **{u['name']}**! I'm FinBot, your finance assistant. Ask me about balance, orders, EMI, coupons, refunds, or transactions!"
        elif intent == "farewell":
            response = f"👋 Goodbye **{u['name']}**! Have a great day! 🛍️"
        else:
            response = "🤔 I can help with balance, orders, transactions, coupons, EMI, and refunds. What do you need?"

        self.history.append({"user": text, "bot": response, "intent": intent, "conf": conf})
        return response, intent, conf