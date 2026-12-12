const $ = (id) => document.getElementById(id);

const sendButton = $("send-btn");
const promptInput = $("prompt");
const useRagToggle = $("use-rag");
const fileInput = $("file-input");
const dropZone = $("drop-zone");
const uploadButton = $("upload-btn");

const INDEX_STEPS = ["upload", "load", "chunk", "embed", "store"];
const QUERY_STEPS = ["retrieve", "generate"];
let currentFile = null;
let requestHistory = [];
let sessionTotals = {
    input: 0, output: 0, embedding: 0,
    inputCost: 0, outputCost: 0, embeddingCost: 0
};

function formatNumber(value) {
    return Number(value || 0).toLocaleString();
}
function formatCost(value) {
    return "$" + Number(value || 0).toFixed(8);
}
function setText(id, value) {
    const element = $(id);
    if (element) element.textContent = value;
}
function showError(message) {
    setText("error-message", message);
}
function clearError() {
    setText("error-message", "");
}

function stepElement(step) {
    return document.querySelector(`.pipeline-steps li[data-step="${step}"]`);
}
function setStep(step, status, detail = "") {
    const item = stepElement(step);
    if (!item) return;
    item.classList.remove("active", "done", "error", "skipped");
    if (status) item.classList.add(status);
    const label = item.querySelector("small");
    if (label && detail) label.textContent = detail;
}
function resetSteps(steps) {
    steps.forEach(step => {
        const item = stepElement(step);
        if (!item) return;
        item.classList.remove("active", "done", "error", "skipped");
    });
}
function setPipelineState(label) {
    setText("pipeline-state", label.toUpperCase());
}
function setProgress(value) {
    $("pipeline-bar").style.width = `${Math.max(0, Math.min(100, value))}%`;
}
function logPipeline(message, status = "") {
    const item = document.createElement("li");
    if (status) item.className = status;
    const time = document.createElement("time");
    time.textContent = new Date().toLocaleTimeString([], {
        hour: "2-digit", minute: "2-digit"
    });
    item.append(time, document.createTextNode(message));
    $("pipeline-log").prepend(item);
}
function pipelineStart(label, indexing = false) {
    currentFile = null;
    $("pipeline-log").innerHTML = "";
    setText("pipeline-file", label);
    setPipelineState(indexing ? "Indexing" : "Answering");
    if (indexing) resetSteps(INDEX_STEPS);
    resetSteps(QUERY_STEPS);
    setProgress(indexing ? 3 : 10);
}
function pipelineFinish(success, message) {
    setPipelineState(success ? "Complete" : "Error");
    setProgress(100);
    logPipeline(message, success ? "done" : "error");
}
function pipelineChatStart(useRag, prompt) {
    pipelineStart(`Question: ${prompt.slice(0, 70)}${prompt.length > 70 ? "…" : ""}`);
    if (useRag) {
        setStep("retrieve", "active", "Finding relevant passages");
        setStep("generate", "active", "Waiting for the language model");
    } else {
        setStep("retrieve", "skipped", "Document retrieval is off");
        setStep("generate", "active", "Waiting for the language model");
    }
}
function pipelineChatDone(data) {
    if (data.mode === "rag") {
        setStep("retrieve", "done", `${(data.sources || []).length} passage(s) retrieved`);
    }
    setStep("generate", "done", `${formatNumber(data.total_tokens)} tokens generated`);
    pipelineFinish(true, "Answer generated");
}
function pipelineChatFailed(message) {
    const active = document.querySelector(".pipeline-steps li.active");
    if (active) setStep(active.dataset.step, "error", message);
    pipelineFinish(false, message);
}

async function sendPrompt() {
    const prompt = promptInput.value.trim();
    if (!prompt) {
        showError("Write a question before sending.");
        promptInput.focus();
        return;
    }

    const useRag = useRagToggle.checked;
    clearError();
    sendButton.disabled = true;
    sendButton.textContent = "Thinking…";
    setText("status", useRag ? "Retrieving document passages and generating an answer…" : "Generating an answer…");
    pipelineChatStart(useRag, prompt);

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({prompt, use_rag: useRag})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "The request failed.");

        $("response-section").classList.remove("hidden");
        setText("answer", data.answer || "No answer was returned.");
        setText("response-mode", data.mode === "rag" ? "Answer grounded in retrieved documents" : "General AI response");
        renderSources(data.sources || []);
        renderRetrieval(data.tool_calls || []);
        setText("model-name", data.model);

        setText("input-tokens", formatNumber(data.input_tokens));
        setText("output-tokens", formatNumber(data.output_tokens));
        setText("embedding-tokens", formatNumber(data.embedding_tokens));
        setText("usage-total-tokens", formatNumber(data.total_tokens + data.embedding_tokens));
        setText("input-cost", formatCost(data.input_cost));
        setText("output-cost", formatCost(data.output_cost));
        setText("embedding-cost", formatCost(data.embedding_cost));
        setText("usage-total-cost", formatCost(data.total_cost));

        sessionTotals.input += data.input_tokens || 0;
        sessionTotals.output += data.output_tokens || 0;
        sessionTotals.embedding += data.embedding_tokens || 0;
        sessionTotals.embeddingCost += data.embedding_cost || 0;
        sessionTotals.inputCost += data.input_cost || 0;
        sessionTotals.outputCost += data.output_cost || 0;
        sessionTotals.embeddingCost += data.embedding_cost || 0;
        updateSessionMetrics();
        addToHistory(prompt, data);
        pipelineChatDone(data);
        setText("status", "Response ready.");
        $("response-section").scrollIntoView({behavior: "smooth", block: "nearest"});
    } catch (error) {
        showError(error.message);
        pipelineChatFailed(error.message);
        setText("status", "Request failed.");
    } finally {
        sendButton.disabled = false;
        sendButton.innerHTML = 'Ask assistant <span>↗</span>';
    }
}

