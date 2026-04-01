"""
FinBot — Streamlit Chatbot
Run: streamlit run app.py
Keep dataset.csv and finbot_engine.py in the same folder.
"""

import streamlit as st
import sys, os, re

st.set_page_config(
    page_title="FinBot",
    page_icon="💸",
    layout="centered",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.main { background: #f0f4ff; }
.block-container { max-width: 760px; padding: 1.5rem 1.5rem 1rem; }

.finbot-header { text-align: center; padding: 16px 0 4px; }
.finbot-logo   { font-size: 44px; line-height: 1; }
.finbot-title  { font-size: 26px; font-weight: 700; color: #1a1a2e; margin: 4px 0 2px; }
.finbot-sub    { font-size: 13px; color: #6b7280; }
.accuracy-badge {
    display: inline-block; background: #d1fae5; color: #065f46;
    font-size: 11px; font-weight: 600; padding: 3px 10px;
    border-radius: 20px; margin-top: 6px;
}

.chat-wrap {
    background: white; border-radius: 16px; padding: 16px 20px;
    border: 1px solid #e5e7eb; margin: 12px 0 10px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    min-height: 340px; max-height: 430px; overflow-y: auto;
}

.user-row { display: flex; justify-content: flex-end; margin: 8px 0; }
.user-bubble {
    background: linear-gradient(135deg, #4f46e5, #7c3aed);
    color: white; padding: 10px 15px;
    border-radius: 16px 16px 3px 16px;
    max-width: 78%; font-size: 14px; line-height: 1.5;
    box-shadow: 0 2px 8px rgba(79,70,229,0.25); word-wrap: break-word;
}
.bot-row { display: flex; justify-content: flex-start; margin: 8px 0; gap: 8px; }
.bot-avatar {
    background: linear-gradient(135deg, #4f46e5, #7c3aed);
    color: white; font-size: 13px; width: 28px; height: 28px;
    border-radius: 50%; display: flex; align-items: center;
    justify-content: center; flex-shrink: 0; margin-top: 2px;
}
.bot-bubble-wrap { max-width: 80%; }
.bot-bubble {
    background: #f9fafb; color: #1f2937;
    padding: 10px 15px; border-radius: 3px 16px 16px 16px;
    font-size: 14px; line-height: 1.6;
    border: 1px solid #e5e7eb;
    white-space: pre-wrap; word-wrap: break-word;
}
.meta-row { margin-top: 4px; }
.intent-pill {
    display: inline-block; background: #eff6ff; color: #3b82f6;
    padding: 1px 7px; border-radius: 10px; font-size: 10px;
    border: 1px solid #bfdbfe; margin-right: 4px;
}
.conf-pill {
    display: inline-block; background: #f0fdf4; color: #16a34a;
    padding: 1px 7px; border-radius: 10px; font-size: 10px;
    border: 1px solid #bbf7d0;
}

/* Force dark text in input regardless of Streamlit theme */
.stTextInput input {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    background-color: #ffffff !important;
    caret-color: #4f46e5 !important;
    border-radius: 12px !important;
    border: 1.5px solid #d1d5db !important;
    padding: 10px 16px !important;
    font-size: 14px !important;
}
.stTextInput input::placeholder {
    color: #9ca3af !important;
    -webkit-text-fill-color: #9ca3af !important;
    opacity: 1 !important;
}
.stTextInput input:focus {
    border-color: #4f46e5 !important;
    box-shadow: 0 0 0 3px rgba(79,70,229,0.12) !important;
    outline: none !important;
}
.stButton > button {
    border-radius: 10px !important;
    font-size: 13px !important;
    font-weight: 600 !important;
}
footer { visibility: hidden; }
#MainMenu { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ── Load Bot ──────────────────────────────────────────────────────────────────
@st.cache_resource(show_spinner=False)
def load_bot():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from finbot_engine import FinBot
    dataset = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset.csv")
    return FinBot(dataset_path=dataset)

with st.spinner("⚙️ Loading FinBot model…"):
    bot = load_bot()


# ── Session State init ────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "bot",
            "text": "👋 Hello Arjun Sharma! I'm FinBot.\n\nI can help you with:\n💰 Balance  •  📦 Orders  •  🎟️ Coupons\n📅 EMI  •  🔄 Refunds  •  📊 Transactions",
            "intent": "greeting",
            "conf": 1.0,
        }
    ]

if "pending_input" not in st.session_state:
    st.session_state.pending_input = ""

# This holds whatever the user typed — set via on_change, never via direct key write
if "typed_text" not in st.session_state:
    st.session_state.typed_text = ""

# Counter used ONLY to give the widget a new key so it renders blank after send
# We increment it BEFORE rendering the widget, so it's safe
if "input_counter" not in st.session_state:
    st.session_state.input_counter = 0


# ── Process message ───────────────────────────────────────────────────────────
def process_message(text):
    text = text.strip()
    if not text:
        return
    response, intent, conf = bot.respond(text)
    st.session_state.messages.append({"role": "user",  "text": text})
    st.session_state.messages.append({"role": "bot",   "text": response,
                                       "intent": intent, "conf": conf})


# ── on_change callback: captures typed text into typed_text ──────────────────
def capture_input():
    key = f"chat_input_{st.session_state.input_counter}"
    st.session_state.typed_text = st.session_state.get(key, "")


# ── Consume pending messages BEFORE any rendering ────────────────────────────
if st.session_state.pending_input:
    process_message(st.session_state.pending_input)
    st.session_state.pending_input = ""


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="finbot-header">
    <div class="finbot-logo">💸</div>
    <div class="finbot-title">FinBot</div>
    <div class="finbot-sub">AI Finance Assistant — TF-IDF + Logistic Regression</div>
    <span class="accuracy-badge">✓ Model Accuracy: {bot.accuracy:.0%}</span>
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# ── Quick-Action Chips ────────────────────────────────────────────────────────
chip_data = [
    ("💰 Balance",      "What is my balance?"),
    ("📦 Order",        "Track my order"),
    ("🎟️ Coupon",       "Apply coupon SAVE20"),
    ("📅 EMI ₹9000",    "EMI options for 9000"),
    ("🔄 Refund",       "I want a refund"),
    ("📊 Transactions", "Show my transaction history"),
]

cols = st.columns(len(chip_data))
for col, (label, query) in zip(cols, chip_data):
    if col.button(label, use_container_width=True):
        st.session_state.pending_input = query
        st.rerun()


# ── Chat Render ───────────────────────────────────────────────────────────────
def render_chat(messages):
    html = '<div class="chat-wrap">'
    for msg in messages:
        if msg["role"] == "user":
            safe = (msg["text"]
                    .replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;"))
            html += f'<div class="user-row"><div class="user-bubble">{safe}</div></div>'
        else:
            raw  = msg["text"]
            safe = (raw
                    .replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;"))
            safe = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', safe)
            safe = safe.replace("\n", "<br>")
            intent_val = msg.get("intent", "")
            conf_val   = msg.get("conf", 0)
            meta = (
                f'<div class="meta-row">'
                f'<span class="intent-pill">{intent_val}</span>'
                f'<span class="conf-pill">conf {conf_val:.0%}</span>'
                f'</div>'
            ) if intent_val else ""
            html += (
                f'<div class="bot-row">'
                f'  <div class="bot-avatar">🤖</div>'
                f'  <div class="bot-bubble-wrap">'
                f'    <div class="bot-bubble">{safe}</div>{meta}'
                f'  </div>'
                f'</div>'
            )
    html += '</div>'
    return html

st.markdown(render_chat(st.session_state.messages), unsafe_allow_html=True)


# ── Input Row ─────────────────────────────────────────────────────────────────
# Safe pattern: each new input widget gets a fresh key via input_counter.
# The key is incremented BEFORE st.text_input is called (not after), so
# Streamlit never sees us writing to an already-instantiated widget key.
current_key = f"chat_input_{st.session_state.input_counter}"

col1, col2 = st.columns([5, 1])
with col1:
    st.text_input(
        "message",
        placeholder="Type your message here…",
        label_visibility="collapsed",
        key=current_key,
        on_change=capture_input,   # fires when user presses Enter or leaves field
    )
with col2:
    send_clicked = st.button("Send ↑", use_container_width=True)

# On Send click: read typed_text (captured by on_change or direct read), process, bump counter
if send_clicked:
    # Also read directly in case on_change didn't fire (user clicked Send without Enter)
    text_to_send = st.session_state.get(current_key, "").strip() or st.session_state.typed_text.strip()
    if text_to_send:
        process_message(text_to_send)
        st.session_state.typed_text = ""
        st.session_state.input_counter += 1   # new key → blank widget on next render
        st.rerun()


# ── Clear Chat ────────────────────────────────────────────────────────────────
_, mid, _ = st.columns([3, 2, 3])
with mid:
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = [st.session_state.messages[0]]
        st.session_state.typed_text = ""
        st.session_state.input_counter += 1
        st.rerun()

st.markdown("""
<div style='text-align:center; font-size:11px; color:#9ca3af; margin-top:8px'>
Try: "What is my balance?" &nbsp;•&nbsp; "Track my order" &nbsp;•&nbsp;
"Apply coupon FLAT100" &nbsp;•&nbsp; "EMI for 12000" &nbsp;•&nbsp; "I want a refund"
</div>
""", unsafe_allow_html=True)