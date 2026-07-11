/**
 * Main Chat Workspace Controller
 */

let appState = {
    user: null,
    settings: null,
    chats: [],
    activeChatId: null,
    models: [],
    pendingAttachments: [],
    currentStreamController: null, // For aborting active stream
    currentReading: false
};

// Initialize Dashboard Application
async function initChatWorkspace() {
    setupTextareaResizer();
    setupOutsideClicks();
    
    // Fetch initial profile, settings, and lists
    await fetchUserProfile();
    await fetchModels();
    await loadChatsList();
    
    // Auto-select latest chat or start a fresh view
    if (appState.chats.length > 0) {
        // Try selecting the first active chat
        const activeChats = appState.chats.filter(c => !c.is_archived);
        if (activeChats.length > 0) {
            selectChat(activeChats[0]._id);
        } else {
            showWelcomeScreen();
        }
    } else {
        showWelcomeScreen();
    }
}

// Setup auto-resizing input textarea
function setupTextareaResizer() {
    const textarea = document.getElementById('message-input');
    textarea.addEventListener('input', () => {
        textarea.style.height = 'auto';
        textarea.style.height = (textarea.scrollHeight) + 'px';
    });
}

// Adjust scrolling layout height
function autoResizeInput(element) {
    element.style.height = 'auto';
    element.style.height = (element.scrollHeight) + 'px';
}

// Handle outside clicks to close dropdowns
function setupOutsideClicks() {
    window.addEventListener('click', (e) => {
        // Sidebar close on mobile when clicking workspace
        if (window.innerWidth <= 900) {
            const sidebar = document.getElementById('sidebar');
            const clickedToggle = e.target.closest('.sidebar-toggle-btn');
            if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && !clickedToggle) {
                sidebar.classList.remove('open');
            }
        }
    });
}

// Fetch current user and preferences
async function fetchUserProfile() {
    try {
        const response = await fetch('/api/auth/me');
        if (!response.ok) {
            window.location.href = '/login';
            return;
        }
        const data = await response.json();
        appState.user = data.user;
        appState.settings = data.settings;
        
        // Update user avatar and labels
        document.getElementById('user-name-lbl').textContent = data.user.username;
        document.getElementById('user-avatar-lbl').textContent = data.user.username.substring(0, 2).toUpperCase();
        
        // Update welcome screen greeting with user's name
        const welcomeUsername = document.getElementById('welcome-username');
        if (welcomeUsername) {
            welcomeUsername.textContent = data.user.username;
        }
        
        // Synchronize themes
        applyTheme(data.settings.theme);
        
        // Dictation lang
        voiceAssistant.setLanguage(data.settings.language || 'en-US');
    } catch (err) {
        console.error('Error fetching user profile:', err);
    }
}

// Fetch list of available AI Models
async function fetchModels() {
    try {
        const response = await fetch('/api/settings/models');
        const data = await response.json();
        appState.models = data;
        
        // Populate model switchers in header and settings modal
        const headerSelect = document.getElementById('model-select');
        const settingsSelect = document.getElementById('settings-pref-model');
        
        headerSelect.innerHTML = '';
        settingsSelect.innerHTML = '';
        
        data.forEach(model => {
            const opt = document.createElement('option');
            opt.value = model.id;
            opt.textContent = model.name;
            headerSelect.appendChild(opt.cloneNode(true));
            settingsSelect.appendChild(opt.cloneNode(true));
        });
        
        // Set default selected option based on user preferred model
        if (appState.settings) {
            settingsSelect.value = appState.settings.preferred_model;
            headerSelect.value = appState.settings.preferred_model;
        }
    } catch (err) {
        console.error('Error listing models:', err);
    }
}

// Load Chat threads in sidebar
async function loadChatsList() {
    try {
        const response = await fetch('/api/chat/list?include_archived=false');
        const chats = await response.json();
        appState.chats = chats;
        renderChatsInSidebar();
        // Keep the workspace header fixed at the app title even when chats reload
        // Recent chat titles continue to display in the sidebar.
    } catch (err) {
        console.error('Error loading chats list:', err);
    }
}

// Renders the list in sidebar with pins, archives, search filters
function renderChatsInSidebar() {
    const searchVal = document.getElementById('chat-search').value.toLowerCase().trim();
    const pinnedList = document.getElementById('pinned-chat-list');
    const recentList = document.getElementById('recent-chat-list');
    
    pinnedList.innerHTML = '';
    recentList.innerHTML = '';
    
    let pinnedCount = 0;
    let recentCount = 0;
    
    appState.chats.forEach(chat => {
        // Apply search query filter
        if (searchVal && !chat.title.toLowerCase().includes(searchVal)) {
            return;
        }
        
        const li = document.createElement('li');
        li.className = `chat-item ${chat._id === appState.activeChatId ? 'active' : ''}`;
        li.setAttribute('onclick', `selectChat('${chat._id}')`);
        
        // Pin icon resolution
        const pinIcon = chat.is_pinned ? 'pin-off' : 'pin';
        
        li.innerHTML = `
            <div class="chat-item-meta">
                <i data-lucide="message-square"></i>
                <span id="title-${chat._id}">${escapeHTML(chat.title)}</span>
            </div>
            <div class="chat-actions" onclick="event.stopPropagation()">
                <button class="action-icon-btn" onclick="renameChatPrompt('${chat._id}')" title="Rename"><i data-lucide="edit-3"></i></button>
                <button class="action-icon-btn" onclick="togglePinChat('${chat._id}', ${!chat.is_pinned})" title="${chat.is_pinned ? 'Unpin' : 'Pin'}"><i data-lucide="pin"></i></button>
                <button class="action-icon-btn text-danger" onclick="deleteChatPrompt('${chat._id}', this)" title="Delete"><i data-lucide="trash-2"></i></button>
            </div>
        `;
        
        if (chat.is_pinned) {
            pinnedList.appendChild(li);
            pinnedCount++;
        } else {
            recentList.appendChild(li);
            recentCount++;
        }
    });
    
    // Toggle container display sections based on item count
    document.getElementById('pinned-chats-section').style.display = pinnedCount > 0 ? 'block' : 'none';
    document.getElementById('recent-chats-section').style.display = recentCount > 0 ? 'block' : 'none';
    
    lucide.createIcons();
}