function updateSessionMetrics() {
    const totalTokens = sessionTotals.input + sessionTotals.output + sessionTotals.embedding;
    const totalCost = sessionTotals.inputCost + sessionTotals.outputCost + sessionTotals.embeddingCost;
    setText("total-tokens", formatNumber(totalTokens));
    setText("total-cost", formatCost(totalCost));
}

function renderRetrieval(calls) {
    const section = $("tool-section");
    const list = $("tool-calls");
    list.innerHTML = "";
    calls.forEach(call => {
        const item = document.createElement("li");
        const code = document.createElement("code");
        code.textContent = call.tool;
        item.append(code, document.createTextNode(` · ${call.result_count || 0} passages returned`));
        list.append(item);
    });
    section.classList.toggle("hidden", calls.length === 0);
}

function renderSources(sources) {
    const section = $("sources-section");
    const container = $("sources");
    container.innerHTML = "";
    setText("source-count", `${sources.length} passage(s)`);
    sources.forEach(source => {
        const card = document.createElement("details");
        card.className = "source-card";
        const summary = document.createElement("summary");
        const name = document.createElement("strong");
        name.textContent = source.source + (source.page ? ` · Page ${source.page}` : "");
        const score = document.createElement("span");
        score.className = "score";
        score.textContent = `Similarity ${Number(source.score).toFixed(3)}`;
        summary.append(name, score);
        const text = document.createElement("p");
        text.textContent = source.text;
        card.append(summary, text);
        container.append(card);
    });
    section.classList.toggle("hidden", sources.length === 0);
}

async function loadDocuments() {
    try {
        const response = await fetch("/documents");
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not load documents.");
        renderDocuments(data.documents || []);
        setText("document-count", data.document_count || 0);
        setText("chunk-count", data.chunk_count || 0);
        setText("document-count-badge", `${data.document_count || 0} files`);
        setText("embedding-model", data.embedding_model || "Embedding model");
    } catch (error) {
        renderDocuments([], error.message);
    }
}

async function uploadDocuments() {
    if (!fileInput.files.length) {
        setText("upload-status", "Choose at least one PDF, DOCX, TXT, or MD file.");
        return;
    }
    const formData = new FormData();
    Array.from(fileInput.files).forEach(file => formData.append("files", file));

    uploadButton.disabled = true;
    uploadButton.textContent = "Indexing…";
    setText("upload-status", "Uploading and indexing documents…");
    pipelineStart("Preparing document indexing…", true);
    setStep("upload", "active", "Sending files to server");

    try {
        const response = await fetch("/documents", {method: "POST", body: formData});
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.error || "Upload failed.");
        }
        let completion = null;
        await readEventStream(response, event => {
            if (event.type === "step") showIndexEvent(event);
            if (event.type === "complete") completion = event;
        });
        if (!completion) throw new Error("The indexing process ended unexpectedly.");

        renderDocuments(completion.documents || []);
        setText("document-count", completion.document_count || 0);
        setText("chunk-count", completion.chunk_count || 0);
        setText("document-count-badge", `${completion.document_count || 0} files`);
        const chunkTotal = (completion.indexed || []).reduce((sum, item) => sum + item.chunks, 0);
        let message = `${completion.indexed.length} file(s) indexed · ${chunkTotal} chunks · ${formatCost(completion.embedding_cost)} embedding cost`;
        if (completion.skipped.length) message += ` · Skipped: ${completion.skipped.join("; ")}`;
        setText("upload-status", message);
        fileInput.value = "";
        pipelineFinish(completion.indexed.length > 0, completion.indexed.length ? `Indexed ${completion.indexed.length} file(s)` : "No documents were indexed");
        if (completion.skipped.length) logPipeline(completion.skipped.join("; "), "error");
        sessionTotals.embeddingCost += completion.embedding_cost || 0;
        sessionTotals.embedding += completion.embedding_tokens || 0;
        updateSessionMetrics();
    } catch (error) {
        setText("upload-status", error.message);
        pipelineChatFailed(error.message);
    } finally {
        uploadButton.disabled = false;
        uploadButton.innerHTML = 'Upload & index <span>→</span>';
    }
}

