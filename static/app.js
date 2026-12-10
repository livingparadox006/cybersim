const API = "";
let scenarios = [];
let currentSession = null;
let currentScenario = null;
let currentNode = null;
let lastOutcome = null;
let view = "catalog";
let bookPage = 0;
let flipping = false;
let flipDir = "next";

const $ = (sel) => document.querySelector(sel);

function toast(msg, kind) {
  const stack = $("#toastStack");
  const el = document.createElement("div");
  el.className = "toast" + (kind ? " " + kind : "");
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

async function api(path, opts) {
  const res = await fetch(API + path, Object.assign({ headers: { "Content-Type": "application/json" } }, opts || {}));
  let data = null;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) data = await res.json();
  else data = await res.text();
  if (!res.ok) {
    const msg = (data && data.error) ? data.error : (typeof data === "string" ? data : "Request failed");
    throw new Error(msg);
  }
  return data;
}

function setView(name) {
  view = name;
  document.querySelectorAll(".nav-link").forEach(b => b.classList.toggle("active", b.dataset.view === name));
  render();
}

function render() {
  const glow = document.getElementById("glowOverlay");
  if (glow) glow.classList.remove("on");
  const v = $("#view");
  if (view === "catalog") v.innerHTML = renderCatalog();
  else if (view === "play") v.innerHTML = renderPlay();
  else if (view === "outcome") v.innerHTML = renderOutcome();
  else if (view === "history") v.innerHTML = renderHistoryPlaceholder();
  else if (view === "knowledge") v.innerHTML = renderKnowledgePlaceholder();
  bindEvents();
  if (view === "history") loadHistory();
  if (view === "knowledge") loadKnowledge();
}

function esc(s) { if (s == null) return ""; return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }
function signed(n) { return (n >= 0 ? "+" : "") + n; }

function renderCatalog() {
  if (!scenarios.length) return '<div class="empty">Loading scenarios…</div>';

  const faces = [];
  faces.push(coverFace());
  faces.push(spacerFace("for whoever opens this next"));
  for (let i = 0; i < scenarios.length; i++) {
    faces.push(scenarioTitleFace(i));
    faces.push(scenarioContentsFace(i));
  }
  faces.push(spacerFace("The end"));
  faces.push(endFace());

  return `
    <div class="book-ui">
      <div id="stage" aria-label="Book. Drag a page, tap a side, or use the arrow keys to turn pages.">
        <div class="book at-start" id="book"><div class="board"></div></div>
      </div>
      <div class="bar">
        <button id="prev" type="button">Previous page</button>
        <span id="count" aria-live="polite"></span>
        <button id="next" type="button">Next page</button>
      </div>
      <div class="hint">Drag a page, tap a side, or press the arrow keys.</div>
      <div id="src" style="display:none">
        ${faces.map(f => `<div>${f}</div>`).join("")}
      </div>
    </div>
  `;
}

function coverFace() {
  return `
    <div class="pg cover">
      <h1>CyberSim</h1>
      <span>Incident Response Playbook Simulator</span>
    </div>
  `;
}

function spacerFace(text) {
  return `
    <div class="pg mid">
      <div class="orn">❦</div>
      <p>${text || ""}</p>
    </div>
  `;
}

function endFace() {
  return `
    <div class="pg mid">
      <div class="orn">❦</div>
      <p>Close the book gently.<br>It will keep your place.</p>
    </div>
  `;
}

function scenarioTitleFace(i) {
  const s = scenarios[i];
  return `
    <div class="pg f">
      <h2>${esc(s.title)}</h2>
      <div class="rule"></div>
      <div class="scenario-meta">
        <span class="badge cat">${esc(s.category)}</span>
        <span class="badge ${esc(s.difficulty)}">${esc(s.difficulty)}</span>
        <span class="badge">${s.estimatedMinutes} min</span>
        <span class="badge">${s.questions || 0} questions</span>
      </div>
      <p class="summary">${esc(s.summary)}</p>
      <div class="byline">Filed under: ${(s.tags||[]).map(t=>esc(t)).join(", ") || "general"}</div>
      <div class="actions" style="margin-top:auto;">
        <button class="book-btn primary" data-start="${s.id}">Open Questions</button>
      </div>
    </div>
  `;
}