// Handles selecting and loading a chat thread
async function selectChat(chatId) {
    // If active voice dictation is running, stop it
    if (typeof recordingActive !== 'undefined' && recordingActive) {
        toggleVoiceDictation();
    }
    
    // Clear current text input and attachments previews
    const textarea = document.getElementById('message-input');
    if (textarea) {
        textarea.value = '';
        textarea.style.height = 'auto';
    }
    clearAttachmentsPreviews();
    
    // Reset stop button to send button
    toggleSubmitStopButton(false);
    
    appState.activeChatId = chatId;
    
    // Add active indicators in sidebar
    const chatItems = document.querySelectorAll('.chat-item');
    chatItems.forEach(item => item.classList.remove('active'));
    
    // Close sidebar on mobile select
    if (window.innerWidth <= 900) {
        document.getElementById('sidebar').classList.remove('open');
    }
    
    try {
        const response = await fetch(`/api/chat/${chatId}`);
        if (!response.ok) {
            console.error('Failed to load chat details');
            return;
        }
        const data = await response.json();
        
        // Update Workspace state
        if (data.messages && data.messages.length > 0) {
            document.getElementById('welcome-screen').classList.add('hidden');
        } else {
            document.getElementById('welcome-screen').classList.remove('hidden');
        }
        document.getElementById('current-chat-title').textContent = data.chat.title || 'Conversation Hub';
        document.getElementById('model-select').value = data.chat.model || appState.settings.preferred_model;
        
        // Render history messages
        renderChatHistory(data.messages);
        
        // Auto select item
        renderChatsInSidebar();
        
    } catch (err) {
        console.error('Error loading chat session:', err);
    }
}

// Show fresh welcome screen
function showWelcomeScreen() {
    // If active voice dictation is running, stop it
    if (typeof recordingActive !== 'undefined' && recordingActive) {
        toggleVoiceDictation();
    }
    
    // Clear current text input and attachments previews
    const textarea = document.getElementById('message-input');
    if (textarea) {
        textarea.value = '';
        textarea.style.height = 'auto';
    }
    clearAttachmentsPreviews();
    
    // Reset stop button to send button
    toggleSubmitStopButton(false);
    
    appState.activeChatId = null;
    document.getElementById('welcome-screen').classList.remove('hidden');
    document.getElementById('messages-list').innerHTML = '';
    document.getElementById('current-chat-title').textContent = 'Conversation Hub';
    
    if (appState.settings) {
        document.getElementById('model-select').value = appState.settings.preferred_model;
    }
    
    // Close sidebar on mobile
    if (window.innerWidth <= 900) {
        document.getElementById('sidebar').classList.remove('open');
    }
    
    renderChatsInSidebar();
}

// Start a new chat session in DB
async function startNewChat() {
    // Prevent creating a new empty chat if already in a new empty chat
    const messagesList = document.getElementById('messages-list');
    if (appState.activeChatId && (!messagesList || messagesList.children.length === 0)) {
        return;
    }
    
    try {
        const response = await fetch('/api/chat/new', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: 'New Chat' })
        });
        const data = await response.json();
        
        if (response.ok) {
            appState.chats.unshift(data.chat);
            await selectChat(data.chat._id);
        }
    } catch (err) {
        console.error('Error creating new conversation thread:', err);
    }
}

// Toggles active state theme
function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    applyTheme(newTheme);
    
    // Save theme to user preferences
    if (appState.settings) {
        appState.settings.theme = newTheme;
        saveSettingsBackend({ theme: newTheme });
    }
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
}

// Renders the messages list in viewport
function renderChatHistory(messages) {
    const list = document.getElementById('messages-list');
    list.innerHTML = '';
    
    messages.forEach(msg => {
        appendMessageCard(msg);
    });
    
    scrollToBottom();
}

