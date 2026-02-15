const messagesEl = document.getElementById("messages");
const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const typingIndicator = document.getElementById("typing-indicator");
const sidebar = document.getElementById("sidebar");
const sidebarToggle = document.getElementById("sidebar-toggle");
const sidebarOverlay = document.getElementById("sidebar-overlay");
const newChatBtn = document.getElementById("new-chat-btn");
const conversationList = document.getElementById("conversation-list");
const darkModeToggle = document.getElementById("dark-mode-toggle");
const modelSelector = document.getElementById("model-selector");
const streamingIndicator = document.getElementById("streaming-indicator");
const settingsBtn = document.getElementById("settings-btn");
const settingsModal = document.getElementById("settings-modal");
const systemPromptInput = document.getElementById("system-prompt-input");
const settingsSave = document.getElementById("settings-save");
const settingsCancel = document.getElementById("settings-cancel");

const STORAGE_KEY = "claude-chat-conversations";
const DARK_MODE_KEY = "claude-chat-dark-mode";
const MODEL_KEY = "claude-chat-model";
const SYSTEM_PROMPT_KEY = "claude-chat-system-prompt";

let conversations = [];
let currentConversationId = null;
let isStreaming = false;

// --- Initialization ---
initDarkMode();
loadConversations();
renderSidebar();
initSidebarState();
loadModels();

// --- Dark Mode ---
function initDarkMode() {
    const saved = localStorage.getItem(DARK_MODE_KEY);
    let dark;
    if (saved !== null) {
        dark = saved === "true";
    } else {
        dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    }
    setDarkMode(dark);
}

function setDarkMode(dark) {
    document.body.classList.toggle("dark", dark);
    darkModeToggle.textContent = dark ? "\u2600\uFE0F" : "\uD83C\uDF19";
    localStorage.setItem(DARK_MODE_KEY, dark);
}

darkModeToggle.addEventListener("click", () => {
    const isDark = document.body.classList.contains("dark");
    setDarkMode(!isDark);
});

// --- Model Selector ---
async function loadModels() {
    try {
        const res = await fetch("/api/models");
        const data = await res.json();
        const saved = localStorage.getItem(MODEL_KEY);

        modelSelector.innerHTML = "";
        for (const model of data.models) {
            const opt = document.createElement("option");
            opt.value = model.id;
            opt.textContent = model.name;
            if (saved ? model.id === saved : model.id === data.default) {
                opt.selected = true;
            }
            modelSelector.appendChild(opt);
        }

        if (!saved) {
            localStorage.setItem(MODEL_KEY, data.default);
        }
    } catch {
        // Fallback if endpoint unavailable
    }
}

modelSelector.addEventListener("change", () => {
    localStorage.setItem(MODEL_KEY, modelSelector.value);
});

// --- System Prompt Settings ---
function getSystemPrompt() {
    return localStorage.getItem(SYSTEM_PROMPT_KEY) || "";
}

function updateSettingsIndicator() {
    const prompt = getSystemPrompt();
    settingsBtn.classList.toggle("has-prompt", prompt.length > 0);
}

function openSettingsModal() {
    systemPromptInput.value = getSystemPrompt();
    settingsModal.classList.remove("hidden");
    systemPromptInput.focus();
}

function closeSettingsModal() {
    settingsModal.classList.add("hidden");
}

function saveSettings() {
    const value = systemPromptInput.value;
    localStorage.setItem(SYSTEM_PROMPT_KEY, value);
    updateSettingsIndicator();
    closeSettingsModal();
}

settingsBtn.addEventListener("click", openSettingsModal);
settingsSave.addEventListener("click", saveSettings);
settingsCancel.addEventListener("click", closeSettingsModal);

settingsModal.addEventListener("click", (e) => {
    if (e.target === settingsModal) {
        closeSettingsModal();
    }
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !settingsModal.classList.contains("hidden")) {
        closeSettingsModal();
    }
});

updateSettingsIndicator();

// --- Sidebar ---
function initSidebarState() {
    const isDesktop = window.innerWidth > 900;
    if (isDesktop) {
        sidebar.classList.remove("collapsed");
    } else {
        sidebar.classList.add("collapsed");
    }
}