function scenarioContentsFace(i) {
  const s = scenarios[i];
  return `
    <div class="pg k">
      <div class="rh">${esc(s.title)}</div>
      <h2>Contents</h2>
      <ul class="toc">
        ${scenarios.map((sc, j) => `<li data-goto="${j}" class="${j===i?'active':''}">${j+1}. ${esc(sc.title)}</li>`).join("")}
      </ul>
      <div class="num">${i + 1} of ${scenarios.length}</div>
    </div>
  `;
}

/* ---- Book engine (curl-strip page turn, adapted from your sample) ---- */
let bookLeaves = [], bookCur = 0, bookN = 0, bookDrag = null, bookRaf = null;
let bookKeysBound = false;
const BOOK_K = 14;
const BOOK_REDUCED = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
const BOOK_BEND = BOOK_REDUCED ? 0 : 62;
const BOOK_DUR = BOOK_REDUCED ? 120 : 1100;

function initBook() {
  const stage = document.getElementById("stage");
  const book = document.getElementById("book");
  const faces = Array.prototype.slice.call(document.querySelectorAll("#src > div"));
  if (!faces.length) return;

  bookN = faces.length / 2;
  bookLeaves = [];
  bookDrag = null;
  bookCur = Math.max(0, Math.min(bookCur, bookN));

  // Clear existing leaves
  while (book.children.length > 1) book.removeChild(book.children[1]);

  for (let li = 0; li < bookN; li++) {
    const leaf = document.createElement("div");
    leaf.className = "leaf";
    leaf._strips = []; leaf._A = 0; leaf._raf = 0;
    let parent = leaf;
    for (let i = 0; i < BOOK_K; i++) {
      const st = document.createElement("div");
      st.className = "strip";
      st.style.width = `calc(var(--w) / ${BOOK_K} + .7px)`;
      st.style.left = i === 0 ? "0" : `calc(var(--w) / ${BOOK_K})`;
      st.appendChild(mkFace("f", i, faces[li * 2]));
      st.appendChild(mkFace("b", i, faces[li * 2 + 1]));
      parent.appendChild(st);
      leaf._strips.push(st);
      parent = st;
    }
    book.appendChild(leaf);
    bookLeaves.push(leaf);
  }

  // Accessibility: each page is duplicated once per curl strip, so hide the
  // duplicate copies from assistive tech and the tab order.
  bookLeaves.forEach((leaf) => {
    leaf._strips.forEach((st, i) => {
      if (i === 0) return;
      st.setAttribute("aria-hidden", "true");
      st.querySelectorAll("button, a, input, [tabindex]").forEach((el) => el.setAttribute("tabindex", "-1"));
    });
  });

  document.getElementById("prev").onclick = () => bookFlip(-1);
  document.getElementById("next").onclick = () => bookFlip(1);
  if (!bookKeysBound) {
    bookKeysBound = true;
    document.addEventListener("keydown", (e) => {
      if (view !== "catalog") return;
      if (e.key === "ArrowRight") bookFlip(1);
      if (e.key === "ArrowLeft") bookFlip(-1);
    });
  }

  // Delegated clicks: survive DOM rebuilds and pointer-capture quirks.
  stage.addEventListener("click", (e) => {
    const startEl = e.target.closest("[data-start]");
    if (startEl) {
      e.preventDefault();
      e.stopPropagation();
      startScenario(startEl.dataset.start);
      return;
    }
    const gotoEl = e.target.closest("[data-goto]");
    if (gotoEl) {
      e.preventDefault();
      e.stopPropagation();
      bookJumpToScenario(parseInt(gotoEl.dataset.goto, 10));
    }
  });

  // Whole-button glow (single unsliced overlay, from the Glow button reference).
  const glow = ensureGlowOverlay();
  stage.addEventListener("pointermove", (e) => {
    const btn = e.target && e.target.closest ? e.target.closest("[data-start]") : null;
    if (!btn || bookDrag) { glow.classList.remove("on"); return; }
    const r = btn.getBoundingClientRect();
    glow.style.left = r.left + "px";
    glow.style.top = r.top + "px";
    glow.style.width = r.width + "px";
    glow.style.height = r.height + "px";
    glow.style.setProperty("--gx", (e.clientX - r.left) + "px");
    glow.style.setProperty("--gy", (e.clientY - r.top) + "px");
    glow.classList.add("on");
  });
  stage.addEventListener("pointerleave", () => glow.classList.remove("on"));
  stage.addEventListener("pointerdown", () => glow.classList.remove("on"));

  stage.addEventListener("pointerdown", (e) => {
    // Never start a page drag from an interactive control inside the book.
    if (e.target.closest("button, a, input, label, [data-goto], [data-start]")) return;
    const r = book.getBoundingClientRect();
    const dir = e.clientX > r.left + r.width / 2 ? 1 : -1;
    if ((dir > 0 && bookCur >= bookN) || (dir < 0 && bookCur <= 0)) return;
    const leaf = dir > 0 ? bookLeaves[bookCur] : bookLeaves[bookCur - 1];
    bookStop(leaf);
    bookDrag = { dir, x: e.clientX, moved: false, p: 0, leaf, w: r.width / 2, target: leaf._A };
    stage.setPointerCapture(e.pointerId);
  });
  stage.addEventListener("pointermove", (e) => {
    if (!bookDrag) return;
    const dx = e.clientX - bookDrag.x;
    if (!bookDrag.moved) {
      if (Math.abs(dx) < 6) return;
      bookDrag.moved = true;
      bookDrag.leaf.style.zIndex = 100;
      bookFollow(bookDrag);
    }
    const p = bookDrag.dir > 0 ? -dx / bookDrag.w : dx / bookDrag.w;
    bookDrag.p = Math.max(0, Math.min(1, p));
    bookDrag.target = bookDrag.dir > 0 ? bookDrag.p * 180 : 180 - bookDrag.p * 180;
  });
  stage.addEventListener("pointerup", bookEnd);
  stage.addEventListener("pointercancel", bookEnd);

  bookLeaves.forEach((l, i) => bookRender(l, i < bookCur ? 180 : 0, 1));
  bookSetZ();
  bookUI();
}