// Appends message block (Markdown + KaTeX + Syntax highlighted)
function appendMessageCard(msg) {
    const list = document.getElementById('messages-list');
    
    // Hide welcome screen when a message is added
    const welcome = document.getElementById('welcome-screen');
    if (welcome) {
        welcome.classList.add('hidden');
    }
    
    const isUser = msg.role === 'user';
    const row = document.createElement('div');
    row.className = `message-row ${isUser ? 'user-row' : 'bot-row'}`;
    row.id = `msg-${msg._id}`;
    
    // Parse formatting: markdown + syntax highlighting
    let formattedText = '';
    if (isUser) {
        formattedText = `<p>${escapeHTML(msg.content)}</p>`;
    } else {
        formattedText = formatMarkdownContent(msg.content);
    }
    
    // Attachments display if user message
    let attachmentsHTML = '';
    if (isUser && msg.attachments && msg.attachments.length > 0) {
        attachmentsHTML = `<div class="msg-attachments">`;
        msg.attachments.forEach(att => {
            attachmentsHTML += `
                <div class="attachment-card">
                    <i data-lucide="file-text"></i>
                    <span title="${escapeHTML(att.name)}">${escapeHTML(att.name)}</span>
                </div>
            `;
        });
        attachmentsHTML += `</div>`;
    }
    
    const avatarInitial = isUser 
        ? ((appState.user && appState.user.username) ? appState.user.username.charAt(0).toUpperCase() : 'U')
        : 'AI';
        
    row.innerHTML = `
        <div class="message-content-wrapper">
            <div class="msg-avatar">${avatarInitial}</div>
            <div class="msg-main">
                <div class="msg-header">
                    <div class="msg-meta">
                        <span class="timestamp">${formatMessageTime(msg.created_at)}</span>
                    </div>
                    <div class="msg-actions">
                        ${isUser ? `
                            <button class="action-icon-btn" onclick="editPreviousMessage('${msg._id}', '${escapeQuote(msg.content)}')" title="Edit Prompt"><i data-lucide="edit-2"></i></button>
                        ` : `
                            <button class="action-icon-btn" onclick="copyMessageText('${msg._id}')" title="Copy"><i data-lucide="copy"></i></button>
                            <button class="action-icon-btn" onclick="regenerateLastReply()" title="Regenerate"><i data-lucide="refresh-cw"></i></button>
                        `}
                    </div>
                </div>
                <div class="msg-body markdown-content" id="body-${msg._id}">
                    ${formattedText}
                </div>
                ${attachmentsHTML}
            </div>
        </div>
    `;
    
    list.appendChild(row);
    
    // Trigger syntax highlighting on this row
    Prism.highlightAllUnder(row);
    // Trigger math formula rendering
    renderMathInElement(row, {
        delimiters: [
            {left: '$$', right: '$$', display: true},
            {left: '$', right: '$', display: false},
            {left: '\\(', right: '\\)', display: false},
            {left: '\\[', right: '\\]', display: true}
        ],
        throwOnError: false
    });
    
    lucide.createIcons();
}

// Markdown formatting helper with custom codeblock copy buttons
function formatMarkdownContent(text) {
    if (text === null || text === undefined) return "";
    
    // Override Marked code renderer to inject premium code block header
    const renderer = new marked.Renderer();
    renderer.code = function(code, language) {
        const lang = (language || 'code').toString();
        const codeText = code === null || code === undefined ? '' : code.toString();
        const cleanCode = codeText.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
        const uniqueId = 'code-' + Math.random().toString(36).substring(2, 9);
        
        return `
            <div class="code-wrapper-block">
                <div class="codeblock-header">
                    <span>${escapeHTML(lang.toUpperCase())}</span>
                    <button onclick="copyCodeBlockText('${uniqueId}')" id="btn-${uniqueId}">
                        <i data-lucide="copy" style="width: 13px; height: 13px;"></i>
                        <span>Copy Code</span>
                    </button>
                </div>
                <pre class="language-${escapeHTML(lang)}"><code id="${uniqueId}">${cleanCode}</code></pre>
            </div>
        `;
    };
    
    marked.setOptions({
        renderer: renderer,
        breaks: true,
        gfm: true
    });
    
    try {
        return marked.parse(text.toString());
    } catch (parseErr) {
        console.error('Markdown parse failed:', parseErr);
        return escapeHTML(text.toString());
    }
}

// Clipboard copying helpers
function copyMessageText(msgId) {
    const body = document.getElementById(`body-${msgId}`);
    // Get text content excluding HTML tags
    const text = body.innerText;
    navigator.clipboard.writeText(text).then(() => {
        alert("Text copied to clipboard!");
    }).catch(err => {
        console.error("Copy failed:", err);
    });
}

function copyCodeBlockText(blockId) {
    const codeElement = document.getElementById(blockId);
    const btn = document.getElementById(`btn-${blockId}`);
    
    navigator.clipboard.writeText(codeElement.innerText).then(() => {
        const span = btn.querySelector('span');
        const icon = btn.querySelector('i');
        span.textContent = "Copied!";
        btn.style.color = "#10a37f";
        
        setTimeout(() => {
            span.textContent = "Copy Code";
            btn.style.color = "";
        }, 2000);
    });
}

// Speak message aloud
let voicePlayingId = null;
function speakMessageText(msgId) {
    const btn = document.getElementById(`speak-btn-${msgId}`);
    
    if (voicePlayingId === msgId) {
        // Toggle off
        voiceAssistant.stopSpeaking();
        btn.innerHTML = `<i data-lucide="volume-2"></i>`;
        voicePlayingId = null;
        lucide.createIcons();
        return;
    }
    
    // Stop any current
    if (voicePlayingId) {
        const oldBtn = document.getElementById(`speak-btn-${voicePlayingId}`);
        if (oldBtn) oldBtn.innerHTML = `<i data-lucide="volume-2"></i>`;
    }
    
    const body = document.getElementById(`body-${msgId}`);
    const speed = appState.settings ? appState.settings.voice_speed : 1.0;
    
    btn.innerHTML = `<i data-lucide="volume-x"></i>`;
    voicePlayingId = msgId;
    lucide.createIcons();
    
    voiceAssistant.speakText(body.innerText, speed, null, () => {
        btn.innerHTML = `<i data-lucide="volume-2"></i>`;
        voicePlayingId = null;
        lucide.createIcons();
    });
}

