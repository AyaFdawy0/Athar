"use strict";

const $ = (id) => document.getElementById(id);
const INDEX_STEPS = ["upload", "load", "chunk", "embed", "store"];
const QUERY_STEPS = ["tools", "generate"];
const TOOL_LABELS = {
    search_university_documents: "Searched documents",
    get_student_result: "Looked up student",
    check_pass_status: "Checked pass status",
    get_class_summary: "Summarised class",
};

const state = {
    history: [],          // [{role, content}] sent back for follow-up questions
    students: [],
    sort: {key: "student_id", dir: 1},
    busy: false,
};

/* ---------- helpers ---------- */
const fmtNum = (v) => Number(v || 0).toLocaleString();
const fmtCost = (v) => {
    const n = Number(v || 0);
    return "$" + (n === 0 ? "0.0000" : n < 0.0001 ? n.toFixed(8) : n.toFixed(4));
};
function setText(id, value) { const el = $(id); if (el) el.textContent = value; }
<<<<<<< HEAD
function on(id, type, handler) { const el = $(id); if (el) el.addEventListener(type, handler); }
const PAGE = document.body.dataset.page || "";
=======
>>>>>>> 5605b69 (create a smart university assistant)
function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
}
function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}
async function fetchJSON(url, options) {
    const response = await fetch(url, options);
    let data = {};
    try { data = await response.json(); } catch { /* non-JSON error page */ }
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status}).`);
    return data;
}

/* Minimal, safe Markdown: escape first, then add a few formatting rules. */
function renderMarkdown(text) {
    const inline = (s) => escapeHTML(s)
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\[([\w .,()\-]+\.(?:md|txt|pdf|docx)[^\]]*)\]/gi, '<span class="cite">$1</span>');
    const lines = String(text || "").split(/\r?\n/);
    let html = "", list = null;
    const close = () => { if (list) { html += `</${list}>`; list = null; } };
    for (const raw of lines) {
        const line = raw.trimEnd();
        let m;
        if ((m = line.match(/^\s*[-*•]\s+(.*)/))) {
            if (list !== "ul") { close(); html += "<ul>"; list = "ul"; }
            html += `<li>${inline(m[1])}</li>`;
        } else if ((m = line.match(/^\s*\d+[.)]\s+(.*)/))) {
            if (list !== "ol") { close(); html += "<ol>"; list = "ol"; }
            html += `<li>${inline(m[1])}</li>`;
        } else if ((m = line.match(/^#{1,6}\s+(.*)/))) {
            close(); html += `<h4>${inline(m[1])}</h4>`;
        } else if (!line.trim()) {
            close();
        } else {
            close(); html += `<p>${inline(line)}</p>`;
        }
    }
    close();
    return html;
}

/* ---------- pipeline sidebar ---------- */
function stepEl(step) { return document.querySelector(`.pipeline-steps li[data-step="${step}"]`); }
function setStep(step, status, detail = "") {
    const item = stepEl(step);
    if (!item) return;
    item.classList.remove("active", "done", "error", "skipped");
    if (status) item.classList.add(status);
    if (detail) item.querySelector("small").textContent = detail;
}
function resetSteps(steps) { steps.forEach((s) => stepEl(s)?.classList.remove("active", "done", "error", "skipped")); }
<<<<<<< HEAD
function setProgress(v) { if ($("pipeline-bar")) $("pipeline-bar").style.width = `${Math.max(0, Math.min(100, v))}%`; }
function logPipeline(message, status = "") {
    if (!$("pipeline-log")) return;
=======
function setProgress(v) { $("pipeline-bar").style.width = `${Math.max(0, Math.min(100, v))}%`; }
function logPipeline(message, status = "") {
>>>>>>> 5605b69 (create a smart university assistant)
    const item = el("li", status);
    const time = el("time", "", new Date().toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"}));
    item.append(time, document.createTextNode(message));
    $("pipeline-log").prepend(item);
}
function pipelineStart(label, indexing) {
<<<<<<< HEAD
    if ($("pipeline-log")) $("pipeline-log").innerHTML = "";
=======
    $("pipeline-log").innerHTML = "";
>>>>>>> 5605b69 (create a smart university assistant)
    setText("pipeline-file", label);
    setText("pipeline-state", indexing ? "Indexing" : "Answering");
    if (indexing) resetSteps(INDEX_STEPS);
    resetSteps(QUERY_STEPS);
    setProgress(indexing ? 3 : 15);
}
function pipelineFinish(ok, message) {
    setText("pipeline-state", ok ? "Complete" : "Error");
    setProgress(100);
    logPipeline(message, ok ? "done" : "error");
}

/* ---------- usage ---------- */
function renderUsage(snapshot) {
    const t = snapshot.totals;
    setText("input-tokens", fmtNum(t.input_tokens)); setText("input-cost", fmtCost(t.input_cost));
    setText("output-tokens", fmtNum(t.output_tokens)); setText("output-cost", fmtCost(t.output_cost));
    setText("embedding-tokens", fmtNum(t.embedding_tokens)); setText("embedding-cost", fmtCost(t.embedding_cost));
    setText("usage-total-tokens", fmtNum(t.total_tokens)); setText("usage-total-cost", fmtCost(t.total_cost));
    setText("total-tokens", fmtNum(t.total_tokens));
    setText("total-cost", fmtCost(t.total_cost));
    setText("metric-requests", fmtNum(snapshot.requests));
    const p = snapshot.prices_per_1m;
    setText("pricing-note", `Cost = tokens ÷ 1,000,000 × price. Configured prices per 1M tokens: input $${p.input}, output $${p.output}, embedding $${p.embedding}. Estimates only — check your provider's current pricing.`);

    const body = $("usage-history");
