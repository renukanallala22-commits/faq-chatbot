/* Raghu Engineering College Student Portal — FAQ Explorer + Embedded Chat Widget */

const API_BASE = window.location.protocol.startsWith("http")
  ? window.location.origin
  : "http://127.0.0.1:8000";

const FALLBACK_FAQS = [
  {
    category: "Courses",
    question: "What B.Tech courses are offered at Raghu Engineering College?",
    answer:
      "CSE, CSE (AI & ML), CSE (Data Science), CSE (Cyber Security), CSE (IoT), ECE, EEE, Mechanical, and Civil Engineering. M.Tech is offered in CSE, Power Electronics, Embedded Systems, Machine Design, and CAD/CAM.",
  },
  {
    category: "Fees & Scholarships",
    question: "What is the B.Tech tuition fee structure?",
    answer:
      "Category-A (Convenor Quota): approx. **₹80,800/year**. Category-B (Management Quota): approx. **₹1,00,000 – ₹2,00,000/year**. Merit waivers of 100% / 50% are available for top AP EAPCET rankers.",
  },
  {
    category: "Placements",
    question: "Tell me about placements and top recruiters",
    answer:
      "Top recruiters include **Amazon, Amadeus, HSBC, Pega Systems, Zoho, TCS, Infosys, Wipro, and Cognizant**. Contact Placement Cell: **+91 8297355115**.",
  },
  {
    category: "Hostel",
    question: "Are hostel facilities available for boys and girls?",
    answer:
      "Yes — separate AC & Non-AC hostels for boys and girls with Wi-Fi, study desks, hygienic mess, recreation areas, and security (in-out typically 8:30 AM – 10:00 PM).",
  },
  {
    category: "Transport",
    question: "What bus routes does the college cover?",
    answer:
      "Buses cover Visakhapatnam (Steel Plant, Gajuwaka, NAD, Maddilapalem, PM Palem), Vizianagaram, and Srikakulam. Annual fee approx. **₹36,000 – ₹42,000**.",
  },
];

let portalFaqs = [];
let activeCategory = "All";

const faqList = document.getElementById("faqList");
const faqFilters = document.getElementById("faqFilters");
const faqSearch = document.getElementById("faqSearch");
const chatFab = document.getElementById("chatFab");
const chatWidget = document.getElementById("chatWidget");
const closeWidgetBtn = document.getElementById("closeWidgetBtn");
const widgetMessages = document.getElementById("widgetMessages");
const widgetForm = document.getElementById("widgetForm");
const widgetText = document.getElementById("widgetText");

if (!window.location.protocol.startsWith("http")) {
  document.querySelectorAll('a[href="/chat/"]').forEach((a) => {
    a.href = "../frontend/index.html";
  });
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatText(text) {
  let html = escapeHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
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
  return out.join("<br />").replace(/<ul><br \/>/g, "<ul>").replace(/<br \/><\/ul>/g, "</ul>").replace(/<\/li><br \/>/g, "</li>");
}

function renderFilterPills() {
  const cats = ["All", ...Array.from(new Set(portalFaqs.map((f) => f.category))).sort()];
  faqFilters.innerHTML = cats
    .map(
      (c) => `<button class="filter-pill ${c === activeCategory ? "active" : ""}" data-cat="${escapeHtml(c)}">${escapeHtml(c)}</button>`
    )
    .join("");
  faqFilters.querySelectorAll(".filter-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeCategory = btn.dataset.cat;
      renderFilterPills();
      renderFaqs();
    });
  });
}

function renderFaqs() {
  const q = faqSearch.value.trim().toLowerCase();
  const filtered = portalFaqs.filter((f) => {
    const matchCat = activeCategory === "All" || f.category === activeCategory;
    const matchQ = !q || f.question.toLowerCase().includes(q) || f.answer.toLowerCase().includes(q) || f.category.toLowerCase().includes(q);
    return matchCat && matchQ;
  });

  if (!filtered.length) {
    faqList.innerHTML = `<p class="empty-msg">No FAQs matched "${escapeHtml(q)}". Try asking REC Buddy directly!</p>`;
    return;
  }

  faqList.innerHTML = filtered
    .map(
      (f, idx) => `
      <details class="faq-item" ${idx === 0 && !q ? "open" : ""}>
        <summary>
          <span>${escapeHtml(f.question)}</span>
          <span class="faq-tag">${escapeHtml(f.category)}</span>
        </summary>
        <div class="faq-answer">${formatText(f.answer)}</div>
      </details>
    `
    )
    .join("");
}