// Handle sending messages and chunk streams
async function submitMessage() {
    const textarea = document.getElementById('message-input');
    let content = textarea.value.trim();
    const hasAttachments = appState.pendingAttachments.length > 0;
    
    if (!content && !hasAttachments) return;
    
    if (!content && hasAttachments) {
        content = "Please analyze the attached document(s) and summarize what they contain.";
    }
    
    // Automatically create a chat thread if no chat open
    if (!appState.activeChatId) {
        await startNewChat();
    }
    
    const chatId = appState.activeChatId;
    
    // Add user bubble card immediately
    const userMsg = {
        _id: 'temp-user-' + Date.now(),
        role: 'user',
        content: content,
        attachments: [...appState.pendingAttachments],
        created_at: new Date().toISOString()
    };
    appendMessageCard(userMsg);
    
    // Clear Input UI
    textarea.value = '';
    textarea.style.height = 'auto';
    clearAttachmentsPreviews();
    
    // Show typing skeletons
    appendTypingSkeletonBubble();
    scrollToBottom();
    
    // Setup streaming connection
    appState.currentReading = true;
    toggleSubmitStopButton(true);
    
    // Build abort controller
    const controller = new AbortController();
    appState.currentStreamController = controller;
    
    const activeModel = document.getElementById('model-select').value;
    
    try {
        const response = await fetch(`/api/chat/${chatId}/message`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: content,
                model: activeModel,
                attachments: userMsg.attachments.map(a => ({ id: a.id, name: a.name, mimetype: a.mimetype }))
            }),
            signal: controller.signal
        });
        
        // Remove typing indicator skeleton
        removeTypingSkeletonBubble();
        
        if (!response.ok) {
            appendSystemErrorBubble("Oops! We encountered an error contacting the AI assistant server.");
            stopGeneration();
            return;
        }
        
        // Setup Reader for token streams
        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");
        
        // Create bot response card stub
        const botMsgId = 'stream-bot-' + Date.now();
        createStreamingCardPlaceholder(botMsgId, activeModel);
        
        const botBody = document.getElementById(`body-${botMsgId}`);
        let accumulatedBotText = "";
        let streamError = false;
        let doneReceived = false;
        let sseBuffer = "";
        
        const processSseEvent = (eventText) => {
            const lines = eventText.split(/\r?\n/);
            for (let line of lines) {
                line = line.trim();
                if (!line || !line.startsWith('data: ')) continue;
                const dataStr = line.substring(6).trim();
                if (!dataStr) continue;

                try {
                    const parsed = JSON.parse(dataStr);
                    if (parsed.error) {
                        streamError = true;
                        if (appState.activeChatId === chatId) {
                            const currentBotBody = document.getElementById(`body-${botMsgId}`);
                            if (currentBotBody) {
                                currentBotBody.innerHTML = formatMarkdownContent(`**Error:** ${parsed.error}\n\n*Please regenerate the response or try again.*`);
                            }
                            appendSystemErrorBubble(parsed.error);
                        }
                        return;
                    }

                    if (parsed.token) {
                        accumulatedBotText += parsed.token;
                        if (appState.activeChatId === chatId) {
                            const currentBotBody = document.getElementById(`body-${botMsgId}`);
                            if (currentBotBody) {
                                currentBotBody.innerHTML = formatMarkdownContent(accumulatedBotText);
                            }
                            scrollToBottom();
                        }
                    }

                    if (parsed.done) {
                        doneReceived = true;
                        console.log("Completion statistics:", parsed);
                    }
                } catch (pe) {
                    // If JSON parsing fails, retain the partial event for later
                    return false;
                }
            }
            return true;
        };
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            sseBuffer += decoder.decode(value, { stream: true });
            let eventSeparatorIndex;
            while ((eventSeparatorIndex = sseBuffer.indexOf('\n\n')) !== -1 || (eventSeparatorIndex = sseBuffer.indexOf('\r\n\r\n')) !== -1) {
                const separatorLength = sseBuffer[eventSeparatorIndex] === '\r' ? 4 : 2;
                const eventText = sseBuffer.slice(0, eventSeparatorIndex);
                sseBuffer = sseBuffer.slice(eventSeparatorIndex + separatorLength);
                const result = processSseEvent(eventText);
                if (result === false) {
                    // Keep the incomplete part and wait for more data
                    sseBuffer = eventText + (sseBuffer ? '\n\n' + sseBuffer : '');
                    break;
                }
                if (streamError) break;
            }
            if (streamError) {
                break;
            }
        }

        if (sseBuffer.trim().length > 0 && !streamError) {
            processSseEvent(sseBuffer);
        }
        
        // Post processing updates
        if (appState.activeChatId === chatId) {
            appState.currentReading = false;
            toggleSubmitStopButton(false);
        }

        if (!doneReceived && !streamError && accumulatedBotText.length > 0) {
            // Keep partial response visible but prompt the user to regenerate if needed
            const currentBotBody = document.getElementById(`body-${botMsgId}`);
            if (currentBotBody) {
                currentBotBody.innerHTML = formatMarkdownContent(accumulatedBotText + "\n\n*The response may be incomplete. Please regenerate to finish.*");
            }
        }
        
        // Refresh sidebar and active chat in case the server saved new history
        await loadChatsList();
        if (!streamError) {
            await selectChat(chatId);
        }
        
    } catch (err) {
        if (err.name === 'AbortError') {
            console.log("Generation aborted by user");
        } else {
            console.error("Connection error during stream:", err);
            removeTypingSkeletonBubble();
            const msg = (err && err.message) ? `Connection error: ${err.message}` : 'A connection timeout error occurred.';
            appendSystemErrorBubble(msg + "\n\nCheck server logs for details.");
        }
        stopGeneration();
    }
}

// Setup input buttons switches
function toggleSubmitStopButton(isStreaming) {
    const sendBtn = document.getElementById('send-msg-btn');
    const stopBtn = document.getElementById('stop-generation-btn');
    
    if (isStreaming) {
        sendBtn.classList.add('hidden');
        stopBtn.classList.remove('hidden');
    } else {
        sendBtn.classList.remove('hidden');
        stopBtn.classList.add('hidden');
    }
}