<<<<<<< HEAD
    if (!body) return;
=======
>>>>>>> 5605b69 (create a smart university assistant)
    body.innerHTML = "";
    if (!snapshot.history.length) {
        body.innerHTML = '<tr><td colspan="5" class="empty-cell">No API requests yet.</td></tr>';
        return;
    }
<<<<<<< HEAD
    snapshot.history.slice(0, PAGE === "costs_page" ? 25 : 6).forEach((entry) => {
=======
    snapshot.history.slice(0, 6).forEach((entry) => {
>>>>>>> 5605b69 (create a smart university assistant)
        const tr = el("tr");
        const time = new Date(entry.timestamp).toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"});
        const tokenDetail = entry.kind === "indexing"
            ? `${fmtNum(entry.embedding_tokens)} emb.`
            : `${fmtNum(entry.input_tokens)} in · ${fmtNum(entry.output_tokens)} out${entry.embedding_tokens ? ` · ${fmtNum(entry.embedding_tokens)} emb.` : ""}`;
        [time, entry.kind === "indexing" ? "Indexing" : "Chat", entry.description || "—"].forEach((v) => tr.append(el("td", "", v)));
        const tokens = el("td", "num"); tokens.title = tokenDetail; tokens.textContent = fmtNum(entry.total_tokens);
        tr.append(tokens, el("td", "num", fmtCost(entry.total_cost)));
        body.append(tr);
    });
}
async function loadUsage() {
    try { renderUsage(await fetchJSON("/usage")); } catch { /* non-critical */ }
}
async function resetUsage() {
    if (!window.confirm("Reset the token and cost totals for this server session? The CSV log file is kept.")) return;
<<<<<<< HEAD
    try { renderUsage(await fetchJSON("/usage/reset", {method: "POST"})); } catch (e) { setText("pricing-note", e.message); }
=======
    try { renderUsage(await fetchJSON("/usage/reset", {method: "POST"})); } catch (e) { setText("status", e.message); }
>>>>>>> 5605b69 (create a smart university assistant)
}

/* ---------- chat ---------- */
function currentMode() { return document.querySelector('input[name="mode"]:checked').value; }

function addUserMessage(text) {
    $("chat-empty")?.classList.add("hidden");
    const wrap = el("div", "msg msg-user");
    wrap.append(el("div", "bubble", text));
    $("chat-thread").append(wrap);
    wrap.scrollIntoView({block: "end", behavior: "smooth"});
}

function addPendingMessage() {
    const wrap = el("div", "msg msg-assistant");
    const bubble = el("div", "bubble");
    bubble.innerHTML = '<span class="typing" aria-label="Assistant is thinking"><i></i><i></i><i></i></span>';
    wrap.append(bubble);
    $("chat-thread").append(wrap);
    wrap.scrollIntoView({block: "end", behavior: "smooth"});
    return wrap;
}

function fillAssistantMessage(wrap, data) {
    wrap.innerHTML = "";
    const bubble = el("div", "bubble answer-content");
    bubble.innerHTML = renderMarkdown(data.answer);
    wrap.append(bubble);

    if (data.tool_calls?.length) {
        const trail = el("div", "trail");
        trail.setAttribute("aria-label", "Tools the assistant used");
        data.tool_calls.forEach((call) => {
            const chip = el("div", "tool-chip" + (call.ok ? "" : " error"));
            const args = Object.entries(call.arguments || {}).map(([k, v]) => `${k}: "${v}"`).join(", ");
            chip.append(el("code", "", `${call.tool}(${args})`), el("span", "", call.summary || TOOL_LABELS[call.tool] || ""));
            trail.append(chip);
        });
        wrap.append(trail);
    }

    if (data.sources?.length) {
        const details = el("details", "sources");
        details.append(el("summary", "", `${data.sources.length} source passage(s)`));
        data.sources.forEach((s) => {
            const card = el("div", "source-card");
            const header = el("header");
            header.append(el("b", "", s.source + (s.page ? ` · page ${s.page}` : "")),
                el("span", "score", `similarity ${Number(s.score).toFixed(3)}`));
            card.append(header, el("p", "", s.text));
            details.append(card);
        });
        wrap.append(details);
    }

    const meta = el("div", "msg-meta");
    meta.append(
        el("span", "", data.mode === "assistant" ? "University assistant" : "General chat"),
        el("span", "", `${fmtNum(data.input_tokens)} in · ${fmtNum(data.output_tokens)} out${data.embedding_tokens ? ` · ${fmtNum(data.embedding_tokens)} embedding` : ""} tokens`),
        el("span", "", `≈ ${fmtCost(data.total_cost)}`),
    );
    const copy = el("button", "copy-button", "Copy answer");
    copy.type = "button";
    copy.addEventListener("click", async () => {
        try { await navigator.clipboard.writeText(data.answer); copy.textContent = "Copied"; }
        catch { copy.textContent = "Copy unavailable"; }
        setTimeout(() => { copy.textContent = "Copy answer"; }, 1500);
    });
    meta.append(copy);
    wrap.append(meta);
}

function failAssistantMessage(wrap, message) {
    wrap.innerHTML = "";
    const bubble = el("div", "bubble");
    bubble.append(el("p", "text-fail", message));
    wrap.append(bubble);
}

async function sendPrompt(event) {
    event?.preventDefault();
    if (state.busy) return;
    const input = $("prompt");
    const prompt = input.value.trim();
    if (!prompt) { setText("error-message", "Write a question first."); input.focus(); return; }

    const mode = currentMode();
    setText("error-message", "");
    state.busy = true;
    const button = $("send-btn");
    button.disabled = true; button.setAttribute("aria-busy", "true"); button.textContent = "Thinking…";
    setText("status", mode === "assistant" ? "The assistant is choosing tools and composing an answer…" : "Generating an answer…");

    pipelineStart(`Question: ${prompt.slice(0, 70)}${prompt.length > 70 ? "…" : ""}`, false);
    setStep("tools", mode === "assistant" ? "active" : "skipped", mode === "assistant" ? "Model may call tools" : "Tools are off in general chat");
    setStep("generate", "active", "Waiting for the model");

    addUserMessage(prompt);
    const pending = addPendingMessage();
    input.value = ""; updateCharCount();

    try {
        const data = await fetchJSON("/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({prompt, use_tools: mode === "assistant", history: state.history}),
        });
        fillAssistantMessage(pending, data);
        state.history.push({role: "user", content: prompt}, {role: "assistant", content: data.answer});
        state.history = state.history.slice(-8);

        if (mode === "assistant") {
            const n = data.tool_calls.length;
            setStep("tools", "done", n ? `${n} tool call(s)` : "No tool needed");
            data.tool_calls.forEach((c) => logPipeline(`${c.tool}: ${c.summary}`, c.ok ? "done" : "error"));
        }
        setStep("generate", "done", `${fmtNum(data.total_tokens)} tokens · ${fmtCost(data.total_cost)}`);
        pipelineFinish(true, "Answer ready");
        setText("model-name", data.model);
        setText("status", "Answer ready. Ask a follow-up, or start a new conversation.");
        loadUsage();
    } catch (error) {
        failAssistantMessage(pending, error.message);
        setText("error-message", error.message);
        const active = document.querySelector(".pipeline-steps li.active");
        if (active) setStep(active.dataset.step, "error", "Failed");
        pipelineFinish(false, error.message);
        setText("status", "Request failed. Your question is still in the thread; try again.");
        input.value = prompt; updateCharCount();
    } finally {
        state.busy = false;
        button.disabled = false; button.removeAttribute("aria-busy"); button.textContent = "Ask";
        input.focus();
    }
}

