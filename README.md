# REC Buddy — Raghu Engineering College Student FAQ Chatbot

A complete, zero-dependency **full-stack hackathon project** for Raghu Engineering College (Visakhapatnam), built in 3 clean layers:

1. **Frontend (`frontend/`)** — Standalone, modern chat UI with dark mode, voice input (Web Speech API), category browser, confidence badges, feedback buttons, live **Add FAQ** modal, analytics dashboard, and transcript export.
2. **Backend (`backend/`)** — Pure Python 3 REST API (`http.server`) with a smart **TF-IDF + Synonym Expansion + Fuzzy Typo Matching** NLP engine (`chatbot_engine.py`), 25 curated REC FAQs (`faqs.json`), live feedback & analytics storage (`analytics.json`). Zero `pip install` required!
3. **Website (`website/`)** — Complete **Raghu Engineering College Student Help Portal** featuring programs, placement highlights, campus facilities, searchable live FAQ explorer, contact details, and an embedded **floating REC Buddy chat widget**.

---

## Project Structure

```text
raghu-faq-chatbot/
├── frontend/                  # Phase 1: Full-screen Chatbot Interface
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── backend/                   # Phase 2: Python REST API & NLP Engine
│   ├── app.py
│   ├── chatbot_engine.py
│   └── faqs.json
├── website/                   # Phase 3: College Portal + Floating Widget
│   ├── index.html
│   ├── styles.css
│   └── script.js
└── README.md
```

---

## How to Run (Takes 5 Seconds!)

From the `raghu-faq-chatbot` folder, run:

```powershell
python backend/app.py
```

Then open in your browser:
- **Portal Website:** `http://127.0.0.1:8000/`
- **Full-Screen Chatbot:** `http://127.0.0.1:8000/chat`
- **Health Check API:** `http://127.0.0.1:8000/api/health`

*(No Node.js or `pip install` needed — uses only Python's standard library!)*

---

## REST API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Check server & NLP engine status |
| `GET` | `/api/faqs` | Fetch all FAQs (supports `?category=Hostel`) |
| `POST` | `/api/faqs` | Add a new FAQ live & immediately re-index |
| `POST` | `/api/chat` | Send `{"message": "..."}` and get ranked answer + suggestions |
| `POST` | `/api/feedback` | Save 👍/👎 vote for continuous improvement |
| `GET` | `/api/analytics` | View total queries, helpful votes & unanswered questions |

---

## 60-Second Hackathon Demo Script

1. **Start on the Website (`/`)**: Show the hero, programs, placement stats, searchable live FAQ accordion, and click the floating **Ask REC Buddy** widget to answer `"What is the B.Tech fee?"`.
2. **Switch to Full Chatbot (`/chat`)**: Demo **typo tolerance** (`"placemnt package"` or `"hostl timing"`), **dark mode**, and **voice input** (if mic available).
3. **Show the WOW Feature (Admin Live Update)**: Click **Manage / Add FAQ**, add a brand-new event FAQ (e.g., *"When is the Hackathon prize distribution?"*), save it, and **immediately ask it in chat** — it matches live!
4. **Show Live Analytics**: Click the **📊** icon to display total queries, helpfulness votes, and unanswered queries logged for college admins.

---

## Easy Next Upgrades (Post-Hackathon)

- Add **Gemini API** as an LLM fallback when confidence < 60%.
- Deploy `backend/` on **Render / Railway** (start command: `python backend/app.py`, uses `PORT` env var) and set `HOST=0.0.0.0`.
- Connect Telugu / Hindi language translation for multilingual student help.
- Replace `faqs.json` / `analytics.json` with **SQLite** or **Supabase** for multi-user scaling.