// Abort active generative SSE stream
function stopGeneration() {
    if (appState.currentStreamController) {
        appState.currentStreamController.abort();
        appState.currentStreamController = null;
    }
    appState.currentReading = false;
    toggleSubmitStopButton(false);
    removeTypingSkeletonBubble();
}

// Typing indicators managers
function appendTypingSkeletonBubble() {
    const list = document.getElementById('messages-list');
    const row = document.createElement('div');
    row.className = 'skeleton-row' ;
    row.id = 'typing-skeleton-indicator';
    row.innerHTML = `
        <div class="skeleton-wrapper">
            <div class="skeleton-avatar"></div>
            <div class="skeleton-main">
                <div class="skeleton-bar long"></div>
                <div class="skeleton-bar medium"></div>
                <div class="skeleton-bar short"></div>
            </div>
        </div>
    `;
    list.appendChild(row);
}

function removeTypingSkeletonBubble() {
    const indicator = document.getElementById('typing-skeleton-indicator');
    if (indicator) indicator.remove();
}

// Error bubbles
function appendSystemErrorBubble(text) {
    const list = document.getElementById('messages-list');
    const row = document.createElement('div');
    row.className = 'message-row bot-row';
    row.innerHTML = `
        <div class="message-content-wrapper">
            <div class="msg-avatar" style="background-color: var(--danger-light); color: var(--danger);">!</div>
            <div class="msg-main">
                <div class="msg-meta"><span class="sender-name">System Agent</span></div>
                <div class="msg-body text-danger"><strong>Error:</strong> ${escapeHTML(text)}</div>
            </div>
        </div>
    `;
    list.appendChild(row);
    scrollToBottom();
}

// Stream card stub
function createStreamingCardPlaceholder(msgId, modelName) {
    const list = document.getElementById('messages-list');
    const row = document.createElement('div');
    row.className = 'message-row bot-row';
    row.id = `msg-${msgId}`;
    
    row.innerHTML = `
        <div class="message-content-wrapper">
            <div class="msg-avatar">AI</div>
            <div class="msg-main">
                <div class="msg-header">
                </div>
                <div class="msg-body markdown-content" id="body-${msgId}">
                    <div class="typing-indicator">
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                    </div>
                </div>
            </div>
        </div>
    `;
    list.appendChild(row);
}

// Handle trigger inputs
function setPromptSuggestion(prompt) {
    document.getElementById('message-input').value = prompt;
    autoResizeInput(document.getElementById('message-input'));
    submitMessage();
}

// Sidebar open toggles
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('open');
}

// Trigger browser input upload click
function triggerFileInput() {
    document.getElementById('file-upload-input').click();
}

// Upload file ajax handler
async function handleFileUpload(e) {
    const files = e.target.files;
    if (files.length === 0) return;
    
    const previewArea = document.getElementById('attachment-preview-area');
    previewArea.classList.remove('hidden');
    
    for (let file of files) {
        // Construct visual loader pill
        const pillId = 'pill-' + Date.now() + Math.random().toString(36).substring(2,5);
        const pill = document.createElement('div');
        pill.className = 'preview-pill';
        pill.id = pillId;
        pill.innerHTML = `
            <i data-lucide="loader-2" class="animate-spin" style="width: 14px; height: 14px;"></i>
            <span>${escapeHTML(file.name)}</span>
        `;
        previewArea.appendChild(pill);
        lucide.createIcons();
        
        // Post multipart file
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            const response = await fetch('/api/file/upload', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            
            if (response.ok) {
                // Uploaded metadata
                const attachmentMeta = {
                    id: data.file.id,
                    name: data.file.name,
                    mimetype: data.file.mimetype,
                    size: data.file.size
                };
                
                appState.pendingAttachments.push(attachmentMeta);
                
                // Replace loader indicator with complete pill
                pill.innerHTML = `
                    <i data-lucide="file-text" style="color: var(--accent);"></i>
                    <span>${escapeHTML(file.name)}</span>
                    <button onclick="removePendingAttachment('${pillId}', '${data.file.id}')"><i data-lucide="x" style="width: 12px; height: 12px;"></i></button>
                `;
                lucide.createIcons();
            } else {
                pill.remove();
                alert(`Upload failed for ${file.name}: ${data.error}`);
            }
        } catch (err) {
            console.error("Upload crash:", err);
            pill.remove();
            alert(`A network error occurred uploading ${file.name}`);
        }
    }
    
    // Clear standard inputs files
    e.target.value = '';
}

function removePendingAttachment(pillId, fileId) {
    document.getElementById(pillId).remove();
    appState.pendingAttachments = appState.pendingAttachments.filter(a => a.id !== fileId);
    
    // Hide wrapper if empty
    if (appState.pendingAttachments.length === 0) {
        document.getElementById('attachment-preview-area').classList.add('hidden');
    }
}

function clearAttachmentsPreviews() {
    appState.pendingAttachments = [];
    document.getElementById('attachment-preview-area').innerHTML = '';
    document.getElementById('attachment-preview-area').classList.add('hidden');
}

// User dictation mic toggle handlers
let recordingActive = false;
function toggleVoiceDictation() {
    const micBtn = document.getElementById('voice-input-btn');
    const textarea = document.getElementById('message-input');
    
    if (recordingActive) {
        voiceAssistant.stopDictation();
        micBtn.classList.remove('active');
        recordingActive = false;
    } else {
        micBtn.classList.add('active');
        recordingActive = true;
        
        let startText = textarea.value;
        voiceAssistant.startDictation((text, isFinal) => {
            textarea.value = startText + (startText ? " " : "") + text;
            autoResizeInput(textarea);
            
            if (isFinal) {
                // keep final cursor
                startText = textarea.value;
            }
        });
    }
}