async function loadFaqs() {
  try {
    const res = await fetch(`${API_BASE}/api/faqs`);
    if (!res.ok) throw new Error();
    const data = await res.json();
    portalFaqs = data.faqs || FALLBACK_FAQS;
  } catch {
    portalFaqs = FALLBACK_FAQS;
  }
  renderFilterPills();
  renderFaqs();
}

faqSearch.addEventListener("input", renderFaqs);

// Floating Chat Widget Controls
function openWidget() {
  chatWidget.hidden = false;
  widgetText.focus();
}

function appendWidgetMsg(text, who) {
  const div = document.createElement("div");
  div.className = `w-msg ${who}`;
  div.innerHTML = formatText(text);
  widgetMessages.appendChild(div);
  widgetMessages.scrollTop = widgetMessages.scrollHeight;
  return div;
}

async function askWidget(question) {
  const q = (question || "").trim();
  if (!q) return;
  openWidget();
  const isPii = /\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b/.test(q) || /\b(password|otp|pin)\s*(is|=|:)/i.test(q);
  appendWidgetMsg(isPii ? "[Hidden by Privacy Shield]" : q, "user");
  const loading = appendWidgetMsg("Searching official documents...", "bot");
  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: q }),
    });
    if (!res.ok) throw new Error();
    const data = await res.json();
    let html = formatText(data.answer);
    if (data.source && !data.privacy_warning) {
      html += `<div style="margin-top:6px;padding-top:5px;border-top:1px dashed #e2e8f0;font-size:11px;color:#52627a;">📄 ${escapeHtml(data.source)} • ${escapeHtml(data.last_updated || "")}</div>`;
    }
    if (!data.privacy_warning && data.category !== "Greeting" && data.category !== "Friendly") {
      html += `<div style="margin-top:6px;font-size:11px;display:flex;align-items:center;gap:6px;">
        <span style="color:#52627a;">Was this useful?</span>
        <button type="button" class="w-fb" data-v="1" data-id="${escapeHtml(data.faq_id || "")}" style="border:1px solid #dde5f0;background:#fff;border-radius:999px;padding:2px 8px;cursor:pointer;font-size:11px;">👍 Yes</button>
        <button type="button" class="w-fb" data-v="0" data-id="${escapeHtml(data.faq_id || "")}" style="border:1px solid #dde5f0;background:#fff;border-radius:999px;padding:2px 8px;cursor:pointer;font-size:11px;">👎 No</button>
      </div>`;
    }
    loading.innerHTML = html;
    loading.querySelectorAll(".w-fb").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const helpful = btn.dataset.v === "1";
        btn.style.background = helpful ? "#d1fae5" : "#fee2e2";
        btn.style.fontWeight = "700";
        try {
          await fetch(`${API_BASE}/api/feedback`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ helpful, faq_id: btn.dataset.id || null }),
          });
        } catch {}
      });
    });
  } catch {
    loading.innerHTML = formatText(
      "Could not connect to the backend. Run `python backend/app.py` to search all 50 official FAQs, or please contact the office (08922-248001)."
    );
  }
  widgetMessages.scrollTop = widgetMessages.scrollHeight;
}

chatFab.addEventListener("click", () => {
  chatWidget.hidden = !chatWidget.hidden;
  if (!chatWidget.hidden) widgetText.focus();
});

closeWidgetBtn.addEventListener("click", () => (chatWidget.hidden = true));
document.getElementById("heroAskBtn").addEventListener("click", openWidget);

widgetForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const q = widgetText.value;
  widgetText.value = "";
  askWidget(q);
});

document.querySelectorAll(".widget-chips button").forEach((btn) => {
  btn.addEventListener("click", () => askWidget(btn.dataset.q));
});

document.querySelectorAll("[data-ask], .mini-prompt").forEach((btn) => {
  btn.addEventListener("click", () => askWidget(btn.dataset.ask || btn.dataset.query));
});

loadFaqs();