async function readEventStream(response, onEvent) {
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
        const {value, done} = await reader.read();
        buffer += decoder.decode(value || new Uint8Array(), {stream: !done});
        let newline;
        while ((newline = buffer.indexOf("\n")) >= 0) {
            const line = buffer.slice(0, newline).trim();
            buffer = buffer.slice(newline + 1);
            if (line) onEvent(JSON.parse(line));
        }
        if (done) {
            if (buffer.trim()) onEvent(JSON.parse(buffer));
            break;
        }
    }
}

function showIndexEvent(event) {
    if (event.file !== currentFile) {
        currentFile = event.file;
        resetSteps(INDEX_STEPS);
        setText("pipeline-file", `File ${event.index} of ${event.total}: ${event.file}`);
    }
    setStep(event.step, event.status, event.detail);
    if (event.status !== "active") logPipeline(`${event.file} · ${event.step}: ${event.detail}`, event.status);
    if (event.preview) logPipeline(`Chunk preview: ${event.preview}`);
    const stepIndex = INDEX_STEPS.indexOf(event.step) + (event.status === "active" ? .5 : 1);
    setProgress(((event.index - 1) + stepIndex / INDEX_STEPS.length) / Math.max(event.total, 1) * 100);
}

function renderDocuments(documents, errorMessage = "") {
    const list = $("document-list");
    list.innerHTML = "";
    if (!documents.length) {
        const empty = document.createElement("li");
        empty.className = "doc-empty";
        empty.textContent = errorMessage || "No documents yet. Upload a file to get started.";
        list.append(empty);
        return;
    }
    documents.forEach(doc => {
        const item = document.createElement("li");
        const info = document.createElement("div");
        const name = document.createElement("strong");
        name.textContent = doc.source;
        const detail = document.createElement("span");
        detail.textContent = `${doc.chunks} searchable chunk(s)`;
        info.append(name, detail);
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "delete-btn";
        remove.textContent = "Remove";
        remove.addEventListener("click", () => deleteDocument(doc.source));
        item.append(info, remove);
        list.append(item);
    });
}

async function deleteDocument(name) {
    if (!window.confirm(`Remove "${name}" from the knowledge base?`)) return;
    try {
        const response = await fetch(`/documents/${encodeURIComponent(name)}`, {method: "DELETE"});
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not remove document.");
        renderDocuments(data.documents || []);
        setText("document-count", data.document_count || 0);
        setText("chunk-count", data.chunk_count || 0);
        setText("document-count-badge", `${data.document_count || 0} files`);
        setText("upload-status", `Removed ${name}.`);
    } catch (error) {
        setText("upload-status", error.message);
    }
}

function addToHistory(prompt, data) {
    requestHistory.unshift({
        prompt, mode: data.mode === "rag" ? "RAG" : "Chat",
        input: data.input_tokens, output: data.output_tokens,
        cost: data.total_cost
    });
    // Keep history in memory for this page session only.
}

fileInput.addEventListener("change", () => {
    const names = Array.from(fileInput.files).map(file => file.name);
    setText("upload-status", names.length ? names.join(", ") : "No files selected");
});
["dragenter", "dragover"].forEach(type => dropZone.addEventListener(type, event => {
    event.preventDefault();
    dropZone.classList.add("dragging");
}));
["dragleave", "drop"].forEach(type => dropZone.addEventListener(type, event => {
    event.preventDefault();
    dropZone.classList.remove("dragging");
}));
dropZone.addEventListener("drop", event => {
    fileInput.files = event.dataTransfer.files;
    fileInput.dispatchEvent(new Event("change"));
});
document.querySelectorAll(".suggestion").forEach(button => {
    button.addEventListener("click", () => {
        promptInput.value = button.dataset.prompt || "";
        promptInput.focus();
    });
});
$("copy-answer").addEventListener("click", async () => {
    try {
        await navigator.clipboard.writeText($("answer").textContent);
        setText("copy-answer", "Copied");
        setTimeout(() => setText("copy-answer", "Copy"), 1400);
    } catch {
        setText("copy-answer", "Copy unavailable");
    }
});
useRagToggle.addEventListener("change", () => {
    setText("status", useRagToggle.checked ? "Document mode is on." : "General chat mode is on.");
    document.querySelector(".mode-tag").textContent = useRagToggle.checked ? "RAG ON" : "CHAT ONLY";
});
promptInput.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendPrompt();
    }
});

loadDocuments();