// Keyboard shortcuts handlers
function handleInputKeys(e) {
    // Enter key submits (without shift)
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        submitMessage();
    }
}

// Settings modal interactions
function openSettingsModal() {
    document.getElementById('settings-modal').classList.remove('hidden');
    // Load setting configurations
    document.getElementById('settings-pref-model').value = appState.settings.preferred_model;
    document.getElementById('settings-temp').value = appState.settings.temperature;
    document.getElementById('temp-val').textContent = appState.settings.temperature;
    document.getElementById('settings-lang').value = appState.settings.language || 'en';
    document.getElementById('settings-voice-speed').value = appState.settings.voice_speed || 1.0;
    document.getElementById('speed-val').textContent = appState.settings.voice_speed || 1.0;
    document.getElementById('settings-memory-toggle').checked = appState.settings.memory_enabled;
    
    // Open General tab by default
    switchSettingsTab({ currentTarget: document.querySelector('.tab-btn') }, 'general-tab');
    
    // Retrieve stored memory facts list
    loadMemoriesList();
}

function closeSettingsModal() {
    document.getElementById('settings-modal').classList.add('hidden');
}

function switchSettingsTab(e, tabId) {
    // Active markers
    const tabs = document.querySelectorAll('.tab-btn');
    tabs.forEach(t => t.classList.remove('active'));
    
    if (e.currentTarget) e.currentTarget.classList.add('active');
    
    const contents = document.querySelectorAll('.tab-content');
    contents.forEach(c => c.classList.add('hidden'));
    
    document.getElementById(tabId).classList.remove('hidden');
}

// Save settings JSON properties to backend
async function saveSettings() {
    const pref_model = document.getElementById('settings-pref-model').value;
    const temp = parseFloat(document.getElementById('settings-temp').value);
    const lang = document.getElementById('settings-lang').value;
    const voice_speed = parseFloat(document.getElementById('settings-voice-speed').value);
    
    const payload = {
        preferred_model: pref_model,
        temperature: temp,
        language: lang,
        voice_speed: voice_speed
    };
    
    const success = await saveSettingsBackend(payload);
    if (success) {
        appState.settings.preferred_model = pref_model;
        appState.settings.temperature = temp;
        appState.settings.language = lang;
        appState.settings.voice_speed = voice_speed;
        
        // Apply logic immediately
        document.getElementById('model-select').value = pref_model;
        voiceAssistant.setLanguage(lang);
        
        alert("Settings saved successfully!");
        closeSettingsModal();
    }
}

async function saveSettingsBackend(settingsPayload) {
    try {
        const response = await fetch('/api/settings', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settingsPayload)
        });
        return response.ok;
    } catch (err) {
        console.error("Save settings error:", err);
        return false;
    }
}

// Memory CRUD backend logic
async function loadMemoriesList() {
    const container = document.getElementById('memory-list-view');
    container.innerHTML = '<li>Loading stored facts...</li>';
    
    try {
        const response = await fetch('/api/memory');
        const memories = await response.json();
        container.innerHTML = '';
        
        if (memories.length === 0) {
            container.innerHTML = '<li style="color: var(--text-muted); font-style: italic;">No facts stored yet.</li>';
            return;
        }
        
        memories.forEach(mem => {
            const li = document.createElement('li');
            li.className = 'memory-row-item';
            li.innerHTML = `
                <span>${escapeHTML(mem.content)}</span>
                <button class="action-icon-btn text-danger" onclick="deleteMemoryFact('${mem._id}')" title="Delete Fact"><i data-lucide="trash-2"></i></button>
            `;
            container.appendChild(li);
        });
        
        lucide.createIcons();
    } catch (err) {
        container.innerHTML = '<li>Error loading memories.</li>';
    }
}

async function submitCustomMemory() {
    const input = document.getElementById('new-memory-text');
    const content = input.value.trim();
    if (!content) return;
    
    try {
        const response = await fetch('/api/memory', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content })
        });
        if (response.ok) {
            input.value = '';
            await loadMemoriesList();
        }
    } catch (err) {
        console.error("Save memory crash:", err);
    }
}

async function deleteMemoryFact(memId) {
    if (!confirm("Are you sure you want to delete this memory fact?")) return;
    
    try {
        const response = await fetch(`/api/memory/${memId}`, {
            method: 'DELETE'
        });
        if (response.ok) {
            await loadMemoriesList();
        }
    } catch (err) {
        console.error("Delete memory error:", err);
    }
}

async function toggleMemorySystemBackend(isEnabled) {
    await saveSettingsBackend({ memory_enabled: isEnabled });
    appState.settings.memory_enabled = isEnabled;
}

// User data export handlers
async function exportUserData() {
    try {
        const response = await fetch(`/api/chat/list?include_archived=true`);
        const chats = await response.json();
        
        // Export chats as a JSON download trigger
        const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(chats, null, 2));
        const downloadAnchor = document.createElement('a');
        downloadAnchor.setAttribute("href",     dataStr);
        downloadAnchor.setAttribute("download", `ai_assistant_export_${Date.now()}.json`);
        document.body.appendChild(downloadAnchor);
        downloadAnchor.click();
        downloadAnchor.remove();
    } catch (err) {
        alert("Failed to export conversations: " + err);
    }
}