function clearChat() {
    state.history = [];
    $("chat-thread").querySelectorAll(".msg").forEach((m) => m.remove());
    $("chat-empty").classList.remove("hidden");
    setText("status", "New conversation started.");
    $("prompt").focus();
}

function updateCharCount() { setText("char-count", `${$("prompt").value.length} / 6000`); }

/* ---------- documents ---------- */
function applyLibrary(data) {
    renderDocuments(data.documents || []);
    setText("document-count", data.document_count || 0);
    setText("chunk-count", data.chunk_count || 0);
    setText("document-count-badge", `${data.document_count || 0} file${data.document_count === 1 ? "" : "s"}`);
    if (data.embedding_model) setText("embedding-model", data.embedding_model);
}
async function loadDocuments() {
    try { applyLibrary(await fetchJSON("/documents")); loadUsage(); }
    catch (error) { renderDocuments([], error.message); }
}
function renderDocuments(documents, errorMessage = "") {
    const list = $("document-list");
<<<<<<< HEAD
    if (!list) return;
=======
>>>>>>> 5605b69 (create a smart university assistant)
    list.innerHTML = "";
    if (!documents.length) {
        list.append(el("li", "doc-empty", errorMessage || "No documents yet. Upload a university guide or regulation to get started."));
        return;
    }
    documents.forEach((doc) => {
        const item = el("li");
        const info = el("div");
        info.append(el("strong", "", doc.source), el("span", "", `${doc.chunks} searchable passage(s)`));
        const remove = el("button", "delete-btn", "Remove");
        remove.type = "button";
        remove.setAttribute("aria-label", `Remove ${doc.source}`);
        remove.addEventListener("click", () => deleteDocument(doc.source));
        item.append(info, remove);
        list.append(item);
    });
}
async function deleteDocument(name) {
    if (!window.confirm(`Remove "${name}"? The file is deleted from documents/ and the assistant can no longer search it.`)) return;
    try {
        applyLibrary(await fetchJSON(`/documents/${encodeURIComponent(name)}`, {method: "DELETE"}));
        setText("upload-status", `Removed ${name}.`);
    } catch (error) { setText("upload-status", error.message); }
}
async function readEventStream(response, onEvent) {
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
        const {value, done} = await reader.read();
        buffer += decoder.decode(value || new Uint8Array(), {stream: !done});
        let nl;
        while ((nl = buffer.indexOf("\n")) >= 0) {
            const line = buffer.slice(0, nl).trim();
            buffer = buffer.slice(nl + 1);
            if (line) onEvent(JSON.parse(line));
        }
        if (done) { if (buffer.trim()) onEvent(JSON.parse(buffer)); break; }
    }
}
let currentFile = null;
function showIndexEvent(event) {
    if (event.file !== currentFile) {
        currentFile = event.file;
        resetSteps(INDEX_STEPS);
        setText("pipeline-file", `File ${event.index} of ${event.total}: ${event.file}`);
    }
    setStep(event.step, event.status, event.detail);
    if (event.status !== "active") logPipeline(`${event.file} · ${event.step}: ${event.detail}`, event.status);
    const stepIndex = INDEX_STEPS.indexOf(event.step) + (event.status === "active" ? 0.5 : 1);
    setProgress(((event.index - 1) + stepIndex / INDEX_STEPS.length) / Math.max(event.total, 1) * 100);
}
async function uploadDocuments() {
    const input = $("file-input");
    if (!input.files.length) { setText("upload-status", "Choose at least one PDF, DOCX, TXT or MD file."); return; }
    const form = new FormData();
    Array.from(input.files).forEach((f) => form.append("files", f));
    const button = $("upload-btn");
    button.disabled = true; button.setAttribute("aria-busy", "true"); button.textContent = "Indexing…";
    setText("upload-status", "Uploading and indexing…");
    currentFile = null;
    pipelineStart("Preparing document indexing…", true);
    setStep("upload", "active", "Sending files");
    try {
        const response = await fetch("/documents", {method: "POST", body: form});
        if (!response.ok) {
            let message = "Upload failed.";
            try { message = (await response.json()).error || message; } catch { /* ignore */ }
            throw new Error(message);
        }
        let done = null;
        await readEventStream(response, (e) => {
            if (e.type === "step") showIndexEvent(e);
            if (e.type === "complete") done = e;
        });
        if (!done) throw new Error("Indexing ended unexpectedly.");
        applyLibrary(done);
        const chunks = done.indexed.reduce((s, i) => s + i.chunks, 0);
        let message = `${done.indexed.length} file(s) indexed · ${chunks} passages · ${fmtCost(done.embedding_cost)} embedding cost`;
        if (done.skipped.length) message += ` · Skipped: ${done.skipped.join("; ")}`;
        setText("upload-status", message);
        input.value = "";
        pipelineFinish(done.indexed.length > 0, done.indexed.length ? `Indexed ${done.indexed.length} file(s)` : "No documents were indexed");
        loadUsage();
    } catch (error) {
        setText("upload-status", error.message);
        pipelineFinish(false, error.message);
    } finally {
        button.disabled = false; button.removeAttribute("aria-busy"); button.textContent = "Upload & index";
    }
}