function ensureGlowOverlay() {
  let glow = document.getElementById("glowOverlay");
  if (!glow) {
    glow = document.createElement("div");
    glow.id = "glowOverlay";
    glow.className = "glow-overlay";
    document.body.appendChild(glow);
    window.addEventListener("scroll", () => glow.classList.remove("on"), true);
    window.addEventListener("resize", () => glow.classList.remove("on"));
  }
  return glow;
}

function mkFace(side, i, src) {
  const f = document.createElement("div");
  f.className = "face " + side;
  const pg = document.createElement("div");
  pg.className = "pg " + (side === "f" ? "f" : "k") + " " + (src.getAttribute("data-c") || "");
  pg.innerHTML = src.innerHTML;
  const shift = side === "f" ? -i / BOOK_K : -(BOOK_K - 1 - i) / BOOK_K;
  pg.style.transform = `translateX(calc(var(--w) * ${shift}))`;
  f.appendChild(pg);
  const s = document.createElement("div");
  s.className = "shade";
  f.appendChild(s);
  return f;
}

const RAD = Math.PI / 180;
function bookRender(l, A, dir) {
  const b = (BOOK_BEND / BOOK_K) * Math.sin(A * RAD) * dir;
  let th = A;
  const S = l._strips;
  for (let i = 0; i < BOOK_K; i++) {
    if (i > 0) {
      th -= b;
      S[i].style.transform = `rotateY(${b.toFixed(3)}deg)`;
    } else {
      S[0].style.transform = `rotateY(${-A.toFixed(3)}deg)`;
    }
    S[i].style.setProperty("--s", Math.abs(Math.sin(th * RAD)).toFixed(3));
  }
  l._A = A;
}

