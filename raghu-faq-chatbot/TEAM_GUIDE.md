# REC Buddy — First Hackathon Team Guide (4 First-Year B.Tech Students)

Welcome to your first hackathon! Everything in this project is written in **simple, readable Python, HTML, CSS, and JavaScript** so all 4 teammates can understand it and explain it confidently to judges.

---

## How Our Project Solves All 4 Limitations

| Limitation | How Judges Expect It Solved | Where It Lives in Our Code |
| :--- | :--- | :--- |
| **1. Bot may make up wrong answers** | Answer ONLY from official college documents; if unsure, say *"Please contact the office."* | [chatbot_engine.py](backend/chatbot_engine.py) (`MIN_SIMILARITY_THRESHOLD`) + [faqs.json](backend/faqs.json) (50 FAQs with `source`) |
| **2. Information becomes outdated** | Staff can add, edit, delete, or import `.txt`/`.md` official circulars with `last_updated` dates | Staff Panel in [frontend/index.html](frontend/index.html) + `POST/PUT/DELETE /api/faqs` & `POST /api/documents/import` in [app.py](backend/app.py) |
| **3. Different phrasings / Telugu-English mixing** | Use sentence embeddings to match **meaning** instead of exact words | [embeddings.py](backend/embeddings.py) (works zero-install out of the box with Telugu/Tenglish concepts + auto-upgrades to `sentence-transformers`!) |
| **4. Privacy** | Never ask for or store Aadhaar, passwords, OTPs, phone numbers, or emails | [privacy_guard.py](backend/privacy_guard.py) (auto-detects & redacts PII before logging!) |
| **Extra: 50 FAQs + Telegram + Feedback** | 50 common questions, Telegram bot with inline buttons, **"Was this useful?"** button improves rankings | [faqs.json](backend/faqs.json), [telegram_bot.py](backend/telegram_bot.py), `POST /api/feedback` |

---

## Easy 4-Member Role Split

### Member 1 — Frontend Lead (`frontend/`)
- **Files:** `frontend/index.html`, `frontend/styles.css`, `frontend/app.js`
- **Explains to judges:** Chat interface, Privacy Shield banner, dark mode, voice input, source & `last_updated` badges, **"Was this useful?"** buttons, and the **Staff Update Documents** panel.

### Member 2 — Backend & Privacy Lead (`backend/app.py`, `backend/privacy_guard.py`)
- **Files:** `backend/app.py`, `backend/privacy_guard.py`
- **Explains to judges:** REST API endpoints (`/api/chat`, `/api/faqs`, `/api/documents/import`, `/api/feedback`, `/api/analytics`) and how Privacy Guard catches Aadhaar/passwords/OTPs **before** anything is saved.

### Member 3 — AI / Embeddings & Data Lead (`backend/embeddings.py`, `backend/chatbot_engine.py`, `backend/faqs.json`)
- **Files:** `backend/embeddings.py`, `backend/chatbot_engine.py`, `backend/faqs.json`
- **Explains to judges:** All **50 official FAQs**, how sentence embeddings convert questions into vectors and compare meaning using cosine similarity, how **Telugu/Tenglish** (`"btech fee entha"`, `"ఫీజు ఎంత"`) works, how strict grounding says *"Please contact the office."*, and how feedback votes improve rankings over time.

### Member 4 — Website, Telegram Bot & Pitch Lead (`website/`, `backend/telegram_bot.py`)
- **Files:** `website/*`, `backend/telegram_bot.py`
- **Explains to judges:** Full Raghu Engineering College student portal, live searchable FAQ explorer, embedded floating chat widget, and the **Telegram Bot** (`@BotFather` setup).

---

## How to Run Everything (Step-by-Step for Beginners)

### Step 1 — Run the Website + Full Chatbot + API
```powershell
cd C:\Users\renuk\.gemini\antigravity\scratch\raghu-faq-chatbot
python backend/app.py
```
Open:
- **Portal Website:** `http://127.0.0.1:8000/`
- **Full Chatbot:** `http://127.0.0.1:8000/chat/`

### Step 2 — Run the Telegram Bot (Optional, Takes 3 Minutes!)
1. Open Telegram → search **@BotFather**
2. Send `/newbot` → choose a name (e.g., `REC Student Buddy`) and username ending in `bot`
3. Copy the token BotFather gives you (never commit your token publicly!)
4. Run in a second PowerShell window:
```powershell
cd C:\Users\renuk\.gemini\antigravity\scratch\raghu-faq-chatbot
$env:TELEGRAM_BOT_TOKEN="PASTE_YOUR_TOKEN_HERE"
python backend/telegram_bot.py
```
5. Send `/start`, `"btech fee entha"`, or `"ఫీజు ఎంత"` to your bot on Telegram!

### Step 3 — (Optional Upgrade) Neural Multilingual Sentence Embeddings
Right now it runs with **zero installs** using built-in 256-dim multilingual concept + character embeddings. If you have internet and want neural embeddings (`paraphrase-multilingual-MiniLM-L12-v2`):
```powershell
pip install -r backend/requirements.txt
```
Restart `python backend/app.py` — it switches to Sentence-Transformers **automatically**!

---

## Winning 2-Minute Demo Script for Judges

1. **Multilingual Meaning Match:** Type `"btech fee entha"` and `"ఫీజు ఎంత"` → both return the official B.Tech Fee FAQ with **source** and **last_updated** date!
2. **No Hallucination Proof:** Type `"what is the weather on mars"` or `"can you write me a love poem"` → bot refuses to guess and replies: **"Please contact the office."**
3. **Privacy Guard Proof:** Type `"my aadhaar is 1234 5678 9012"` → Privacy Shield blocks it immediately, hides it from the chat, and increments **PII Blocked (🛡️)** in Analytics!
4. **Freshness / Staff Update Proof:** Click **Staff: Update Documents** → **Import Circular (.txt)** → paste a `Q: ... / A: ...` update → save → immediately ask it in chat!
5. **Feedback Loop:** Click **"Was this useful? 👍 Yes"** → open **📊 Analytics** to show the vote & review queue.
6. **Multi-Channel:** Show the embedded widget on `/` and your **Telegram Bot** answering the exact same question on a phone!