/* ---------- students ---------- */
function renderStudentData(data) {
    const s = data.summary;
    state.students = data.students;
    setText("student-total", s.total_students);
    setText("student-average", `${s.class_average.toFixed(2)}`);
    setText("student-passed", s.passed);
    setText("student-failed", s.failed);
    setText("student-pass-rate", `${s.pass_rate}%`);
    setText("metric-students", s.total_students);
    setText("metric-average", s.class_average.toFixed(2));

    // Grade distribution bar chart
    const chart = $("grade-chart");
<<<<<<< HEAD
    if (chart) chart.innerHTML = "";
    const dist = s.grade_distribution;
    const max = Math.max(1, ...Object.values(dist));
    chart?.setAttribute("aria-label", "Grade distribution: " + Object.entries(dist).map(([g, n]) => `${g} ${n}`).join(", "));
    if (chart) Object.entries(dist).forEach(([grade, count]) => {
=======
    chart.innerHTML = "";
    const dist = s.grade_distribution;
    const max = Math.max(1, ...Object.values(dist));
    chart.setAttribute("aria-label", "Grade distribution: " + Object.entries(dist).map(([g, n]) => `${g} ${n}`).join(", "));
    Object.entries(dist).forEach(([grade, count]) => {
>>>>>>> 5605b69 (create a smart university assistant)
        const bar = el("div", "bar");
        const fill = el("div", "bar-fill");
        fill.dataset.grade = grade;
        fill.style.height = `${(count / max) * 100}%`;
        bar.append(el("span", "bar-value", count), fill, el("span", "bar-label", grade));
        chart.append(bar);
    });

    // Course breakdown
    const courses = $("course-breakdown");
<<<<<<< HEAD
    if (courses) courses.innerHTML = "";
    if (courses) (data.courses || []).forEach((c) => {
=======
    courses.innerHTML = "";
    (data.courses || []).forEach((c) => {
>>>>>>> 5605b69 (create a smart university assistant)
        const row = el("div", "course-row");
        const header = el("header");
        header.append(el("b", "", c.course), el("span", "", `avg ${c.average.toFixed(2)} · ${c.passed}/${c.students} passed`));
        const meter = el("div", "meter");
        meter.setAttribute("role", "img");
        meter.setAttribute("aria-label", `${c.pass_rate}% pass rate`);
        const fill = el("i"); fill.style.width = `${c.pass_rate}%`;
        meter.append(fill);
        row.append(header, meter);
        courses.append(row);
    });
<<<<<<< HEAD
    if (courses && !data.courses?.length) courses.append(el("p", "", "No courses."));

    // Highest and lowest
    const ext = $("extremes");
    if (ext) ext.innerHTML = "";
    if (ext) [["Highest average", s.highest], ["Lowest average", s.lowest]].forEach(([label, st]) => {
=======
    if (!data.courses?.length) courses.append(el("p", "", "No courses."));

    // Highest and lowest
    const ext = $("extremes");
    ext.innerHTML = "";
    [["Highest average", s.highest], ["Lowest average", s.lowest]].forEach(([label, st]) => {
>>>>>>> 5605b69 (create a smart university assistant)
        if (!st) return;
        const box = el("div", "extreme");
        box.append(el("span", "", label), el("b", "", st.student_name), el("small", "", `${st.student_id} · ${st.average.toFixed(2)}`));
        ext.append(box);
    });

    renderStudentTable();
}

function renderStudentTable() {
    const body = $("student-table-body");
<<<<<<< HEAD
    if (!body) return;
=======
>>>>>>> 5605b69 (create a smart university assistant)
    const query = $("student-search").value.trim().toLowerCase();
    const filter = $("student-filter").value;
    const {key, dir} = state.sort;
    const rows = state.students
        .filter((s) => filter === "all" || s.status === filter)
        .filter((s) => !query || `${s.student_id} ${s.student_name} ${s.course}`.toLowerCase().includes(query))
        .sort((a, b) => (a[key] > b[key] ? 1 : a[key] < b[key] ? -1 : 0) * dir);

    body.innerHTML = "";
    if (!rows.length) {
        body.innerHTML = `<tr><td colspan="9" class="empty-cell">${state.students.length ? "No students match this search." : "The CSV has no student records."}</td></tr>`;
        return;
    }
    rows.forEach((s) => {
        const tr = el("tr");
        tr.innerHTML = `
            <td data-label="ID">${escapeHTML(s.student_id)}</td>
            <td data-label="Name">${escapeHTML(s.student_name)}</td>
            <td data-label="Course">${escapeHTML(s.course)}</td>
            <td data-label="Assignment" class="num">${s.assignment}</td>
            <td data-label="Midterm" class="num">${s.midterm}</td>
            <td data-label="Final" class="num">${s.final}</td>
            <td data-label="Average" class="num"><b>${s.average.toFixed(2)}</b></td>
            <td data-label="Grade"><span class="grade grade-${escapeHTML(s.grade)}">${escapeHTML(s.grade)}</span></td>
            <td data-label="Status"><span class="status-badge ${s.status === "Pass" ? "pass" : "fail"}">${escapeHTML(s.status)}</span></td>`;
        body.append(tr);
    });
}

function sortBy(key) {
    state.sort = {key, dir: state.sort.key === key ? -state.sort.dir : 1};
    document.querySelectorAll(".sort").forEach((b) => b.removeAttribute("aria-sort"));
    const active = document.querySelector(`.sort[data-sort="${key}"]`);
    active.setAttribute("aria-sort", state.sort.dir === 1 ? "ascending" : "descending");
    renderStudentTable();
}

function setCsvStatus(message, kind = "") {
    const status = $("student-csv-status");
<<<<<<< HEAD
    if (!status) return;
=======
>>>>>>> 5605b69 (create a smart university assistant)
    status.textContent = message;
    status.className = "inline-status" + (kind ? ` ${kind}` : "");
}

async function loadStudentData() {
    try { renderStudentData(await fetchJSON("/students")); }
    catch (error) {
<<<<<<< HEAD
        if ($("student-table-body")) $("student-table-body").innerHTML = `<tr><td colspan="9" class="empty-cell">${escapeHTML(error.message)}</td></tr>`;
=======
        $("student-table-body").innerHTML = `<tr><td colspan="9" class="empty-cell">${escapeHTML(error.message)}</td></tr>`;
>>>>>>> 5605b69 (create a smart university assistant)
        setCsvStatus(error.message, "error");
    }
}

async function uploadStudentCSV() {
    const input = $("student-csv-input");
    if (!input.files.length) return;
    const file = input.files[0];
    if (!window.confirm(`Replace the current student dataset with "${file.name}"? The file is validated first; if it is invalid nothing changes.`)) {
        input.value = ""; return;
    }
    const form = new FormData();
    form.append("file", file);
    setCsvStatus("Validating and importing…");
    try {
        const data = await fetchJSON("/students/upload", {method: "POST", body: form});
        renderStudentData(data);
        setCsvStatus(data.message || "Imported.", "ok");
    } catch (error) {
        setCsvStatus(`Not imported: ${error.message} The current dataset is unchanged.`, "error");
    } finally { input.value = ""; }
}

async function runStudentTool(event) {
    event.preventDefault();
    const tool = event.submitter?.dataset.tool || "get_student_result";
    const id = $("student-id-input").value.trim();
    const output = $("student-tool-result");
    if (!id) { output.innerHTML = '<div class="tool-output error">Enter a student ID, for example S1001.</div>'; $("student-id-input").focus(); return; }
    output.innerHTML = `<div class="tool-output">Running <code>${escapeHTML(tool)}</code>…</div>`;
    try {
        const data = await fetchJSON("/students/tool", {
            method: "POST", headers: {"Content-Type": "application/json"},
            body: JSON.stringify({student_id: id, tool}),
        });
        const r = data.result;
        const fields = tool === "check_pass_status"
            ? [["Average", r.average.toFixed(2)], ["Pass mark", r.pass_mark], ["Result", r.passed ? "Passed" : "Did not pass"]]
            : [["Course", r.course], ["Assignment", r.assignment], ["Midterm", r.midterm], ["Final", r.final],
               ["Average", r.average.toFixed(2)], ["Grade", r.grade], ["Status", r.status]];
        output.innerHTML = `<div class="tool-output"><code>${escapeHTML(data.tool)}("${escapeHTML(id)}")</code>
            <p><b>${escapeHTML(r.student_name)}</b> (${escapeHTML(r.student_id)})${r.explanation ? " — " + escapeHTML(r.explanation) : ""}</p>
            <dl>${fields.map(([k, v]) => `<div><dt>${k}</dt><dd>${escapeHTML(v)}</dd></div>`).join("")}</dl></div>`;
    } catch (error) {
        output.innerHTML = `<div class="tool-output error">${escapeHTML(error.message)}</div>`;
    }
}

<<<<<<< HEAD
/* ---------- wiring (each page only has the elements for its own tool) ---------- */
document.addEventListener("DOMContentLoaded", () => {
    // Ask the assistant
    on("composer", "submit", sendPrompt);
    on("prompt", "keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); sendPrompt(); }
    });
    on("prompt", "input", updateCharCount);
    on("clear-chat", "click", clearChat);
=======
/* ---------- nav highlight ---------- */
function watchSections() {
    const links = [...document.querySelectorAll(".nav-link")];
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            links.forEach((l) => l.classList.toggle("active", l.getAttribute("href") === `#${entry.target.id}`));
        });
    }, {rootMargin: "-30% 0px -60% 0px"});
    links.forEach((l) => { const t = document.querySelector(l.getAttribute("href")); if (t) observer.observe(t); });
}

/* ---------- wiring ---------- */
document.addEventListener("DOMContentLoaded", () => {
    $("composer").addEventListener("submit", sendPrompt);
    $("prompt").addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); sendPrompt(); }
    });
    $("prompt").addEventListener("input", updateCharCount);
    $("clear-chat").addEventListener("click", clearChat);
>>>>>>> 5605b69 (create a smart university assistant)
    document.querySelectorAll(".suggestion").forEach((b) => b.addEventListener("click", () => {
        document.querySelector('input[name="mode"][value="assistant"]').checked = true;
        $("prompt").value = b.dataset.prompt;
        updateCharCount();
        sendPrompt();
    }));
    document.querySelectorAll('input[name="mode"]').forEach((r) => r.addEventListener("change", () => {
        setText("status", currentMode() === "assistant"
            ? "University assistant: answers from documents and student tools."
            : "General chat: no documents or student data are used.");
    }));

<<<<<<< HEAD
    // University documents
    const fileInput = $("file-input"), dropZone = $("drop-zone");
    if (fileInput && dropZone) {
        fileInput.addEventListener("change", () => {
            const names = Array.from(fileInput.files).map((f) => f.name);
            setText("upload-status", names.length ? names.join(", ") : "No files selected");
        });
        ["dragenter", "dragover"].forEach((t) => dropZone.addEventListener(t, (e) => { e.preventDefault(); dropZone.classList.add("dragging"); }));
        ["dragleave", "drop"].forEach((t) => dropZone.addEventListener(t, (e) => { e.preventDefault(); dropZone.classList.remove("dragging"); }));
        dropZone.addEventListener("drop", (e) => { fileInput.files = e.dataTransfer.files; fileInput.dispatchEvent(new Event("change")); });
    }
    on("upload-btn", "click", uploadDocuments);

    // Student analytics + lookup
    on("refresh-students", "click", loadStudentData);
    on("student-csv-input", "change", uploadStudentCSV);
    on("student-tool-form", "submit", runStudentTool);
    on("student-search", "input", renderStudentTable);
    on("student-filter", "change", renderStudentTable);
    document.querySelectorAll(".sort").forEach((b) => b.addEventListener("click", () => sortBy(b.dataset.sort)));

    // Usage & cost
    on("reset-usage", "click", resetUsage);

    // Load only the data this page shows.
    if ($("metric-students") || $("student-total") || $("course-breakdown")) loadStudentData();
    if ($("document-count") || $("document-list")) loadDocuments();
    else if ($("total-tokens") || $("usage-history") || $("usage-total-tokens")) loadUsage();
=======
    const fileInput = $("file-input"), dropZone = $("drop-zone");
    fileInput.addEventListener("change", () => {
        const names = Array.from(fileInput.files).map((f) => f.name);
        setText("upload-status", names.length ? names.join(", ") : "No files selected");
    });
    ["dragenter", "dragover"].forEach((t) => dropZone.addEventListener(t, (e) => { e.preventDefault(); dropZone.classList.add("dragging"); }));
    ["dragleave", "drop"].forEach((t) => dropZone.addEventListener(t, (e) => { e.preventDefault(); dropZone.classList.remove("dragging"); }));
    dropZone.addEventListener("drop", (e) => { fileInput.files = e.dataTransfer.files; fileInput.dispatchEvent(new Event("change")); });
    $("upload-btn").addEventListener("click", uploadDocuments);

    $("refresh-students").addEventListener("click", loadStudentData);
    $("student-csv-input").addEventListener("change", uploadStudentCSV);
    $("student-tool-form").addEventListener("submit", runStudentTool);
    $("student-search").addEventListener("input", renderStudentTable);
    $("student-filter").addEventListener("change", renderStudentTable);
    document.querySelectorAll(".sort").forEach((b) => b.addEventListener("click", () => sortBy(b.dataset.sort)));
    $("reset-usage").addEventListener("click", resetUsage);

    watchSections();
    loadStudentData();
    loadDocuments();
    loadUsage();
>>>>>>> 5605b69 (create a smart university assistant)
});