function toggleSidebar() {
    const isMobile = window.innerWidth <= 900;
    if (isMobile) {
        const isOpen = sidebar.classList.contains("open");
        sidebar.classList.toggle("open", !isOpen);
        sidebarOverlay.classList.toggle("visible", !isOpen);
    } else {
        sidebar.classList.toggle("collapsed");
    }
}

function closeSidebarMobile() {
    sidebar.classList.remove("open");
    sidebarOverlay.classList.remove("visible");
}

sidebarToggle.addEventListener("click", toggleSidebar);
sidebarOverlay.addEventListener("click", closeSidebarMobile);

// --- Conversations ---
function loadConversations() {
    try {
        const data = localStorage.getItem(STORAGE_KEY);
        conversations = data ? JSON.parse(data) : [];
    } catch {
        conversations = [];
    }
}

function saveConversations() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
}

function generateId() {
    return crypto.randomUUID ? crypto.randomUUID() :
        "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
            const r = (Math.random() * 16) | 0;
            return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
        });
}

function createConversation(firstMessage) {
    const conv = {
        id: generateId(),
        title: firstMessage.slice(0, 40),
        messages: [],
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
    };
    conversations.unshift(conv);
    saveConversations();
    return conv;
}

function getCurrentConversation() {
    return conversations.find((c) => c.id === currentConversationId) || null;
}

function switchConversation(id) {
    currentConversationId = id;
    const conv = getCurrentConversation();
    messagesEl.innerHTML = "";
    if (conv) {
        for (const msg of conv.messages) {
            appendMessage(msg.role, msg.content);
        }
    }
    renderSidebar();
    closeSidebarMobile();
}

function startNewChat() {
    currentConversationId = null;
    messagesEl.innerHTML = "";
    renderSidebar();
    closeSidebarMobile();
    input.focus();
}

function deleteConversation(id, event) {
    event.stopPropagation();
    conversations = conversations.filter((c) => c.id !== id);
    saveConversations();
    if (currentConversationId === id) {
        currentConversationId = null;
        messagesEl.innerHTML = "";
    }
    renderSidebar();
}

function formatTime(isoString) {
    const date = new Date(isoString);
    const now = new Date();
    const diff = now - date;
    const oneDay = 86400000;

    if (diff < oneDay && date.getDate() === now.getDate()) {
        return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    }
    if (diff < 7 * oneDay) {
        return date.toLocaleDateString([], { weekday: "short" });
    }
    return date.toLocaleDateString([], { month: "short", day: "numeric" });
}

function renderSidebar() {
    conversationList.innerHTML = "";
    for (const conv of conversations) {
        const item = document.createElement("div");
        item.className = "conversation-item" +
            (conv.id === currentConversationId ? " active" : "");
        item.addEventListener("click", () => switchConversation(conv.id));

        const textDiv = document.createElement("div");
        textDiv.className = "conversation-item-text";

        const title = document.createElement("div");
        title.className = "conversation-title";
        title.textContent = conv.title;

        const time = document.createElement("div");
        time.className = "conversation-time";
        time.textContent = formatTime(conv.updatedAt);

        textDiv.appendChild(title);
        textDiv.appendChild(time);

        const deleteBtn = document.createElement("button");
        deleteBtn.className = "conversation-delete";
        deleteBtn.innerHTML = "&times;";
        deleteBtn.title = "Delete conversation";
        deleteBtn.addEventListener("click", (e) => deleteConversation(conv.id, e));

        item.appendChild(textDiv);
        item.appendChild(deleteBtn);
        conversationList.appendChild(item);
    }
}

newChatBtn.addEventListener("click", startNewChat);

// --- Auto-resize textarea ---
input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
});

// Enter to send, Shift+Enter for newline
input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        form.dispatchEvent(new Event("submit"));
    }
});

