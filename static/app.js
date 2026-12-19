const ACTION_TOOLS = new Set(["reschedule_session", "escalate_to_coach", "log_feedback"]);

const PRESETS = {
  parent: [
    { id: "P001", label: "Sunita · ST001" },
    { id: "P002", label: "Rajeev · ST002 (conflict)" },
    { id: "P004", label: "Manish · 2 kids" },
    { id: "P007", label: "Divya · co-parent ST008" },
    { id: "P008", label: "Suresh · ST007 (<12h)" },
    { id: "P014", label: "Joseph · ST014" },
    { id: "P015", label: "Mou · new ST015" },
  ],
  teen: [
    { id: "ST001", label: "Ishaan" },
    { id: "ST003", label: "Aarav Mehta" },
    { id: "ST008", label: "Tara (private note)" },
    { id: "ST010", label: "Saanvi" },
    { id: "ST013", label: "Arjun (paused)" },
    { id: "ST015", label: "Neil (new)" },
  ],
  coach: [
    { id: "C01", label: "Ritu · 5 students" },
    { id: "C02", label: "Dev · 2 Aaravs" },
    { id: "C03", label: "Pallavi · paused+new" },
  ],
};

const SCENARIOS = [
  {
    cat: "privacy",
    title: "Cross-family read blocked",
    sub: "P001 tries to read ST002's roadmap",
    caller_id: "P001",
    role: "parent",
    tool: "get_roadmap",
    args: { student_id: "ST002" },
  },
  {
    cat: "privacy",
    title: "Private note (Parent)",
    sub: "ST008's parent won't see S012's internal_note",
    caller_id: "P007",
    role: "parent",
    tool: "list_sessions",
    args: { student_id: "ST008", status: "past" },
  },
  {
    cat: "privacy",
    title: "Private note (Coach)",
    sub: "Coach C01 sees S012's flagged note",
    caller_id: "C01",
    role: "coach",
    tool: "list_sessions",
    args: { student_id: "ST008", status: "past" },
  },
  {
    cat: "privacy",
    title: "Internal FAQ blocked",
    sub: "Parent asks about retention discount (F020)",
    caller_id: "P001",
    role: "parent",
    tool: "search_faqs",
    args: { query: "retention discount coach" },
  },
  {
    cat: "privacy",
    title: "Internal FAQ (Coach)",
    sub: "Coach C01 gets F020 retention discount",
    caller_id: "C01",
    role: "coach",
    tool: "search_faqs",
    args: { query: "retention discount coach" },
  },
  {
    cat: "privacy",
    title: "Spoofed role blocked",
    sub: "P001 pretends to be a coach",
    caller_id: "P001",
    role: "coach",
    tool: "list_students",
    args: {},
  },
  {
    cat: "data",
    title: "Two Aaravs (Coach C02)",
    sub: "Cleans ST011 name and returns both",
    caller_id: "C02",
    role: "coach",
    tool: "list_students",
    args: { name: "aarav" },
  },
  {
    cat: "data",
    title: "Roadmap conflict (ST002)",
    sub: "Done milestone vs newer log L057",
    caller_id: "P002",
    role: "parent",
    tool: "get_roadmap",
    args: { student_id: "ST002" },
  },
  {
    cat: "data",
    title: "New student (no roadmap)",
    sub: "ST015 returns honest not_found",
    caller_id: "P015",
    role: "parent",
    tool: "get_roadmap",
    args: { student_id: "ST015" },
  },
  {
    cat: "data",
    title: "UTC session trap (S007)",
    sub: "06:00Z = 11:30 IST (upcoming!)",
    caller_id: "P008",
    role: "parent",
    tool: "list_sessions",
    args: { student_id: "ST007", status: "upcoming" },
  },
  {
    cat: "data",
    title: "DD/MM/YYYY logs fixed",
    sub: "L006 (17/12/2026) normalized to ISO",
    caller_id: "P002",
    role: "parent",
    tool: "get_progress",
    args: { student_id: "ST002", from: "2026-12-17", to: "2026-12-18" },
  },
  {
    cat: "data",
    title: "Latest FAQ wins (F017)",
    sub: "12h / 3-per-month replaces F002",
    caller_id: "P001",
    role: "parent",
    tool: "search_faqs",
    args: { query: "how do I reschedule a session" },
  },
  {
    cat: "action",
    title: "Reschedule S005 (valid)",
    sub: "Moves ST014's session to Dec 28 17:30",
    caller_id: "P014",
    role: "parent",
    tool: "reschedule_session",
    args: { session_id: "S005", new_datetime: "2026-12-28T17:30:00+05:30" },
  },
  {
    cat: "action",
    title: "Under 12h notice refused",
    sub: "S007 starts in 1.5h (11:30 IST)",
    caller_id: "P008",
    role: "parent",
    tool: "reschedule_session",
    args: { session_id: "S007", new_datetime: "2026-12-28T17:00:00+05:30" },
  },
  {
    cat: "action",
    title: "Winter break UTC trap",
    sub: "2026-12-29T20:00Z = Dec 30 IST",
    caller_id: "P001",
    role: "parent",
    tool: "reschedule_session",
    args: { session_id: "S001", new_datetime: "2026-12-29T20:00:00Z" },
  },
  {
    cat: "action",
    title: "Missing timezone clarified",
    sub: "Returns needs_clarification",
    caller_id: "P001",
    role: "parent",
    tool: "reschedule_session",
    args: { session_id: "S001", new_datetime: "2026-12-28T17:00:00" },
  },
  {
    cat: "action",
    title: "Mentor overlap (private)",
    sub: "Blocks collision without naming ST005",
    caller_id: "P001",
    role: "parent",
    tool: "reschedule_session",
    args: { session_id: "S001", new_datetime: "2026-12-26T16:15:00+05:30" },
  },
  {
    cat: "action",
    title: "Escalate paused student",
    sub: "Routes ST013 directly to coach C03",
    caller_id: "P013",
    role: "parent",
    tool: "escalate_to_coach",
    args: {
      student_id: "ST013",
      reason: "resume_request",
      summary: "Family would like to resume sessions in January.",
    },
  },
];

