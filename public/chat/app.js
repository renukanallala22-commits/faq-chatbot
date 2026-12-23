/* REC Buddy v2 Frontend — Privacy-First, Official-Docs Grounded, Multilingual & Staff Panel */

const API_BASE = window.location.protocol.startsWith("http")
  ? window.location.origin
  : "http://127.0.0.1:8000";

const FALLBACK_FAQS = [
  {
    id: "rec-01",
    category: "Courses",
    question: "What B.Tech courses are offered at Raghu Engineering College?",
    answer:
      "Raghu Engineering College offers **B.Tech** in CSE, CSE (AI & ML), CSE (Data Science), CSE (Cyber Security), CSE (IoT), ECE, EEE, Mechanical, and Civil Engineering.",
    keywords: ["courses", "branches", "btech", "cse", "ece"],
    source: "Official REC Website — Academics",
    last_updated: "2026-12-22",
  },
  {
    id: "rec-13",
    category: "Fees & Scholarships",
    question: "What is the B.Tech tuition fee structure?",
    answer:
      "**Category-A (Convenor):** approx. ₹80,800/year.\n**Category-B (Management):** approx. ₹1,00,000 – ₹2,00,000/year.",
    keywords: ["fee", "fees", "tuition", "entha", "ఫీజు"],
    source: "Official Fee Structure Notice",
    last_updated: "2026-12-22",
  },
  {
    id: "rec-18",
    category: "Placements",
    question: "Tell me about placements and top recruiters",
    answer:
      "Top recruiters include **Amazon, Amadeus, HSBC, Pega Systems, Zoho, Cognizant, TCS, Wipro, and Infosys**. Placement Cell: **+91 8297355115**.",
    keywords: ["placement", "placements", "jobs", "package", "recruiter"],
    source: "Official Training & Placement Cell",
    last_updated: "2026-12-22",
  },
];

let backendOnline = false;
let currentFaqs = [];
let transcript = [];

const el = {
  sidebar: document.getElementById("sidebar"),
  sidebarBackdrop: document.getElementById("sidebarBackdrop"),
  openSidebarBtn: document.getElementById("openSidebarBtn"),
  closeSidebarBtn: document.getElementById("closeSidebarBtn"),
  categoryList: document.getElementById("categoryList"),
  messagesContainer: document.getElementById("messagesContainer"),
  welcomeCard: document.getElementById("welcomeCard"),
  chatForm: document.getElementById("chatForm"),
  userInput: document.getElementById("userInput"),
  sendBtn: document.getElementById("sendBtn"),
  voiceBtn: document.getElementById("voiceBtn"),
  statusDot: document.getElementById("statusDot"),
  statusText: document.getElementById("statusText"),
  faqCountBadge: document.getElementById("faqCountBadge"),
  modeBanner: document.getElementById("modeBanner"),
  newChatBtn: document.getElementById("newChatBtn"),
  themeToggleBtn: document.getElementById("themeToggleBtn"),
  exportBtn: document.getElementById("exportBtn"),
  statsBtn: document.getElementById("statsBtn"),
  adminModal: document.getElementById("adminModal"),
  openAdminBtn: document.getElementById("openAdminBtn"),
  closeAdminModal: document.getElementById("closeAdminModal"),
  addFaqForm: document.getElementById("addFaqForm"),
  editFaqId: document.getElementById("editFaqId"),
  saveFaqBtn: document.getElementById("saveFaqBtn"),
  resetEditBtn: document.getElementById("resetEditBtn"),
  adminFeedback: document.getElementById("adminFeedback"),
  importDocForm: document.getElementById("importDocForm"),
  importFile: document.getElementById("importFile"),
  importText: document.getElementById("importText"),
  importFeedback: document.getElementById("importFeedback"),
  manageSearch: document.getElementById("manageSearch"),
  manageList: document.getElementById("manageList"),
  statsModal: document.getElementById("statsModal"),
  closeStatsModal: document.getElementById("closeStatsModal"),
  statsBody: document.getElementById("statsBody"),
  backToPortalLink: document.getElementById("backToPortalLink"),
};

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatMessage(text) {
  let html = escapeHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(
      /(https?:\/\/[^\s<]+)/g,
      '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>'
    );
  const lines = html.split("\n");
  const out = [];
  let inList = false;
  for (const line of lines) {
    if (line.trim().startsWith("- ")) {
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push(`<li>${line.trim().slice(2)}</li>`);
    } else {
      if (inList) { out.push("</ul>"); inList = false; }
      out.push(line);
    }
  }
  if (inList) out.push("</ul>");
  return out
    .join("<br />")
    .replace(/<ul><br \/>/g, "<ul>")
    .replace(/<br \/><\/ul>/g, "</ul>")
    .replace(/<\/li><br \/>/g, "</li>");
}