// Delete account handles
async function triggerAccountDeletion() {
    const confirmName = prompt("WARNING: This will permanently delete your user profile and all conversations. To proceed, please type 'DELETE MY ACCOUNT' below:");
    if (confirmName !== "DELETE MY ACCOUNT") {
        alert("Confirmation text mismatch. Deletion cancelled.");
        return;
    }
    
    try {
        const response = await fetch('/api/settings/account', {
            method: 'DELETE'
        });
        
        if (response.ok) {
            alert("Your account has been deleted successfully.");
            window.location.href = '/signup';
        } else {
            alert("Failed to delete account. Try again later.");
        }
    } catch (err) {
        console.error("Delete account error:", err);
    }
}

// Thread operations sidebar modifiers (Pin/Archive/Delete/Rename)
async function togglePinChat(chatId, pinStatus) {
    try {
        const response = await fetch(`/api/chat/${chatId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ is_pinned: pinStatus })
        });
        if (response.ok) {
            await loadChatsList();
        }
    } catch (err) {
        console.error(err);
    }
}



function renameChatPrompt(chatId) {
    const currentTitle = document.getElementById(`title-${chatId}`).textContent;
    const newTitle = prompt("Enter a new title for this conversation:", currentTitle);
    
    if (newTitle === null) return; // cancelled
    const trimmed = newTitle.trim();
    if (!trimmed) return;
    
    updateChatDetails(chatId, { title: trimmed });
}

async function updateChatDetails(chatId, payload) {
    try {
        const response = await fetch(`/api/chat/${chatId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (response.ok) {
            await loadChatsList();
            if (chatId === appState.activeChatId) {
                // Update title in header too
                if (payload.title) {
                    document.getElementById('current-chat-title').textContent = 'Conversation Hub';
                }
            }
        }
    } catch (err) {
        console.error("Update chat details error:", err);
    }
}

async function changeActiveChatModel() {
    if (!appState.activeChatId) return;
    const activeModel = document.getElementById('model-select').value;
    await updateChatDetails(appState.activeChatId, { model: activeModel });
}

async function performChatDelete(chatId) {
    try {
        const response = await fetch(`/api/chat/${chatId}`, {
            method: 'DELETE'
        });
        if (response.ok) {
            appState.chats = appState.chats.filter(c => c._id !== chatId);
            if (chatId === appState.activeChatId) {
                showWelcomeScreen();
            } else {
                renderChatsInSidebar();
            }
        }
    } catch (err) {
        console.error(err);
    }
}

// Sidebars Filter
function filterChats() {
    renderChatsInSidebar();
}

function removeInlineConfirmation() {
    const existing = document.querySelector('.inline-confirmation-popover');
    if (existing) {
        existing.remove();
        document.removeEventListener('click', handleInlineConfirmationClickOutside);
    }
}

function handleInlineConfirmationClickOutside(event) {
    const popover = document.querySelector('.inline-confirmation-popover');
    if (popover && !popover.contains(event.target)) {
        removeInlineConfirmation();
    }
}

function createInlineConfirmation(button, message, confirmText, onConfirm) {
    removeInlineConfirmation();
    const popover = document.createElement('div');
    popover.className = 'inline-confirmation-popover';
    popover.innerHTML = `
        <div class="popover-message">${escapeHTML(message)}</div>
        <div class="popover-actions">
            <button class="btn btn-danger btn-sm confirm-btn">${escapeHTML(confirmText)}</button>
            <button class="btn btn-secondary btn-sm cancel-btn">Cancel</button>
        </div>
    `;

    document.body.appendChild(popover);

    const rect = button.getBoundingClientRect();
    const offsetTop = window.scrollY + rect.bottom + 8;
    const offsetLeft = window.scrollX + rect.right - popover.offsetWidth;
    popover.style.position = 'absolute';
    popover.style.top = `${offsetTop}px`;
    popover.style.left = `${Math.max(window.scrollX + 8, offsetLeft)}px`;
    popover.style.zIndex = 9999;

    const confirmBtn = popover.querySelector('.confirm-btn');
    const cancelBtn = popover.querySelector('.cancel-btn');

    confirmBtn.addEventListener('click', () => {
        onConfirm();
        removeInlineConfirmation();
    });
    cancelBtn.addEventListener('click', () => removeInlineConfirmation());
    setTimeout(() => document.addEventListener('click', handleInlineConfirmationClickOutside), 0);
}

function deleteChatPrompt(chatId, button) {
    if (!button) {
        return createInlineConfirmation(document.body, 'Are you sure you want to permanently delete this chat and all of its messages?', 'Delete', async () => {
            await performChatDelete(chatId);
        });
    }
    createInlineConfirmation(button, 'Delete this chat and all of its messages?', 'Delete', async () => {
        await performChatDelete(chatId);
    });
}

function promptClearChat() {
    if (!appState.activeChatId) return;
    const button = document.getElementById('clear-chat-btn');
    createInlineConfirmation(button, 'Clear all messages in this chat without deleting the conversation?', 'Clear', async () => {
        await performChatClear(appState.activeChatId);
    });
}

async function performChatClear(chatId) {
    try {
        const response = await fetch(`/api/chat/${chatId}/messages`, {
            method: 'DELETE'
        });
        if (response.ok) {
            renderChatHistory([]);
            showWelcomeScreen();
            appState.currentStreamController = null;
        }
    } catch (err) {
        console.error(err);
    }
}


// Edit Previous Prompt
function editPreviousMessage(msgId, originalContent) {
    const textarea = document.getElementById('message-input');
    textarea.value = originalContent;
    autoResizeInput(textarea);
    textarea.focus();
}

// Regenerate response
async function regenerateLastReply() {
    if (!appState.activeChatId) return;
    
    // Find the last user message text in database
    try {
        const response = await fetch(`/api/chat/${appState.activeChatId}`);
        const data = await response.json();
        const messages = data.messages;
        
        // Find last user message
        let lastUserMsg = null;
        for (let i = messages.length - 1; i >= 0; i--) {
            if (messages[i].role === 'user') {
                lastUserMsg = messages[i];
                break;
            }
        }
        
        if (lastUserMsg) {
            // Put it back in message text area and trigger send!
            document.getElementById('message-input').value = lastUserMsg.content;
            autoResizeInput(document.getElementById('message-input'));
            
            // Delete all trailing messages from this user message to start fresh regenerate cascade!
            // Wait, we don't strictly have to delete them, but for UI cleanliness we can delete messages from db
            // Let's just submit the message content fresh, it starts a new generation at bottom.
            submitMessage();
        }
    } catch (err) {
        console.error("Regenerate failed:", err);
    }
}

// Audio/Video Camera helpers
let activeLocalStream = null;
function openCameraModal() {
    const modal = document.getElementById('camera-modal');
    modal.classList.remove('hidden');
    
    const video = document.getElementById('camera-stream');
    const captureBtn = document.getElementById('capture-snap-btn');
    const uploadBtn = document.getElementById('upload-snap-btn');
    const imgPreview = document.getElementById('camera-preview-captured');
    
    // Reset buttons state
    captureBtn.classList.remove('hidden');
    uploadBtn.classList.add('hidden');
    imgPreview.classList.add('hidden');
    video.classList.remove('hidden');
    
    // Prompt camera permissions
    navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" } })
        .then(stream => {
            activeLocalStream = stream;
            video.srcObject = stream;
        })
        .catch(err => {
            console.error("Camera access blocked:", err);
            alert("Could not access camera. Ensure permissions are allowed.");
            closeCameraModal();
        });
}

function closeCameraModal() {
    document.getElementById('camera-modal').classList.add('hidden');
    if (activeLocalStream) {
        activeLocalStream.getTracks().forEach(track => track.stop());
        activeLocalStream = null;
    }
}

let capturedBlob = null;
function captureSnapshot() {
    const video = document.getElementById('camera-stream');
    const canvas = document.getElementById('camera-canvas');
    const img = document.getElementById('captured-img');
    const captureBtn = document.getElementById('capture-snap-btn');
    const uploadBtn = document.getElementById('upload-snap-btn');
    const imgPreview = document.getElementById('camera-preview-captured');
    
    // Draw frame to canvas
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    
    // Render preview image
    const dataURL = canvas.toDataURL('image/jpeg');
    img.src = dataURL;
    
    // Convert to blob
    canvas.toBlob(blob => {
        capturedBlob = blob;
    }, 'image/jpeg');
    
    // Toggle displays
    video.classList.add('hidden');
    imgPreview.classList.remove('hidden');
    captureBtn.classList.add('hidden');
    uploadBtn.classList.remove('hidden');
    
    // Stop camera track saving resource
    if (activeLocalStream) {
        activeLocalStream.getTracks().forEach(track => track.stop());
        activeLocalStream = null;
    }
}

async function uploadSnapshot() {
    if (!capturedBlob) return;
    
    const previewArea = document.getElementById('attachment-preview-area');
    previewArea.classList.remove('hidden');
    
    const filename = `snapshot_${Date.now()}.jpg`;
    
    // Visual loader pill
    const pillId = 'pill-' + Date.now();
    const pill = document.createElement('div');
    pill.className = 'preview-pill';
    pill.id = pillId;
    pill.innerHTML = `
        <i data-lucide="loader-2" class="animate-spin" style="width: 14px; height: 14px;"></i>
        <span>${filename}</span>
    `;
    previewArea.appendChild(pill);
    lucide.createIcons();
    
    // Build form data
    const formData = new FormData();
    formData.append('file', capturedBlob, filename);
    
    closeCameraModal();
    
    try {
        const response = await fetch('/api/file/upload', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();
        
        if (response.ok) {
            const attachmentMeta = {
                id: data.file.id,
                name: data.file.name,
                mimetype: data.file.mimetype,
                size: data.file.size
            };
            appState.pendingAttachments.push(attachmentMeta);
            
            pill.innerHTML = `
                <i data-lucide="image" style="color: var(--accent);"></i>
                <span>${filename}</span>
                <button onclick="removePendingAttachment('${pillId}', '${data.file.id}')"><i data-lucide="x" style="width: 12px; height: 12px;"></i></button>
            `;
            lucide.createIcons();
        } else {
            pill.remove();
            alert("Upload snapshot failed: " + data.error);
        }
    } catch (err) {
        pill.remove();
        alert("Snapshot upload network failure.");
    }
}

// Scroller helper
function scrollToBottom() {
    const container = document.getElementById('messages-container');
    container.scrollTop = container.scrollHeight;
}

// Message list scroll event to display floating bottom bar
document.getElementById('messages-container').addEventListener('scroll', (e) => {
    const btn = document.getElementById('scroll-btn');
    const container = e.target;
    
    // If scrolled up more than 400px from bottom, show scroll down button
    const distanceFromBottom = container.scrollHeight - container.scrollTop - container.clientHeight;
    if (distanceFromBottom > 400) {
        btn.classList.remove('hidden');
    } else {
        btn.classList.add('hidden');
    }
});

// UI formatting utilities
function formatMessageTime(isoString) {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function getModelShortName(modelId) {
    const model = appState.models.find(m => m.id === modelId);
    return model ? model.name.split(' (')[0] : modelId;
}
function escapeHTML(str) {
    if (!str) return "";
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}
function escapeQuote(str) {
    if (!str) return "";
    return str.replace(/'/g, "\\'").replace(/"/g, '\\"').replace(/\n/g, '\\n');
}
