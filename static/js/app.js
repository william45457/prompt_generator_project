(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const SECTIONS = ["Role","Objective","Reasoning Protocol","Tools","Constraints","Decision Policy","Output Format","Failure Handling","Safety Guardrails"];
  const state = { pattern: "", tools: [], cons: [], prompt: "", id: null };

  /* ---------- helpers ---------- */
  const api = async (path, opts) => {
    const res = await fetch(path, opts);
    let data = null;
    try { data = await res.json(); } catch (_) {}
    if (!res.ok) {
      const d = data && data.detail;
      const msg = Array.isArray(d) ? d.map((x) => x.msg).join("; ") : (d || `Request failed (${res.status})`);
      throw new Error(msg);
    }
    return data;
  };
  const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const toast = (msg) => { const t = $("toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 1800); };
  const val = (name) => document.querySelector(`input[name="${name}"]:checked`).value;

  /* ---------- theme ---------- */
  const root = document.documentElement;
  let saved = null;
  try { saved = localStorage.getItem("theme"); } catch (_) {}
  root.dataset.theme = saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  $("themeBtn").addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch (_) {}
  });

  /* ---------- chip inputs ---------- */
  function chipInput(boxId, inputId, list) {
    const box = $(boxId), input = $(inputId);
    const render = () => {
      box.querySelectorAll(".chip").forEach((c) => c.remove());
      list.forEach((text, i) => {
        const chip = document.createElement("span"); chip.className = "chip";
        chip.append(text);
        const x = document.createElement("button"); x.type = "button"; x.textContent = "×"; x.setAttribute("aria-label", `Remove ${text}`);
        x.onclick = () => { list.splice(i, 1); render(); };
        chip.append(x); box.insertBefore(chip, input);
      });
    };
    const add = () => { const v = input.value.replace(/,$/, "").trim(); if (v && !list.includes(v)) list.push(v); input.value = ""; render(); };
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === ",") { e.preventDefault(); add(); }
      else if (e.key === "Backspace" && !input.value && list.length) { list.pop(); render(); }
    });
    input.addEventListener("blur", add);
    box.addEventListener("click", () => input.focus());
    return render;
  }
  const renderTools = chipInput("toolsBox", "toolsInput", state.tools);
  const renderCons = chipInput("consBox", "consInput", state.cons);

  /* ---------- patterns ---------- */
  function renderPatterns(p) {
    const list = $("patternList");
    const items = [["", "Choose for me", "Reads your task and picks the best fit."], ...Object.entries(p).map(([k, v]) => [k, v.name, v.when])];
    items.forEach(([key, name, when], i) => {
      const label = document.createElement("label");
      const r = document.createElement("input"); r.type = "radio"; r.name = "pattern"; r.value = key; r.checked = i === 0;
      r.onchange = () => (state.pattern = key);
      const span = document.createElement("span"); span.append(name);
      const small = document.createElement("small"); small.textContent = when; span.append(small);
      label.append(r, span); list.append(label);
    });
  }

  /* ---------- result rendering ---------- */
  function showPrompt(text) {
    const out = $("promptOut"); out.replaceChildren();
    text.split("\n").forEach((line, i, arr) => {
      const m = line.match(/^(#{1,2}) (.*)$/);
      if (m) { const s = document.createElement("span"); s.className = "h" + m[1].length; s.textContent = m[2]; out.append(s); }
      else out.append(line + (i < arr.length - 1 ? "\n" : ""));
    });
  }
  function showScore(ev) {
    const arc = $("arc"), n = ev.score;
    arc.style.strokeDashoffset = 263.9 * (1 - n / 100);
    arc.style.stroke = n >= 85 ? "var(--ok)" : n >= 60 ? "var(--warn)" : "var(--bad)";
    $("scoreNum").textContent = n;
    $("scoreNote").textContent = n >= 85 ? "Passes the quality threshold." : n >= 60 ? "Usable, but some sections are missing." : "Needs work before an agent should run on it.";
    const checks = $("checks"); checks.replaceChildren();
    SECTIONS.forEach((s) => {
      const ok = !ev.missing_sections.includes(s);
      const li = document.createElement("li"); li.className = ok ? "pass" : "fail";
      const i = document.createElement("i"); i.textContent = ok ? "✓" : "!";
      li.append(i, s); checks.append(li);
    });
    const notes = $("notes"); notes.replaceChildren();
    ev.notes.forEach((t) => { const li = document.createElement("li"); li.textContent = t; notes.append(li); });
  }
  function show(prompt, ev, meta, id) {
    state.prompt = prompt; state.id = id ?? state.id;
    showPrompt(prompt); showScore(ev);
    $("meta").textContent = meta;
    ["copyBtn", "dlBtn", "refineBtn", "feedback"].forEach((x) => ($(x).disabled = false));
  }
  const nameOf = (key) => ($("patternList").querySelector(`input[value="${key}"]`)?.nextSibling.firstChild.textContent) || key;

  /* ---------- history ---------- */
  async function loadHistory() {
    try {
      const rows = await api("/api/history?limit=8");
      const ul = $("history"); ul.replaceChildren();
      if (!rows.length) { ul.innerHTML = '<li class="empty">No prompts saved yet.</li>'; return; }
      rows.forEach((r) => {
        const li = document.createElement("li"), b = document.createElement("button"); b.type = "button";
        const t = document.createElement("span"); t.className = "h-task"; t.textContent = r.task;
        const s = document.createElement("span"); s.className = "h-sub"; s.textContent = `${nameOf(r.pattern)}, score ${r.score}`;
        b.append(t, s); b.onclick = () => openSaved(r.id); li.append(b); ul.append(li);
      });
    } catch (_) {}
  }
  async function openSaved(id) {
    try {
      const row = await api(`/api/prompts/${id}`);
      const ev = await post("/api/evaluate", { prompt: row.prompt });
      show(row.prompt, ev, `${nameOf(row.pattern)}. Loaded from history.`, id);
      document.querySelector(".result").scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (e) { toast(e.message); }
  }

  /* ---------- actions ---------- */
  $("spec").addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $("formError"); err.textContent = "";
    const task = $("task").value.trim();
    if (task.length < 5) { err.textContent = "Describe the task in at least a few words."; $("task").focus(); return; }
    const btn = $("genBtn"); btn.disabled = true; btn.textContent = "Generating…";
    try {
      const d = await post("/api/generate", {
        task, pattern: state.pattern || null, tools: state.tools, constraints: state.cons,
        risk_level: val("risk"), autonomy: val("autonomy"), output_format: $("format").value,
      });
      const refs = d.iterations ? `${d.iterations} refinement${d.iterations > 1 ? "s" : ""}` : "no refinement needed";
      show(d.prompt, d.evaluation, `${nameOf(d.pattern)}. ${d.pattern_reason} Built in ${d.mode} mode, ${refs}.`, d.id);
      loadHistory();
    } catch (ex) { err.textContent = ex.message; }
    finally { btn.disabled = false; btn.textContent = "Generate prompt"; }
  });

  $("refineForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = $("feedback").value.trim();
    if (fb.length < 3) { toast("Describe the change you want."); return; }
    $("refineBtn").disabled = true;
    try {
      const d = await post("/api/refine", { prompt: state.prompt, feedback: fb });
      show(d.prompt, d.evaluation, `Change applied in ${d.mode} mode.`);
      $("feedback").value = "";
    } catch (ex) { toast(ex.message); }
    finally { $("refineBtn").disabled = false; }
  });

  $("copyBtn").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(state.prompt); }
    catch (_) { const r = document.createRange(); r.selectNodeContents($("promptOut")); getSelection().removeAllRanges(); getSelection().addRange(r); document.execCommand("copy"); }
    toast("Prompt copied");
  });
  $("dlBtn").addEventListener("click", () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([state.prompt], { type: "text/markdown" }));
    a.download = "agent-prompt.md"; a.click(); URL.revokeObjectURL(a.href);
    toast("Prompt downloaded");
  });

  /* ---------- boot ---------- */
  (async () => {
    try {
      const h = await api("/health");
      const s = $("status"); s.classList.add(h.mode === "llm" ? "on" : "off");
      const providerLabel = h.provider === "gemini" ? "Gemini connected" : "Claude connected";
      s.textContent = h.mode === "llm" ? providerLabel : "Offline mode (no API key)";
    } catch (_) { $("status").textContent = "Backend unreachable"; }
    try { renderPatterns(await api("/api/patterns")); } catch (_) {}
    loadHistory();
  })();
})();