function nowTime() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function scrollToBottom() {
  el.messagesContainer.scrollTop = el.messagesContainer.scrollHeight;
}

// Offline preview fallback (strictly refuses unknown queries + checks Aadhaar pattern)
function localPreviewReply(query) {
  if (/\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b/.test(query) || /password|otp|aadhaar/i.test(query)) {
    return {
      answer: "🛡️ **Privacy Alert:** Please never share Aadhaar, passwords, OTPs, or personal details. Nothing was stored.",
      category: "Privacy Guard",
      confidence: 100,
      source: "Privacy Shield",
      last_updated: "2026-12-22",
      privacy_warning: true,
      suggestions: [],
    };
  }
  const q = query.toLowerCase();
  const match = FALLBACK_FAQS.find((f) => f.keywords.some((k) => q.includes(k)));
  if (match) {
    return {
      answer: match.answer,
      category: match.category,
      confidence: 88,
      matched_question: match.question,
      faq_id: match.id,
      source: match.source,
      last_updated: match.last_updated,
      suggestions: FALLBACK_FAQS.filter((f) => f.id !== match.id).map((f) => f.question),
    };
  }
  return {
    answer: "I could not find this answer in the official college documents.\n\n**Please contact the office.** (08922-248001 / info@raghuenggcollege.in)",
    category: "Official Fallback",
    confidence: 0,
    source: "Strict Grounding Policy",
    last_updated: "2026-12-22",
    suggestions: FALLBACK_FAQS.map((f) => f.question),
  };
}

function appendUserMessage(text) {
  if (el.welcomeCard) el.welcomeCard.style.display = "none";
  const row = document.createElement("div");
  row.className = "message-row user";
  row.innerHTML = `
    <div class="bubble-wrap">
      <div class="bubble">${formatMessage(text)}</div>
      <div class="bubble-meta"><span>${nowTime()}</span></div>
    </div>
  `;
  el.messagesContainer.appendChild(row);
  transcript.push({ role: "user", text, time: nowTime() });
  scrollToBottom();
}

function appendTypingIndicator() {
  const row = document.createElement("div");
  row.className = "message-row bot";
  row.innerHTML = `
    <div class="bot-avatar" aria-hidden="true">🤖</div>
    <div class="bubble-wrap">
      <div class="bubble"><div class="typing-dots"><span></span><span></span><span></span></div></div>
    </div>
  `;
  el.messagesContainer.appendChild(row);
  scrollToBottom();
  return row;
}