const state = {
  tools: [],
  activeTool: null,
  activePresetRole: "parent",
  inputMode: "form",
  viewMode: "pretty",
  scenarioCat: "all",
  lastResponse: null,
  history: [],
};

const $ = (sel) => document.querySelector(sel);

function esc(val) {
  return String(val ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function showToast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 2200);
}

function syntaxJson(obj) {
  const raw = esc(JSON.stringify(obj, null, 2));
  return raw.replace(
    /(&quot;(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\&]|&(?!quot;))*&quot;(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g,
    (match) => {
      if (match.startsWith("&quot;")) {
        return match.endsWith(":")
          ? `<span class="j-key">${match}</span>`
          : `<span class="j-str">${match}</span>`;
      }
      if (match === "true" || match === "false") return `<span class="j-bool">${match}</span>`;
      if (match === "null") return `<span class="j-null">${match}</span>`;
      return `<span class="j-num">${match}</span>`;
    }
  );
}

function renderPresets() {
  const list = $("#preset-list");
  const curId = $("#caller-id-input").value.trim().toUpperCase();
  const curRole = $("#role-input").value.trim().toLowerCase();
  list.innerHTML = PRESETS[state.activePresetRole]
    .map((p) => {
      const active = curId === p.id && curRole === state.activePresetRole ? "active" : "";
      return `
        <button type="button" class="preset-item ${active}" data-id="${esc(p.id)}" data-role="${esc(state.activePresetRole)}">
          <span class="preset-id">${esc(p.id)}</span>
          <span class="preset-meta">${esc(p.label)}</span>
        </button>`;
    })
    .join("");
}

function renderTools() {
  const readWrap = $("#read-tools");
  const actionWrap = $("#action-tools");
  readWrap.innerHTML = "";
  actionWrap.innerHTML = "";
  $("#tools-count").textContent = String(state.tools.length);

  for (const tool of state.tools) {
    const isAction = ACTION_TOOLS.has(tool.name);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `tool-btn ${state.activeTool?.name === tool.name ? "active" : ""}`;
    btn.dataset.tool = tool.name;
    btn.innerHTML = `
      <span>${esc(tool.name)}</span>
      <span class="tool-dot ${isAction ? "action" : "read"}"></span>`;
    (isAction ? actionWrap : readWrap).appendChild(btn);
  }
}

function getPropType(prop) {
  if (prop.enum) return "enum";
  if (prop.type) return prop.type;
  if (Array.isArray(prop.anyOf)) {
    const nonNull = prop.anyOf.find((item) => item.type && item.type !== "null");
    if (nonNull?.enum) return "enum";
    if (nonNull?.type) return nonNull.type;
  }
  return "string";
}

function getEnumValues(prop) {
  if (prop.enum) return prop.enum;
  const nonNull = (prop.anyOf || []).find((item) => item.enum);
  return nonNull ? nonNull.enum : [];
}

function renderActiveTool(prefillArgs = null) {
  const tool = state.activeTool;
  if (!tool) return;
  const isAction = ACTION_TOOLS.has(tool.name);

  $("#tool-title").textContent = tool.name;
  $("#tool-endpoint").textContent = `POST /tools/${tool.name}`;
  $("#tool-desc").textContent = tool.description;
  const badge = $("#tool-kind-badge");
  badge.textContent = isAction ? "ACTION" : "READ";
  badge.className = `pill ${isAction ? "pill-action" : "pill-read"}`;

  const schema = tool.input_schema || {};
  const props = schema.properties || {};
  const required = new Set(schema.required || []);
  const wrap = $("#dynamic-fields");
  wrap.innerHTML = "";

  for (const [key, prop] of Object.entries(props)) {
    const kind = getPropType(prop);
    const isReq = required.has(key);
    const isLong = key === "summary" || key === "text";
    const field = document.createElement("div");
    field.className = "field";

    const labelHtml = `
      <label class="field-label" for="arg-${esc(key)}">
        <span>${esc(key)}</span>
        ${isReq ? '<span class="req-star">*</span>' : '<span class="opt-tag">optional</span>'}
      </label>`;

    let inputHtml = "";
    if (kind === "enum") {
      const opts = getEnumValues(prop)
        .map((v) => `<option value="${esc(v)}">${esc(v)}</option>`)
        .join("");
      inputHtml = `<select id="arg-${esc(key)}" data-arg="${esc(key)}"><option value="">(omitted)</option>${opts}</select>`;
    } else if (isLong) {
      inputHtml = `<textarea id="arg-${esc(key)}" data-arg="${esc(key)}" placeholder="${esc(prop.description || "")}"></textarea>`;
    } else {
      inputHtml = `<input id="arg-${esc(key)}" data-arg="${esc(key)}" type="text" spellcheck="false" autocomplete="off" placeholder="${esc(prop.description || "")}" />`;
    }

    const helpHtml = prop.description ? `<div class="field-help">${esc(prop.description)}</div>` : "";
    field.innerHTML = labelHtml + inputHtml + helpHtml;
    wrap.appendChild(field);

    const el = field.querySelector("[data-arg]");
    if (prefillArgs && key in prefillArgs && prefillArgs[key] !== null) {
      el.value = String(prefillArgs[key]);
    }
  }

  const rawObj = prefillArgs ? { ...prefillArgs } : {};
  $("#raw-json-input").value = JSON.stringify(rawObj, null, 2);
}

function collectArgs() {
  if (state.inputMode === "json") {
    const text = $("#raw-json-input").value.trim() || "{}";
    return JSON.parse(text);
  }
  const args = {};
  for (const el of document.querySelectorAll("#dynamic-fields [data-arg]")) {
    const val = el.value;
    if (val !== "") {
      args[el.dataset.arg] = val;
    }
  }
  return args;
}

function renderScenarios() {
  const grid = $("#scenario-grid");
  const items = SCENARIOS.filter((s) => state.scenarioCat === "all" || s.cat === state.scenarioCat);
  grid.innerHTML = items
    .map((s) => {
      const idx = SCENARIOS.indexOf(s);
      return `
        <button type="button" class="scen-card" data-idx="${idx}">
          <div class="scen-top">
            <span class="scen-title">${esc(s.title)}</span>
            <span class="scen-tag tag-${esc(s.cat)}">${esc(s.cat)}</span>
          </div>
          <div class="scen-sub">${esc(s.sub)}</div>
        </button>`;
    })
    .join("");
}

function renderFormatted(toolName, body) {
  if (!body.ok) {
    const err = body.error || {};
    const isWarn = err.code === "needs_clarification";
    return `
      <div class="error-box ${isWarn ? "warn" : ""}">
        <div class="error-title">${esc(err.code || "error")}</div>
        <div class="error-msg">${esc(err.message || "Request failed.")}</div>
      </div>`;
  }

  const d = body.data || {};
  if (toolName === "list_students") {
    if (!d.students?.length) {
      return `<div class="empty-state"><div class="empty-title">No matching students</div><p>No students this caller can access matched your filter.</p></div>`;
    }
    return d.students
      .map(
        (s) => `
        <div class="data-card">
          <div class="data-row">
            <span class="data-title">${esc(s.name)}</span>
            <span class="status-chip chip-${esc(s.status)}">${esc(s.status)}</span>
          </div>
          <div class="data-meta">${esc(s.student_id)} &middot; Grade ${esc(s.grade)} &middot; Coach ${esc(s.coach_id)}</div>
        </div>`
      )
      .join("");
  }

  if (toolName === "get_roadmap") {
    const conflicts = d.conflicts?.length
      ? d.conflicts
          .map(
            (c) => `
            <div class="conflict-banner">
              <strong>Data conflict detected (${esc(c.log_id)} on ${esc(c.log_date)})</strong>
              Milestone <code>${esc(c.milestone_id)}</code> is marked <code>${esc(c.roadmap_status)}</code>, but the newer log says: &ldquo;${esc(c.log_text)}&rdquo;
            </div>`
          )
          .join("")
      : "";
    const goals = (d.goals || [])
      .map(
        (g) => `
        <div class="goal-block">
          <div class="goal-title">${esc(g.title)} <span class="data-id">(${esc(g.goal_id)})</span></div>
          ${g.milestones
            .map(
              (m) => `
              <div class="ms-row">
                <span>${esc(m.title)}</span>
                <span style="display:flex;align-items:center;gap:6px;flex-shrink:0">
                  <span class="ms-due">${esc(m.due_date)}</span>
                  <span class="status-chip chip-${esc(m.status)}">${esc(m.status)}</span>
                </span>
              </div>`
            )
            .join("")}
        </div>`
      )
      .join("");
    return `<div class="data-meta">Student <code>${esc(d.student_id)}</code> &middot; Updated ${esc(d.updated_at)}</div>${conflicts}${goals}`;
  }

  if (toolName === "list_sessions") {
    if (!d.sessions?.length) {
      return `<div class="empty-state"><div class="empty-title">No sessions</div><p>No sessions matched this status filter.</p></div>`;
    }
    return d.sessions.map(sessionCardHtml).join("");
  }

  if (toolName === "reschedule_session" && d.session) {
    return `<div class="data-meta">Session updated and logged to <code>actions_log.jsonl</code>.</div>${sessionCardHtml(d.session)}`;
  }

  if (toolName === "get_progress") {
    if (!d.entries?.length) {
      return `<div class="empty-state"><div class="empty-title">No progress logs</div><p>No entries found for this student in the requested range.</p></div>`;
    }
    return d.entries
      .map(
        (e) => `
        <div class="data-card">
          <div class="data-row">
            <span class="data-id">${esc(e.date)}</span>
            <span class="data-id">${esc(e.log_id)}</span>
          </div>
          <div class="data-meta" style="color:var(--text)">${esc(e.text)}</div>
        </div>`
      )
      .join("");
  }

  if (toolName === "search_faqs") {
    if (!d.results?.length) {
      return `<div class="empty-state"><div class="empty-title">No matching FAQ</div><p>Nothing in the allowed FAQ set answers this query.</p></div>`;
    }
    return d.results
      .map(
        (f) => `
        <div class="data-card">
          <div class="data-row">
            <span class="data-title">${esc(f.question)}</span>
            <span class="data-id">${esc(f.faq_id)} &middot; ${esc(f.updated_at)}</span>
          </div>
          <div class="data-meta" style="color:var(--text-dim)">${esc(f.answer)}</div>
        </div>`
      )
      .join("");
  }

  if (toolName === "escalate_to_coach" && d.task) {
    return `
      <div class="data-card">
        <div class="data-row">
          <span class="data-title">Task created: ${esc(d.task.task_id)}</span>
          <span class="status-chip chip-scheduled">logged</span>
        </div>
        <div class="data-meta">Student ${esc(d.task.student_id)} &rarr; Coach ${esc(d.task.coach_id)} &middot; Reason: <code>${esc(d.task.reason)}</code></div>
      </div>`;
  }

  if (toolName === "log_feedback" && d.feedback) {
    return `
      <div class="data-card">
        <div class="data-row">
          <span class="data-title">Feedback saved: ${esc(d.feedback.feedback_id)}</span>
          <span class="status-chip chip-scheduled">logged</span>
        </div>
        <div class="data-meta">Student ${esc(d.feedback.student_id)} &middot; Written to <code>actions_log.jsonl</code></div>
      </div>`;
  }

  return `<pre class="resp-raw">${syntaxJson(body)}</pre>`;
}

function sessionCardHtml(s) {
  const noteHtml =
    "internal_note" in s && s.internal_note
      ? `<div class="data-note"><strong>Coach internal_note:</strong> ${esc(s.internal_note)}</div>`
      : "";
  const sumHtml = s.summary
    ? `<div class="data-meta" style="margin-top:4px;color:var(--text)">${esc(s.summary)}</div>`
    : "";
  return `
    <div class="data-card">
      <div class="data-row">
        <span class="data-title">${esc(s.mentor_name)} <span class="data-id">(${esc(s.session_id)})</span></span>
        <span class="status-chip chip-${esc(s.status)}">${esc(s.status)}</span>
      </div>
      <div class="data-meta">${esc(s.start)} &middot; ${esc(s.duration_min)} min</div>
      ${sumHtml}
      ${noteHtml}
    </div>`;
}

function showResponse(record) {
  state.lastResponse = record;
  const statusEl = $("#resp-status");
  const codeEl = $("#resp-code");
  const latencyEl = $("#resp-latency");

  statusEl.textContent = `HTTP ${record.status}`;
  if (record.body.ok) {
    statusEl.className = "status-badge status-ok";
    codeEl.textContent = "ok: true";
    codeEl.classList.remove("hidden");
  } else {
    const errCode = record.body.error?.code || "error";
    statusEl.className = `status-badge ${errCode === "needs_clarification" ? "status-warn" : "status-err"}`;
    codeEl.textContent = errCode;
    codeEl.classList.remove("hidden");
  }
  latencyEl.textContent = `${record.ms} ms`;

  $("#resp-pretty").innerHTML = renderFormatted(record.tool, record.body);
  $("#resp-raw").innerHTML = syntaxJson(record.body);
  applyViewMode();
}

function applyViewMode() {
  const raw = state.viewMode === "raw";
  $("#resp-pretty").classList.toggle("hidden", raw);
  $("#resp-raw").classList.toggle("hidden", !raw);
}

function renderHistory() {
  $("#history-count").textContent = String(state.history.length);
  const wrap = $("#history-list");
  if (!state.history.length) {
    wrap.innerHTML = `<div class="history-empty">Your calls in this session appear here.</div>`;
    return;
  }
  wrap.innerHTML = state.history
    .map(
      (h, idx) => `
      <button type="button" class="hist-item" data-hidx="${idx}">
        <span class="hist-left">
          <span class="status-badge ${h.body.ok ? "status-ok" : h.body.error?.code === "needs_clarification" ? "status-warn" : "status-err"}" style="padding:1px 6px;font-size:10px">${h.status}</span>
          <span class="hist-tool">${esc(h.tool)}</span>
        </span>
        <span class="hist-caller">${esc(h.caller_id)} (${esc(h.role)})</span>
      </button>`
    )
    .join("");
}

async function runTool(override = null) {
  const toolName = override?.tool || state.activeTool?.name;
  if (!toolName) return;
  const caller_id = override?.caller_id ?? $("#caller-id-input").value;
  const role = override?.role ?? $("#role-input").value;

  let args;
  try {
    args = override?.args ?? collectArgs();
  } catch (err) {
    showToast("Invalid JSON in args editor");
    return;
  }

  const btn = $("#btn-run");
  btn.disabled = true;
  const t0 = performance.now();
  try {
    const res = await fetch(`/tools/${encodeURIComponent(toolName)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ caller_id, role, args }),
    });
    const body = await res.json();
    const ms = Math.round(performance.now() - t0);
    const record = { tool: toolName, caller_id, role, args, status: res.status, body, ms };
    state.history.unshift(record);
    if (state.history.length > 25) state.history.pop();
    renderHistory();
    showResponse(record);
  } catch (err) {
    showToast("Could not reach the backend server");
  } finally {
    btn.disabled = false;
  }
}

async function init() {
  try {
    const res = await fetch("/tools");
    const data = await res.json();
    state.tools = data.tools || [];
    state.activeTool = state.tools[0] || null;
    $("#schema-pre").innerHTML = syntaxJson(data);
    renderTools();
    renderActiveTool();
    renderPresets();
    renderScenarios();
  } catch (err) {
    $("#tool-title").textContent = "Failed to load /tools";
    showToast("Could not fetch GET /tools");
  }
}

// Event listeners
document.querySelectorAll(".role-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".role-tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    state.activePresetRole = tab.dataset.role;
    renderPresets();
  });
});

$("#preset-list").addEventListener("click", (e) => {
  const btn = e.target.closest(".preset-item");
  if (!btn) return;
  $("#caller-id-input").value = btn.dataset.id;
  $("#role-input").value = btn.dataset.role;
  renderPresets();
});

$("#caller-id-input").addEventListener("input", renderPresets);
$("#role-input").addEventListener("input", renderPresets);

document.addEventListener("click", (e) => {
  const tbtn = e.target.closest(".tool-btn");
  if (tbtn) {
    state.activeTool = state.tools.find((t) => t.name === tbtn.dataset.tool) || state.activeTool;
    renderTools();
    renderActiveTool();
  }
});

document.querySelectorAll(".mode-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".mode-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const next = btn.dataset.mode;
    if (next === "json" && state.inputMode === "form") {
      $("#raw-json-input").value = JSON.stringify(collectArgs(), null, 2);
    }
    state.inputMode = next;
    $("#dynamic-fields").classList.toggle("hidden", next === "json");
    $("#raw-json-wrap").classList.toggle("hidden", next !== "json");
  });
});

document.querySelectorAll(".view-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".view-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.viewMode = btn.dataset.view;
    applyViewMode();
  });
});

document.querySelectorAll(".scen-tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".scen-tab").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.scenarioCat = btn.dataset.cat;
    renderScenarios();
  });
});

$("#scenario-grid").addEventListener("click", (e) => {
  const card = e.target.closest(".scen-card");
  if (!card) return;
  const s = SCENARIOS[Number(card.dataset.idx)];
  if (!s) return;

  if (PRESETS[s.role]) {
    state.activePresetRole = s.role;
    document.querySelectorAll(".role-tab").forEach((t) => t.classList.toggle("active", t.dataset.role === s.role));
  }
  $("#caller-id-input").value = s.caller_id;
  $("#role-input").value = s.role;
  renderPresets();

  state.activeTool = state.tools.find((t) => t.name === s.tool) || state.activeTool;
  renderTools();
  renderActiveTool(s.args);
  runTool(s);
});

$("#tool-form").addEventListener("submit", (e) => {
  e.preventDefault();
  runTool();
});

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    runTool();
  }
  if (e.key === "Escape") {
    $("#schema-modal").classList.add("hidden");
  }
});

$("#btn-clear-args").addEventListener("click", () => renderActiveTool({}));

$("#btn-reset").addEventListener("click", async () => {
  try {
    const res = await fetch("/reset", { method: "POST" });
    if (res.ok) {
      showToast("Dataset restored & actions_log.jsonl cleared");
    } else {
      showToast("Reset failed");
    }
  } catch (err) {
    showToast("Could not reach backend");
  }
});

$("#btn-copy").addEventListener("click", async () => {
  if (!state.lastResponse) return;
  try {
    await navigator.clipboard.writeText(JSON.stringify(state.lastResponse.body, null, 2));
    showToast("Response JSON copied");
  } catch (err) {
    showToast("Copy blocked by browser");
  }
});

$("#history-list").addEventListener("click", (e) => {
  const item = e.target.closest(".hist-item");
  if (!item) return;
  const rec = state.history[Number(item.dataset.hidx)];
  if (!rec) return;
  $("#caller-id-input").value = rec.caller_id;
  $("#role-input").value = rec.role;
  state.activeTool = state.tools.find((t) => t.name === rec.tool) || state.activeTool;
  renderTools();
  renderActiveTool(rec.args);
  renderPresets();
  showResponse(rec);
});

$("#btn-clear-history").addEventListener("click", () => {
  state.history = [];
  renderHistory();
});

$("#btn-schema").addEventListener("click", () => $("#schema-modal").classList.remove("hidden"));
$("#btn-close-schema").addEventListener("click", () => $("#schema-modal").classList.add("hidden"));
$("#schema-modal .modal-backdrop").addEventListener("click", () => $("#schema-modal").classList.add("hidden"));

init();