// --- Chat ---
form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || isStreaming) return;

    // Create conversation on first message if needed
    if (!currentConversationId) {
        const conv = createConversation(text);
        currentConversationId = conv.id;
        renderSidebar();
    }

    const conv = getCurrentConversation();
    conv.messages.push({ role: "user", content: text });
    appendMessage("user", text);

    input.value = "";
    input.style.height = "auto";
    setStreaming(true);

    const assistantEl = appendMessage("assistant", "");
    let fullText = "";
    let tokenCount = 0;

    try {
        const selectedModel = modelSelector.value || undefined;
        const systemPrompt = getSystemPrompt();
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                messages: conv.messages,
                model: selectedModel,
                system_prompt: systemPrompt,
            }),
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.error || "Request failed");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop();

            for (const line of lines) {
                if (!line.startsWith("data: ")) continue;
                const data = JSON.parse(line.slice(6));

                if (data.type === "content") {
                    tokenCount++;
                    fullText += data.text;
                    assistantEl.innerHTML = renderMarkdown(fullText);
                    updateStreamingIndicator("streaming", tokenCount);
                    scrollToBottom();
                } else if (data.type === "done") {
                    tokenCount = data.tokens || tokenCount;
                    updateStreamingIndicator("done", tokenCount);
                } else if (data.type === "error") {
                    updateStreamingIndicator("error", tokenCount);
                    throw new Error(data.text);
                }
            }
        }

        conv.messages.push({ role: "assistant", content: fullText });
        conv.updatedAt = new Date().toISOString();
        saveConversations();
        renderSidebar();
    } catch (err) {
        if (!fullText) {
            assistantEl.innerHTML = '<p style="color:#c00">Error: ' + escapeHtml(err.message) + "</p>";
            conv.messages.pop();
            saveConversations();
        }
        if (tokenCount > 0) {
            updateStreamingIndicator("error", tokenCount);
        }
    }

    setStreaming(false);
});

function appendMessage(role, content) {
    const el = document.createElement("div");
    el.className = "message " + role;
    if (content) {
        el.innerHTML = renderMarkdown(content);
    }
    messagesEl.appendChild(el);
    scrollToBottom();
    return el;
}

let streamingIndicatorTimeout = null;

function setStreaming(streaming) {
    isStreaming = streaming;
    sendBtn.disabled = streaming;
    typingIndicator.classList.toggle("hidden", !streaming);
    if (!streaming) scrollToBottom();
}

function updateStreamingIndicator(state, tokens) {
    if (streamingIndicatorTimeout) {
        clearTimeout(streamingIndicatorTimeout);
        streamingIndicatorTimeout = null;
    }

    streamingIndicator.classList.remove("hidden");

    if (state === "streaming") {
        streamingIndicator.textContent = "Streaming\u2026 " + tokens + " tokens";
    } else if (state === "done") {
        streamingIndicator.textContent = "Done \u2014 " + tokens + " tokens";
        streamingIndicatorTimeout = setTimeout(() => {
            streamingIndicator.classList.add("hidden");
            streamingIndicator.textContent = "";
        }, 3000);
    } else if (state === "error") {
        streamingIndicator.textContent = "Error after " + tokens + " tokens";
        streamingIndicatorTimeout = setTimeout(() => {
            streamingIndicator.classList.add("hidden");
            streamingIndicator.textContent = "";
        }, 3000);
    }
}

function scrollToBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

// --- Markdown ---
function renderMarkdown(text) {
    let html = escapeHtml(text);

    // Code blocks: ```...```
    html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) => {
        return "<pre><code>" + code.trim() + "</code></pre>";
    });

    // Inline code: `...`
    html = html.replace(/`([^`]+)`/g, "<code>$1</code>");

    // Bold: **...**
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");

    // Italic: *...*
    html = html.replace(/\*(.+?)\*/g, "<em>$1</em>");

    // Unordered lists
    html = html.replace(/^- (.+)$/gm, "<li>$1</li>");
    html = html.replace(/(<li>.*<\/li>\n?)+/g, "<ul>$&</ul>");

    // Ordered lists
    html = html.replace(/^\d+\. (.+)$/gm, "<li>$1</li>");

    // Paragraphs
    html = html
        .split(/\n\n+/)
        .map((block) => {
            block = block.trim();
            if (!block) return "";
            if (
                block.startsWith("<pre>") ||
                block.startsWith("<ul>") ||
                block.startsWith("<ol>")
            )
                return block;
            return "<p>" + block.replace(/\n/g, "<br>") + "</p>";
        })
        .join("\n");

    return html;
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