function appendBotMessage(data, userQuery) {
  const row = document.createElement("div");
  row.className = "message-row bot";

  const confBadge =
    data.confidence > 0 && !data.privacy_warning
      ? `<span class="meta-tag confidence">${data.confidence}% match</span>`
      : "";
  const catBadge = data.category
    ? `<span class="meta-tag">${escapeHtml(data.category)}</span>`
    : "";

  const sourceHtml =
    data.source && !data.privacy_warning
      ? `<div class="source-row"><span>📄 <strong>Source:</strong> ${escapeHtml(data.source)}</span><span>🗓 <strong>Updated:</strong> ${escapeHtml(data.last_updated || "Official")}</span></div>`
      : "";

  const usefulHtml = !data.privacy_warning && data.category !== "Greeting" && data.category !== "Friendly"
    ? `<span class="useful-row" data-useful-box>
         Was this useful?
         <button type="button" class="yes-btn">👍 Yes</button>
         <button type="button" class="no-btn">👎 No</button>
       </span>`
    : "";

  const suggestionsHtml =
    Array.isArray(data.suggestions) && data.suggestions.length
      ? `<div class="followup-row">${data.suggestions
          .slice(0, 3)
          .map((s) => `<button class="followup-chip" data-query="${escapeHtml(s)}">${escapeHtml(s)}</button>`)
          .join("")}</div>`
      : "";

  row.innerHTML = `
    <div class="bot-avatar" aria-hidden="true">🤖</div>
    <div class="bubble-wrap">
      <div class="bubble ${data.privacy_warning ? "privacy-alert" : ""}">
        ${formatMessage(data.answer)}
        ${sourceHtml}
      </div>
      <div class="bubble-meta">
        <span>${nowTime()}</span>
        ${catBadge}
        ${confBadge}
        <button class="action-btn copy-btn" title="Copy answer">📋</button>
        ${usefulHtml}
      </div>
      ${suggestionsHtml}
    </div>
  `;

  row.querySelector(".copy-btn").addEventListener("click", (e) => {
    navigator.clipboard?.writeText(data.answer.replace(/\*\*/g, ""));
    e.currentTarget.textContent = "✓";
    setTimeout(() => (e.currentTarget.textContent = "📋"), 1200);
  });

  const yesBtn = row.querySelector(".yes-btn");
  const noBtn = row.querySelector(".no-btn");
  if (yesBtn && noBtn) {
    yesBtn.addEventListener("click", () => sendFeedback(true, data, yesBtn, noBtn, row));
    noBtn.addEventListener("click", () => sendFeedback(false, data, noBtn, yesBtn, row));
  }

  row.querySelectorAll(".followup-chip").forEach((chip) => {
    chip.addEventListener("click", () => submitQuery(chip.dataset.query));
  });

  el.messagesContainer.appendChild(row);
  if (!data.privacy_warning) {
    transcript.push({ role: "bot", text: data.answer, source: data.source, time: nowTime() });
  }
  scrollToBottom();
}

