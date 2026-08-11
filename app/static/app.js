const byId = (id) => document.getElementById(id);

const state = { documents: [] };

async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let message = `请求失败 (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch (_) {}
    throw new Error(message);
  }
  return response.json();
}

function setHealth(online, text) {
  const box = byId("health-text").parentElement;
  box.classList.toggle("online", online);
  byId("health-text").textContent = text;
}

async function refreshHealth() {
  try {
    const data = await api("/api/health");
    setHealth(true, `${data.embedding_provider} · ${data.indexed_chunks} 个片段`);
  } catch (error) {
    setHealth(false, error.message);
  }
}

function renderDocuments() {
  const list = byId("document-list");
  list.replaceChildren();
  byId("doc-count").textContent = String(state.documents.length);
  if (!state.documents.length) {
    const empty = document.createElement("p");
    empty.className = "empty-list";
    empty.textContent = "资料库还是空的，先添加一份课程资料。";
    list.append(empty);
    return;
  }
  state.documents.forEach((doc) => {
    const card = document.createElement("article");
    card.className = "doc-card";
    const title = document.createElement("strong");
    title.textContent = doc.filename;
    const detail = document.createElement("span");
    detail.textContent = `${doc.chunks} 个片段 · ${new Date(doc.indexed_at).toLocaleString()}`;
    const remove = document.createElement("button");
    remove.className = "delete-doc";
    remove.type = "button";
    remove.title = "删除文档";
    remove.textContent = "×";
    remove.addEventListener("click", () => deleteDocument(doc.document_id));
    card.append(title, detail, remove);
    list.append(card);
  });
}

async function refreshDocuments() {
  state.documents = await api("/api/documents");
  renderDocuments();
}

async function uploadFile(file) {
  if (!file) return;
  const status = byId("upload-status");
  status.className = "status-line";
  status.textContent = `正在解析并建立索引：${file.name}`;
  const form = new FormData();
  form.append("file", file);
  try {
    const result = await api("/api/documents/upload", { method: "POST", body: form });
    status.textContent = `${result.message}（${result.chunks} 个片段）`;
    await Promise.all([refreshDocuments(), refreshHealth()]);
  } catch (error) {
    status.className = "status-line error";
    status.textContent = error.message;
  } finally {
    byId("file-input").value = "";
  }
}

async function deleteDocument(documentId) {
  try {
    await api(`/api/documents/${encodeURIComponent(documentId)}`, { method: "DELETE" });
    await Promise.all([refreshDocuments(), refreshHealth()]);
  } catch (error) {
    byId("upload-status").textContent = error.message;
  }
}

function renderAnswer(data) {
  const card = byId("answer-card");
  card.classList.remove("empty");
  card.querySelector(".answer-placeholder").style.display = "none";
  byId("answer").textContent = data.answer;
  const sources = byId("sources");
  sources.replaceChildren();
  data.sources.forEach((source) => {
    const card = document.createElement("article");
    card.className = "source-card";
    const meta = document.createElement("div");
    meta.className = "source-meta";
    const location = document.createElement("span");
    location.textContent = `[${source.rank}] ${source.filename} · 第 ${source.page} 页`;
    const score = document.createElement("span");
    score.textContent = `相关度 ${Math.round(source.score * 100)}%`;
    const excerpt = document.createElement("p");
    excerpt.className = "source-excerpt";
    excerpt.textContent = source.excerpt;
    meta.append(location, score);
    card.append(meta, excerpt);
    sources.append(card);
  });
}

async function askQuestion(question) {
  const button = byId("ask-button");
  button.disabled = true;
  button.firstChild.textContent = "正在检索… ";
  try {
    const data = await api("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, top_k: Number(byId("top-k").value) }),
    });
    renderAnswer(data);
  } catch (error) {
    renderAnswer({ answer: `无法回答：${error.message}`, sources: [] });
  } finally {
    button.disabled = false;
    button.firstChild.textContent = "检索并回答 ";
  }
}

byId("file-input").addEventListener("change", (event) => uploadFile(event.target.files[0]));
const dropzone = byId("dropzone");
["dragenter", "dragover"].forEach((name) => dropzone.addEventListener(name, (event) => {
  event.preventDefault();
  dropzone.classList.add("dragging");
}));
["dragleave", "drop"].forEach((name) => dropzone.addEventListener(name, (event) => {
  event.preventDefault();
  dropzone.classList.remove("dragging");
}));
dropzone.addEventListener("drop", (event) => uploadFile(event.dataTransfer.files[0]));

document.querySelectorAll("[data-question]").forEach((button) => {
  button.addEventListener("click", () => {
    byId("question").value = button.dataset.question;
    byId("question").focus();
  });
});

byId("question-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const question = byId("question").value.trim();
  if (question) askQuestion(question);
});

Promise.all([refreshHealth(), refreshDocuments()]).catch((error) => setHealth(false, error.message));