function bookSetZ() {
  bookLeaves.forEach((l, i) => {
    l.style.zIndex = i < bookCur ? i + 1 : bookN - i;
  });
}
function bookEase(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
function bookStop(l) { if (l._raf) { cancelAnimationFrame(l._raf); l._raf = 0; } }

function bookAnimate(l, to, dir) {
  bookStop(l);
  l.style.zIndex = 100;
  const from = l._A;
  const ms = Math.max(BOOK_REDUCED ? 60 : 380, BOOK_DUR * Math.pow(Math.abs(to - from) / 180, 0.75));
  const t0 = performance.now();
  (function frame(now) {
    const t = Math.min(1, (now - t0) / ms);
    bookRender(l, from + (to - from) * bookEase(t), dir);
    if (t < 1) l._raf = requestAnimationFrame(frame);
    else { l._raf = 0; bookRender(l, to, dir); bookSetZ(); bookSyncPage(); }
  })(t0);
}
function bookFollow(d) {
  (function loop() {
    if (bookDrag !== d) return;
    const l = d.leaf;
    bookRender(l, l._A + (d.target - l._A) * 0.28, d.dir);
    l._raf = requestAnimationFrame(loop);
  })();
}
function bookEnd() {
  if (!bookDrag) return;
  const d = bookDrag;
  bookDrag = null;
  bookStop(d.leaf);
  if (!d.moved) { bookFlip(d.dir); return; }
  if (d.p > 0.3) {
    if (d.dir > 0) { bookCur++; bookAnimate(d.leaf, 180, 1); }
    else { bookCur--; bookAnimate(d.leaf, 0, -1); }
  } else {
    bookAnimate(d.leaf, d.dir > 0 ? 0 : 180, d.dir > 0 ? -1 : 1);
  }
  bookUI();
}
function bookFlip(dir) {
  if (dir > 0 && bookCur < bookN) {
    const l = bookLeaves[bookCur];
    bookCur++;
    bookAnimate(l, 180, 1);
  } else if (dir < 0 && bookCur > 0) {
    bookCur--;
    bookAnimate(bookLeaves[bookCur], 0, -1);
  }
  bookUI();
}
function bookUI() {
  const book = document.getElementById("book");
  const prevBtn = document.getElementById("prev");
  const nextBtn = document.getElementById("next");
  const count = document.getElementById("count");
  book.classList.toggle("at-start", bookCur === 0);
  book.classList.toggle("at-end", bookCur === bookN);
  prevBtn.disabled = bookCur === 0;
  nextBtn.disabled = bookCur === bookN;
  if (bookCur === 0) count.textContent = "Cover";
  else if (bookCur === bookN) count.textContent = "The end";
  else if (bookCur <= scenarios.length) count.textContent = `Chapter ${bookCur} of ${scenarios.length}`;
  else count.textContent = "Endpapers";
  bookSyncPage();
}
function bookSyncPage() {
  // Map leaf index to scenario index: leaf 1 = scenario 0, leaf 2 = scenario 1, etc.
  if (bookCur >= 1 && bookCur <= scenarios.length) {
    bookPage = bookCur - 1;
  }
}
function bookJumpToScenario(j) {
  // Leaf j+1 shows scenario j (front: title page, back: contents).
  const target = j + 1;
  if (target === bookCur) return;
  bookDrag = null; // cancel any in-progress drag before resetting leaves
  bookLeaves.forEach((l, i) => {
    bookStop(l);
    bookRender(l, i < target ? 180 : 0, 1);
  });
  bookCur = target;
  bookSetZ();
  bookUI();
}

function renderPlay() {
  if (!currentSession || !currentNode) {
    return `
      <h1>Simulation</h1>
      <div class="card">
        <p class="situation">No active session. Pick a scenario to begin.</p>
        ${scenarios.map(s => `
          <button class="choice" data-start="${s.id}">
            <span class="choice-label">${esc(s.title)}</span>
            <span class="choice-hint">${esc(s.category)} · ${esc(s.difficulty)} · ${s.estimatedMinutes} min</span>
          </button>`).join("")}
        <div style="margin-top:12px"><button class="btn" data-view="catalog">Back to the book</button></div>
      </div>`;
  }
  const node = currentNode;
  const sc = currentScenario;
  const scores = currentSession.scores;
  const isDecision = node.type === "decision";
  const choicesHtml = isDecision
    ? node.choices.map(c => `
        <button class="choice" data-choice="${c.id}">
          <span class="choice-label">${esc(c.label)}</span>
          <span class="choice-hint">Effects: containment ${signed(c.effects.containment)}, impact ${signed(c.effects.impact)}, compliance ${signed(c.effects.compliance)}, time +${c.effects.time}m</span>
        </button>
      `).join("")
    : `<div class="feedback-box">${esc(node.situation)}</div>`;

  const evidence = (node.evidence || []).map(e => `<li>${esc(e)}</li>`).join("");
  const stakeholders = (node.stakeholders || []).map(s => `<li>${esc(s)}</li>`).join("");
  const ref = node.reference || {};
  const refHtml = ref.topic ? `
    <div class="reference">
      <h4>Reference: ${esc(ref.topic)}</h4>
      <div class="section-title">Concepts</div>
      <ul>${(ref.concepts||[]).map(c=>`<li>${esc(c)}</li>`).join("")}</ul>
      <div class="section-title">Playbook</div>
      <ul>${(ref.playbook||[]).map(p=>`<li>${esc(p)}</li>`).join("")}</ul>
    </div>
  ` : "";

  const lastFb = currentSession.lastFeedback ? `<div class="feedback-box ${currentSession.lastFeedbackKind||""}">${esc(currentSession.lastFeedback)}</div>` : "";

  return `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <div>
        <h2>${esc(node.title)}</h2>
        <p style="color:var(--muted);font-size:13px;margin:0;">${esc(sc.title)} · ${esc(node.type)}</p>
      </div>
      <button class="btn" data-abandon="1">Abandon</button>
    </div>

    <div class="score-row">
      ${scoreBox("Containment", scores.containment)}
      ${scoreBox("Impact", scores.impact)}
      ${scoreBox("Compliance", scores.compliance)}
      ${scoreBox("Time (min)", scores.time, true)}
    </div>

    <div class="card">
      <div class="section-title">Situation</div>
      <div class="situation">${esc(node.situation)}</div>
      ${node.evidence && node.evidence.length ? `<div class="section-title">Evidence</div><ul class="evidence-list">${evidence}</ul>` : ""}
      ${node.stakeholders && node.stakeholders.length ? `<div class="section-title">Stakeholders</div><ul class="stakeholders">${stakeholders}</ul>` : ""}
      ${lastFb}
      ${isDecision ? `<div class="section-title">Choose an action</div>${choicesHtml}` : ""}
      ${refHtml}
    </div>
  `;
}

function scoreBox(label, value, isTime) {
  let cls = "";
  if (isTime) cls = value > 30 ? "bad" : value > 15 ? "warn" : "";
  else cls = value < 40 ? "bad" : value < 60 ? "warn" : "";
  const pct = isTime ? Math.min(100, value * 2) : value;
  return `<div class="score-box ${cls}">
    <div class="label">${label}</div>
    <div class="value">${value}</div>
    <div class="gauge"><div style="width:${pct}%"></div></div>
  </div>`;
}

function renderOutcome() {
  if (!lastOutcome) return '<div class="empty">No outcome yet.</div>';
  const o = lastOutcome;
  const gradeCls = o.grade;
  const bpPct = o.totalDecisions ? Math.round(o.bestPracticeCount / o.totalDecisions * 100) : 0;
  const userPath = o.userPath || [];
  const expertPath = o.expertPath || [];
  return `
    <h1>Debrief</h1>
    <div class="card" style="text-align:center;">
      <div class="outcome-grade ${gradeCls}">${o.grade}</div>
      <p style="color:var(--muted);">Overall score: ${o.overall}/100 · Best-practice decisions: ${o.bestPracticeCount}/${o.totalDecisions} (${bpPct}%)</p>
    </div>

    <div class="card">
      <h3>Score Breakdown</h3>
      <div class="score-row">
        ${scoreBox("Containment", o.breakdown.containment)}
        ${scoreBox("Impact", o.breakdown.impact)}
        ${scoreBox("Compliance", o.breakdown.compliance)}
        ${scoreBox("Time (min)", o.breakdown.time, true)}
      </div>
    </div>

    <div class="card">
      <h3>Your Choices</h3>
      <ul style="list-style:none;padding:0;">
        ${(o.userChoices||[]).map(c => `<li style="padding:6px 0;border-bottom:1px solid var(--border);color:${c.bestPractice?'var(--green)':'var(--muted)'};">
          ${c.bestPractice?'✓':'✗'} ${esc(c.label)}</li>`).join("")}
      </ul>
    </div>

    <div class="path-compare">
      <div class="path-col">
        <h4>Your Path</h4>
        <ul>${userPath.map(n=>`<li>${esc(n)}</li>`).join("")}</ul>
      </div>
      <div class="path-col">
        <h4>Expert Path</h4>
        <ul>${expertPath.map(n=>`<li>${esc(n)}</li>`).join("")}</ul>
      </div>
    </div>

    <div class="card">
      <h3>Key Lessons</h3>
      <ul class="lesson-list">${(o.lessons||[]).map(l=>`<li>${esc(l)}</li>`).join("")}</ul>
    </div>

    <div class="card">
      <h3>Runbook</h3>
      <ul>${(o.runbook||[]).map(r=>`<li>${esc(r)}</li>`).join("")}</ul>
    </div>

    <div style="display:flex;gap:10px;margin-top:16px;flex-wrap:wrap;">
      <button class="btn primary" data-export="md">Export Markdown</button>
      <button class="btn" data-export="json">Export JSON</button>
      <button class="btn" data-view="catalog">Back to Scenarios</button>
    </div>
  `;
}

function renderHistoryPlaceholder() {
  return '<h1>Session History</h1><div id="historyContent" class="card"><div class="empty">Loading…</div></div>';
}

async function loadHistory() {
  try {
    const list = await api("/api/sessions");
    const el = $("#historyContent");
    if (!list.length) { el.innerHTML = '<div class="empty">No sessions yet.</div>'; return; }
    let html = '<table class="history-table"><thead><tr><th>Scenario</th><th>Status</th><th>Score</th><th>Started</th><th></th></tr></thead><tbody>';
    for (const s of list) {
      html += `<tr>
        <td>${esc(s.title || s.scenarioId)}</td>
        <td>${esc(s.status || "")}</td>
        <td>${s.scores ? (s.scores.containment + s.scores.impact + s.scores.compliance) : "—"}</td>
        <td>${esc((s.startedAt||"").slice(0,19))}</td>
        <td><button class="btn" data-resume="${s.sessionId}">Open</button> <button class="btn danger" data-del="${s.sessionId}">Delete</button></td>
      </tr>`;
    }
    html += '</tbody></table>';
    el.innerHTML = html;
    bindEvents();
  } catch (e) {
    $("#historyContent").innerHTML = '<div class="empty">Failed to load history.</div>';
  }
}

function renderKnowledgePlaceholder() {
  return '<h1>Knowledge Base</h1><div class="knowledge-tabs" style="margin-bottom:12px;"><button class="btn" data-kb="cloud_security.md">Cloud Security</button> <button class="btn" data-kb="cryptography.md">Cryptography</button></div><div id="kbContent" class="knowledge-content"><div class="empty">Select a module above.</div></div>';
}

async function loadKnowledge(file) {
  const f = file || "cloud_security.md";
  try {
    const res = await fetch("/knowledge/" + f);
    const text = await res.text();
    $("#kbContent").innerHTML = simpleMarkdown(text);
  } catch (e) {}
}

function simpleMarkdown(md) {
  let html = esc(md);
  html = html.replace(/^### (.*)$/gm, "<h3>$1</h3>");
  html = html.replace(/^## (.*)$/gm, "<h2>$1</h2>");
  html = html.replace(/^# (.*)$/gm, "<h1>$1</h1>");
  html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/^- (.*)$/gm, "<li>$1</li>");
  html = html.replace(/(<li>.*<\/li>\n?)+/g, (m) => "<ul>" + m + "</ul>");
  // pipe tables
  html = html.replace(/(?:^\|.*\|[ \t]*$\n?)+/gm, (block) => {
    const rows = block.trim().split("\n").map(r => r.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim()));
    if (rows.length < 2) return block;
    const isSep = (r) => r.every(c => /^:?-{2,}:?$/.test(c));
    const body = rows.filter((r, i) => !(i === 1 && isSep(r)));
    const head = `<thead><tr>${body[0].map(c => `<th>${c}</th>`).join("")}</tr></thead>`;
    const rest = body.slice(1).map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("");
    return `<table>${head}<tbody>${rest}</tbody></table>\n`;
  });
  html = html.split(/\n{2,}/).map(block => {
    if (/^<(h[1-6]|ul|ol|table|pre)/.test(block.trim())) return block;
    if (block.trim() === "") return "";
    return "<p>" + block.replace(/\n/g, "<br>") + "</p>";
  }).join("\n");
  return html;
}

/* ---- Disable copying / pasting ---- */
function disableCopying() {
  document.addEventListener("contextmenu", (e) => e.preventDefault(), true);
  document.addEventListener("copy", (e) => e.preventDefault(), true);
  document.addEventListener("cut", (e) => e.preventDefault(), true);
  document.addEventListener("paste", (e) => e.preventDefault(), true);
  document.addEventListener("selectstart", (e) => e.preventDefault(), true);
  document.addEventListener("dragstart", (e) => e.preventDefault(), true);
  document.addEventListener("keydown", (e) => {
    const k = (e.key || "").toLowerCase();
    const mod = e.ctrlKey || e.metaKey;
    // Devtools / view-source shortcuts
    if (e.key === "F12" || (mod && e.shiftKey && ["i", "j", "c", "k"].includes(k))) {
      e.preventDefault();
      e.stopPropagation();
      return;
    }
    // Copy, select-all, cut, view-source, save-page
    if (mod && ["c", "a", "x", "u", "s"].includes(k)) {
      e.preventDefault();
      e.stopPropagation();
    }
  }, true);
}

function bindEvents() {
  document.querySelectorAll("[data-view]").forEach(el => {
    el.onclick = () => {
      if (el.dataset.view === "catalog") { currentSession = null; currentNode = null; lastOutcome = null; }
      setView(el.dataset.view);
    };
  });
  document.querySelectorAll("[data-choice]").forEach(el => {
    el.onclick = () => makeChoice(el.dataset.choice);
  });
  document.querySelectorAll("[data-abandon]").forEach(el => {
    el.onclick = () => { currentSession = null; currentNode = null; lastOutcome = null; setView("catalog"); };
  });
  document.querySelectorAll("[data-export]").forEach(el => {
    el.onclick = () => exportSession(el.dataset.export);
  });
  document.querySelectorAll("[data-resume]").forEach(el => {
    el.onclick = () => openSession(el.dataset.resume);
  });
  document.querySelectorAll("[data-del]").forEach(el => {
    el.onclick = () => deleteSession(el.dataset.del);
  });
  document.querySelectorAll("[data-kb]").forEach(el => {
    el.onclick = () => loadKnowledge(el.dataset.kb);
  });

  if (view === "catalog") {
    // Builds the book leaves and wires book navigation + delegated
    // clicks for [data-start] / [data-goto] (see initBook).
    initBook();
  } else {
    document.querySelectorAll("[data-start]").forEach(el => {
      el.onclick = () => startScenario(el.dataset.start);
    });
  }
}

async function startScenario(id) {
  try {
    const sc = scenarios.find(s => s.id === id);
    const res = await api("/api/session/start", { method: "POST", body: JSON.stringify({ scenarioId: id }) });
    currentScenario = sc;
    currentSession = { sessionId: res.sessionId, scores: res.scores, lastFeedback: null, lastFeedbackKind: null };
    currentNode = res.node;
    lastOutcome = null;
    setView("play");
  } catch (e) {
    toast(e.message, "error");
  }
}

async function makeChoice(choiceId) {
  if (!currentSession) return;
  try {
    const res = await api(`/api/session/${currentSession.sessionId}/choose`, {
      method: "POST", body: JSON.stringify({ choiceId })
    });
    currentSession.scores = res.scores;
    currentSession.lastFeedback = res.feedback;
    currentSession.lastFeedbackKind = res.bestPractice ? "good" : "bad";
    if (res.outcome) {
      lastOutcome = res.outcome;
      currentNode = res.node;
      setView("outcome");
    } else {
      currentNode = res.node;
      setView("play");
    }
  } catch (e) {
    toast(e.message, "error");
  }
}

async function openSession(id) {
  try {
    const res = await api(`/api/session/${id}`);
    const state = res.state;
    const sc = scenarios.find(s => s.id === state.scenarioId) || res.scenario;
    currentScenario = sc;
    currentSession = { sessionId: state.sessionId, scores: state.scores, lastFeedback: null, lastFeedbackKind: null };
    if (state.status === "completed") {
      const j = await api(`/api/session/${id}/export.json`);
      lastOutcome = j.outcome || null;
      currentNode = null;
      setView("outcome");
    } else {
      const full = await api(`/api/scenarios/${state.scenarioId}`);
      currentNode = full.nodes[state.currentNode];
      setView("play");
    }
  } catch (e) {
    toast(e.message, "error");
  }
}

async function deleteSession(id) {
  try {
    await api(`/api/session/${id}`, { method: "DELETE" });
    toast("Session deleted");
    loadHistory();
  } catch (e) {
    toast(e.message, "error");
  }
}

async function exportSession(fmt) {
  if (!currentSession) return;
  const ext = fmt === "md" ? "md" : "json";
  window.open(`/api/session/${currentSession.sessionId}/export.${ext}`, "_blank");
}

async function checkStatus() {
  try {
    const s = await api("/api/status");
    $("#statusDot").classList.add("ok");
    $("#statusLabel").textContent = `${s.scenarios} scenarios`;
  } catch (e) {
    $("#statusLabel").textContent = "offline";
  }
}

disableCopying();

async function init() {
  try {
    const dl = document.getElementById("dateline");
    if (dl) {
      const d = new Date();
      dl.textContent = "Vol. I · No. 1 · " + d.toLocaleDateString("en-US", { weekday:"long", year:"numeric", month:"long", day:"numeric" });
    }
  } catch (e) {}
  try {
    scenarios = await api("/api/scenarios");
  } catch (e) {
    scenarios = [];
    toast("Failed to load scenarios: " + e.message, "error");
  }
  checkStatus();
  setView("catalog");
}

document.addEventListener("DOMContentLoaded", init);