async function sendFeedback(helpful, data, pickedBtn, otherBtn, row) {
  pickedBtn.classList.add(helpful ? "picked-yes" : "picked-no");
  otherBtn.classList.remove("picked-yes", "picked-no");
  const box = row.querySelector("[data-useful-box]");
  if (backendOnline) {
    try {
      await fetch(`${API_BASE}/api/feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ helpful, faq_id: data.faq_id || null }),
      });
    } catch (err) {
      console.warn("Feedback error:", err);
    }
  }
  if (box) {
    box.title = helpful ? "Saved! Helps rank this answer higher." : "Saved! Flagged for staff review.";
  }
}

async function submitQuery(rawText) {
  const text = (rawText || "").trim();
  if (!text) return;

  el.userInput.value = "";
  autoResizeInput();
  el.sendBtn.disabled = true;
  closeSidebar();

  // Do not add raw sensitive inputs to user history bubble either!
  const looksLikePii = /\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b/.test(text) || /\b(password|otp|pin)\s*(is|=|:)/i.test(text);
  appendUserMessage(looksLikePii ? "[Message hidden by Privacy Shield]" : text);
  const typing = appendTypingIndicator();

  try {
    let reply;
    if (backendOnline) {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      reply = await res.json();
    } else {
      await new Promise((r) => setTimeout(r, 320));
      reply = localPreviewReply(text);
    }
    typing.remove();
    appendBotMessage(reply, text);
  } catch {
    typing.remove();
    appendBotMessage(localPreviewReply(text), text);
  } finally {
    el.sendBtn.disabled = false;
    el.userInput.focus();
  }
}

function renderCategories(faqs) {
  currentFaqs = faqs;
  const counts = {};
  for (const f of faqs) counts[f.category] = (counts[f.category] || 0) + 1;
  el.faqCountBadge.textContent = `${faqs.length} Official FAQs`;

  el.categoryList.innerHTML = Object.keys(counts)
    .sort()
    .map(
      (cat) => `
      <button class="category-btn" data-cat="${escapeHtml(cat)}">
        <span>${escapeHtml(cat)}</span>
        <span class="category-count">${counts[cat]}</span>
      </button>`
    )
    .join("");

  el.categoryList.querySelectorAll(".category-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const sample = faqs.find((f) => f.category === btn.dataset.cat);
      submitQuery(sample ? sample.question : btn.dataset.cat);
    });
  });
  renderManageList();
}

function renderManageList() {
  const q = (el.manageSearch?.value || "").toLowerCase();
  const list = currentFaqs.filter(
    (f) => !q || f.question.toLowerCase().includes(q) || f.category.toLowerCase().includes(q)
  );
  el.manageList.innerHTML = list
    .map(
      (f) => `
      <div class="manage-item">
        <div>
          <strong>${escapeHtml(f.question)}</strong>
          <small>${escapeHtml(f.category)} • ${escapeHtml(f.source || "Official")} • Updated: ${escapeHtml(f.last_updated || "-")}</small>
        </div>
        <div class="manage-actions">
          <button type="button" class="mini-btn edit-btn" data-id="${escapeHtml(f.id)}">Edit</button>
          <button type="button" class="mini-btn del del-btn" data-id="${escapeHtml(f.id)}">Delete</button>
        </div>
      </div>`
    )
    .join("");

  el.manageList.querySelectorAll(".edit-btn").forEach((b) => {
    b.addEventListener("click", () => loadFaqIntoForm(b.dataset.id));
  });
  el.manageList.querySelectorAll(".del-btn").forEach((b) => {
    b.addEventListener("click", () => deleteFaq(b.dataset.id));
  });
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabId));
  document.querySelectorAll(".tab-panel").forEach((p) => (p.hidden = p.dataset.panel !== tabId));
}

function loadFaqIntoForm(id) {
  const faq = currentFaqs.find((f) => f.id === id);
  if (!faq) return;
  el.editFaqId.value = faq.id;
  document.getElementById("faqCategory").value = faq.category;
  document.getElementById("faqSource").value = faq.source || "";
  document.getElementById("faqQuestion").value = faq.question;
  document.getElementById("faqAlts").value = (faq.alt_questions || []).join("\n");
  document.getElementById("faqKeywords").value = (faq.keywords || []).join(", ");
  document.getElementById("faqAnswer").value = faq.answer;
  el.saveFaqBtn.textContent = `Update ${faq.id}`;
  switchTab("tabAdd");
}

function resetFaqForm() {
  el.addFaqForm.reset();
  el.editFaqId.value = "";
  el.saveFaqBtn.textContent = "Save Official FAQ";
  el.adminFeedback.hidden = true;
}

async function refreshFaqs() {
  const res = await fetch(`${API_BASE}/api/faqs`);
  const data = await res.json();
  renderCategories(data.faqs || []);
}

async function deleteFaq(id) {
  if (!backendOnline || !confirm(`Delete official FAQ ${id}?`)) return;
  const res = await fetch(`${API_BASE}/api/faqs/${id}`, { method: "DELETE" });
  if (res.ok) await refreshFaqs();
}

async function initializeApp() {
  if (!window.location.protocol.startsWith("http")) {
    el.backToPortalLink.href = "../website/index.html";
  }
  try {
    const [healthRes, faqRes] = await Promise.all([
      fetch(`${API_BASE}/api/health`),
      fetch(`${API_BASE}/api/faqs`),
    ]);
    if (!healthRes.ok || !faqRes.ok) throw new Error();
    const health = await healthRes.json();
    const faqData = await faqRes.json();
    backendOnline = true;
    el.statusDot.classList.add("online");
    el.statusText.textContent = `Online • ${health.engine}`;
    el.modeBanner.hidden = true;
    renderCategories(faqData.faqs || []);
  } catch {
    backendOnline = false;
    el.statusDot.classList.remove("online");
    el.statusText.textContent = "Preview Mode (Offline)";
    el.modeBanner.hidden = false;
    renderCategories(FALLBACK_FAQS);
  }
}

function autoResizeInput() {
  el.userInput.style.height = "auto";
  el.userInput.style.height = Math.min(el.userInput.scrollHeight, 120) + "px";
}
function openSidebar() { el.sidebar.classList.add("open"); el.sidebarBackdrop.classList.add("open"); }
function closeSidebar() { el.sidebar.classList.remove("open"); el.sidebarBackdrop.classList.remove("open"); }

// Dark mode
if (localStorage.getItem("rec-theme") === "dark") {
  document.body.classList.add("dark");
  el.themeToggleBtn.textContent = "☀️";
}
el.themeToggleBtn.addEventListener("click", () => {
  document.body.classList.toggle("dark");
  const isDark = document.body.classList.contains("dark");
  el.themeToggleBtn.textContent = isDark ? "☀️" : "🌙";
  localStorage.setItem("rec-theme", isDark ? "dark" : "light");
});

// Events
el.openSidebarBtn.addEventListener("click", openSidebar);
el.closeSidebarBtn.addEventListener("click", closeSidebar);
el.sidebarBackdrop.addEventListener("click", closeSidebar);
el.chatForm.addEventListener("submit", (e) => { e.preventDefault(); submitQuery(el.userInput.value); });
el.userInput.addEventListener("input", autoResizeInput);
el.userInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submitQuery(el.userInput.value); }
});
document.querySelectorAll(".starter-chip, .pill-chip").forEach((btn) => {
  btn.addEventListener("click", () => submitQuery(btn.dataset.query));
});
el.newChatBtn.addEventListener("click", () => {
  transcript = [];
  el.messagesContainer.querySelectorAll(".message-row").forEach((n) => n.remove());
  if (el.welcomeCard) el.welcomeCard.style.display = "block";
  closeSidebar();
});
el.exportBtn.addEventListener("click", () => {
  if (!transcript.length) return;
  const text = transcript.map((m) => `[${m.time}] ${m.role === "user" ? "Student" : "REC Buddy"}:\n${m.text}\n`).join("\n---\n\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
  a.download = "REC-Buddy-Transcript.txt";
  a.click();
});

// Voice input
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SpeechRecognition) {
  const recognition = new SpeechRecognition();
  recognition.lang = "en-IN";
  el.voiceBtn.addEventListener("click", () => {
    try { recognition.start(); el.voiceBtn.classList.add("recording"); } catch { recognition.stop(); }
  });
  recognition.onresult = (e) => submitQuery(e.results[0][0].transcript);
  recognition.onend = () => el.voiceBtn.classList.remove("recording");
  recognition.onerror = () => el.voiceBtn.classList.remove("recording");
} else {
  el.voiceBtn.style.display = "none";
}

// Staff Modal Tabs & Forms
document.querySelectorAll(".tab-btn").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
el.openAdminBtn.addEventListener("click", () => { el.adminModal.hidden = false; renderManageList(); });
el.closeAdminModal.addEventListener("click", () => (el.adminModal.hidden = true));
el.adminModal.addEventListener("click", (e) => { if (e.target === el.adminModal) el.adminModal.hidden = true; });
el.resetEditBtn.addEventListener("click", resetFaqForm);
el.manageSearch.addEventListener("input", renderManageList);

el.addFaqForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  el.adminFeedback.hidden = false;
  el.adminFeedback.classList.remove("error");
  if (!backendOnline) {
    el.adminFeedback.classList.add("error");
    el.adminFeedback.textContent = "Start python backend/app.py to save official document updates.";
    return;
  }
  const editId = el.editFaqId.value;
  const payload = {
    category: document.getElementById("faqCategory").value,
    source: document.getElementById("faqSource").value.trim() || "Staff Updated Official Document",
    question: document.getElementById("faqQuestion").value.trim(),
    alt_questions: document.getElementById("faqAlts").value.split("\n").map((s) => s.trim()).filter(Boolean),
    keywords: document.getElementById("faqKeywords").value.split(",").map((s) => s.trim()).filter(Boolean),
    answer: document.getElementById("faqAnswer").value.trim(),
  };
  try {
    const res = await fetch(editId ? `${API_BASE}/api/faqs/${editId}` : `${API_BASE}/api/faqs`, {
      method: editId ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const out = await res.json();
    if (!res.ok) throw new Error(out.error || "Save failed");
    await refreshFaqs();
    resetFaqForm();
    el.adminFeedback.hidden = false;
    el.adminFeedback.textContent = editId ? "FAQ updated & embeddings rebuilt! ✅" : "New official FAQ saved & embeddings rebuilt! ✅";
  } catch (err) {
    el.adminFeedback.classList.add("error");
    el.adminFeedback.textContent = `Error: ${err.message}`;
  }
});

// Load .txt/.md file into import textarea
el.importFile.addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  el.importText.value = await file.text();
});

el.importDocForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  el.importFeedback.hidden = false;
  el.importFeedback.classList.remove("error");
  if (!backendOnline) {
    el.importFeedback.classList.add("error");
    el.importFeedback.textContent = "Start python backend/app.py to import documents.";
    return;
  }
  try {
    const res = await fetch(`${API_BASE}/api/documents/import`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        category: document.getElementById("importCategory").value.trim(),
        source: document.getElementById("importSource").value.trim(),
        text: el.importText.value,
      }),
    });
    const out = await res.json();
    if (!res.ok) throw new Error(out.error || "Import failed");
    await refreshFaqs();
    el.importText.value = "";
    el.importFeedback.textContent = `Imported ${out.count} official FAQ(s) & rebuilt embeddings! ✅`;
  } catch (err) {
    el.importFeedback.classList.add("error");
    el.importFeedback.textContent = err.message;
  }
});

// Analytics Modal
el.statsBtn.addEventListener("click", async () => {
  el.statsModal.hidden = false;
  if (!backendOnline) {
    el.statsBody.innerHTML = `<p class="modal-note">Start <code>python backend/app.py</code> to view live analytics, privacy shields triggered, and staff review queue.</p>`;
    return;
  }
  const d = await (await fetch(`${API_BASE}/api/analytics`)).json();
  const unanswered = d.recent_unanswered || [];
  const review = d.needs_review || [];
  el.statsBody.innerHTML = `
    <p class="modal-note"><strong>Embedding Engine:</strong> ${escapeHtml(d.embedding_mode)}</p>
    <div class="stats-grid-3">
      <div class="stat-tile"><div class="num">${d.total_faqs}</div><div class="lbl">Official FAQs</div></div>
      <div class="stat-tile"><div class="num">${d.total_queries}</div><div class="lbl">Questions Asked</div></div>
      <div class="stat-tile"><div class="num">${d.privacy_blocked}</div><div class="lbl">PII Blocked (🛡️)</div></div>
      <div class="stat-tile"><div class="num">${d.helpful_count}</div><div class="lbl">Useful (👍)</div></div>
      <div class="stat-tile"><div class="num">${d.unhelpful_count}</div><div class="lbl">Not Useful (👎)</div></div>
      <div class="stat-tile"><div class="num">${unanswered.length}</div><div class="lbl">Unanswered Queue</div></div>
    </div>
    <div>
      <div style="font-size:13px;font-weight:700;margin-bottom:5px;">Needs Staff Review (Voted 👎)</div>
      ${review.length ? `<ul class="unanswered-list">${review.map((r) => `<li><strong>${escapeHtml(r.id)}:</strong> ${escapeHtml(r.question)} (👍${r.up} / 👎${r.down})</li>`).join("")}</ul>` : `<p class="modal-note">All rated answers look good! 🎉</p>`}
    </div>
    <div>
      <div style="font-size:13px;font-weight:700;margin-bottom:5px;">Recent Unanswered Queries (Privacy-Sanitized)</div>
      ${unanswered.length ? `<ul class="unanswered-list">${unanswered.map((q) => `<li>${escapeHtml(q)}</li>`).join("")}</ul>` : `<p class="modal-note">None yet!</p>`}
    </div>
  `;
});
el.closeStatsModal.addEventListener("click", () => (el.statsModal.hidden = true));
el.statsModal.addEventListener("click", (e) => { if (e.target === el.statsModal) el.statsModal.hidden = true; });

initializeApp();
