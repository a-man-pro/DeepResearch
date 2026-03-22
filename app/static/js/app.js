let currentUser = null;
let currentConversation = null;
let attachedDocuments = [];

document.addEventListener('DOMContentLoaded', async () => {
    const isAuthenticated = await checkAuth();
    if (!isAuthenticated) return;
    
    await initApp();
});

async function initApp() {
    try {
        currentUser = await getCurrentUser();
        updateUserInfo();
        
        initNavigation();
        await loadConversations();
        await loadDocuments();
        await loadSessions();
        loadProfileData();
        
        initUploadArea();
        initMessageInput();
    } catch (error) {
        console.error('初始化失败:', error);
        alert('初始化失败，请刷新页面重试');
    }
}

function updateUserInfo() {
    const userNameEl = document.getElementById('currentUserName');
    if (userNameEl && currentUser) {
        userNameEl.textContent = currentUser.full_name || currentUser.username;
    }
}

function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const page = item.dataset.page;
            showPage(page);
            
            navItems.forEach(i => i.classList.remove('active'));
            item.classList.add('active');
        });
    });
}

function showPage(pageName) {
    const pages = document.querySelectorAll('.page');
    pages.forEach(page => page.classList.remove('active'));
    
    const targetPage = document.getElementById(`${pageName}Page`);
    if (targetPage) {
        targetPage.classList.add('active');
    }
}

async function loadConversations() {
    try {
        const conversations = await getConversations();
        const listEl = document.getElementById('conversationList');
        
        listEl.innerHTML = conversations.map(conv => `
            <div class="conversation-item" data-id="${conv.id}" onclick="selectConversation('${conv.id}')">
                <span class="conv-title">${conv.title || '未命名对话'}</span>
            </div>
        `).join('');
    } catch (error) {
        console.error('加载对话列表失败:', error);
    }
}

async function selectConversation(conversationId) {
    try {
        const conversation = await getConversation(conversationId);
        currentConversation = conversation;
        
        document.querySelectorAll('.conversation-item').forEach(item => {
            item.classList.toggle('active', item.dataset.id === conversationId);
        });
        
        renderMessages(conversation.messages || []);
    } catch (error) {
        console.error('加载对话详情失败:', error);
    }
}

function renderMessages(messages) {
    const container = document.getElementById('chatMessages');
    
    if (messages.length === 0) {
        container.innerHTML = `
            <div class="welcome-message">
                <h2>继续对话</h2>
                <p>输入您的问题继续分析</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = messages.map(msg => `
        <div class="message ${msg.role}">
            <div class="role">${msg.role === 'user' ? '您' : 'AI助手'}</div>
            <div class="content">${formatMessage(msg.content)}</div>
        </div>
    `).join('');
    
    container.scrollTop = container.scrollHeight;
}

function formatMessage(content) {
    return content.replace(/\n/g, '<br>');
}

function createNewConversation() {
    currentConversation = null;
    
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.classList.remove('active');
    });
    
    document.getElementById('chatMessages').innerHTML = `
        <div class="welcome-message">
            <h2>新对话</h2>
            <p>上传文档或直接提问开始分析</p>
            <div class="quick-actions">
                <button class="btn btn-outline" onclick="showUploadModal()">
                    📤 上传文档
                </button>
            </div>
        </div>
    `;
    
    attachedDocuments = [];
    renderAttachedDocs();
}

async function loadDocuments() {
    try {
        const documents = await getDocuments();
        const gridEl = document.getElementById('documentsGrid');
        
        gridEl.innerHTML = documents.map(doc => `
            <div class="document-card">
                <div class="doc-icon">${getDocIcon(doc.file_type)}</div>
                <div class="doc-name">${doc.original_filename}</div>
                <div class="doc-meta">
                    ${formatFileSize(doc.file_size)} · ${formatDate(doc.created_at)}
                </div>
                <span class="doc-status ${doc.status}">${getStatusText(doc.status)}</span>
                <div style="margin-top: 0.5rem;">
                    <button class="btn btn-outline btn-sm" onclick="analyzeDoc('${doc.id}')">
                        分析
                    </button>
                    <button class="btn btn-outline btn-sm" onclick="attachDoc('${doc.id}')">
                        添加到对话
                    </button>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('加载文档列表失败:', error);
    }
}

function getDocIcon(fileType) {
    const icons = {
        'pdf': '📕',
        'docx': '📘',
        'xlsx': '📗',
        'xls': '📗',
        'csv': '📊',
        'txt': '📄'
    };
    return icons[fileType] || '📄';
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function formatDate(dateStr) {
    return new Date(dateStr).toLocaleDateString('zh-CN');
}

function getStatusText(status) {
    const texts = {
        'pending': '等待处理',
        'processing': '处理中',
        'completed': '已完成',
        'failed': '处理失败'
    };
    return texts[status] || status;
}

async function loadSessions() {
    try {
        const sessions = await getActiveSessions();
        const listEl = document.getElementById('sessionsList');
        
        listEl.innerHTML = sessions.map(session => `
            <div class="session-item">
                <div class="session-info">
                    <div class="session-ip">${session.ip_address || '未知IP'}</div>
                    <div class="session-time">
                        创建于 ${formatDate(session.created_at)} · 
                        最后活动 ${formatDate(session.last_activity_at)}
                    </div>
                </div>
                <div class="session-status">
                    <span class="status-dot ${session.is_active ? '' : 'inactive'}"></span>
                    <button class="btn btn-outline btn-sm" onclick="revokeSessionById('${session.id}')">
                        撤销
                    </button>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('加载会话列表失败:', error);
    }
}

async function revokeSessionById(sessionId) {
    if (!confirm('确定要撤销此会话吗？')) return;
    
    try {
        await revokeSession(sessionId);
        await loadSessions();
    } catch (error) {
        alert('撤销会话失败: ' + error.message);
    }
}

async function revokeAllSessions() {
    if (!confirm('确定要撤销所有会话吗？这将使所有设备退出登录。')) return;
    
    try {
        await revokeAllSessions();
        logout();
    } catch (error) {
        alert('撤销会话失败: ' + error.message);
    }
}

function loadProfileData() {
    if (currentUser) {
        document.getElementById('profileUsername').value = currentUser.username;
        document.getElementById('profileEmail').value = currentUser.email;
        document.getElementById('profileFullName').value = currentUser.full_name || '';
        document.getElementById('profileDepartment').value = currentUser.department || '';
    }
}

async function updateProfile() {
    const fullName = document.getElementById('profileFullName').value;
    const department = document.getElementById('profileDepartment').value;
    
    try {
        await updateUser(currentUser.id, { full_name: fullName, department });
        currentUser.full_name = fullName;
        currentUser.department = department;
        updateUserInfo();
        alert('保存成功');
    } catch (error) {
        alert('保存失败: ' + error.message);
    }
}

function initUploadArea() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    
    uploadArea.addEventListener('click', () => fileInput.click());
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = 'var(--primary-color)';
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.style.borderColor = 'var(--border-color)';
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = 'var(--border-color)';
        handleFiles(e.dataTransfer.files);
    });
    
    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });
}

let filesToUpload = [];

function handleFiles(files) {
    filesToUpload = Array.from(files);
    const listEl = document.getElementById('uploadList');
    
    listEl.innerHTML = filesToUpload.map((file, index) => `
        <div class="upload-item">
            <span>${file.name} (${formatFileSize(file.size)})</span>
            <button class="btn btn-icon" onclick="removeFile(${index})">×</button>
        </div>
    `).join('');
}

function removeFile(index) {
    filesToUpload.splice(index, 1);
    handleFiles(filesToUpload);
}

function showUploadModal() {
    document.getElementById('uploadModal').classList.add('show');
}

function hideUploadModal() {
    document.getElementById('uploadModal').classList.remove('show');
    filesToUpload = [];
    document.getElementById('uploadList').innerHTML = '';
}

async function uploadFiles() {
    if (filesToUpload.length === 0) {
        alert('请选择文件');
        return;
    }
    
    for (const file of filesToUpload) {
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            await uploadDocument(formData);
        } catch (error) {
            alert(`上传 ${file.name} 失败: ${error.message}`);
            return;
        }
    }
    
    hideUploadModal();
    await loadDocuments();
    alert('上传成功');
}

function initMessageInput() {
    const input = document.getElementById('messageInput');
    
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
}

async function sendMessage() {
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    input.value = '';
    
    const container = document.getElementById('chatMessages');
    const welcomeMsg = container.querySelector('.welcome-message');
    if (welcomeMsg) {
        container.innerHTML = '';
    }
    
    container.innerHTML += `
        <div class="message user">
            <div class="role">您</div>
            <div class="content">${formatMessage(message)}</div>
        </div>
    `;
    
    container.innerHTML += `
        <div class="message assistant" id="loadingMessage">
            <div class="role">AI助手</div>
            <div class="content">正在思考...</div>
        </div>
    `;
    
    container.scrollTop = container.scrollHeight;
    
    try {
        const docIds = attachedDocuments.map(d => d.id);
        const response = await chat(message, currentConversation?.id, docIds);
        
        currentConversation = { id: response.conversation_id };
        
        const loadingMsg = document.getElementById('loadingMessage');
        loadingMsg.innerHTML = `
            <div class="role">AI助手</div>
            <div class="content">${formatMessage(response.message.content)}</div>
        `;
        loadingMsg.removeAttribute('id');
        
        container.scrollTop = container.scrollHeight;
        
        await loadConversations();
    } catch (error) {
        const loadingMsg = document.getElementById('loadingMessage');
        loadingMsg.innerHTML = `
            <div class="role">AI助手</div>
            <div class="content" style="color: var(--danger-color);">错误: ${error.message}</div>
        `;
        loadingMsg.removeAttribute('id');
    }
}

async function analyzeDoc(docId) {
    showPage('chat');
    
    const container = document.getElementById('chatMessages');
    container.innerHTML = `
        <div class="message assistant">
            <div class="role">AI助手</div>
            <div class="content">正在分析文档...</div>
        </div>
    `;
    
    try {
        const result = await analyzeDocument(docId);
        
        container.innerHTML = `
            <div class="message assistant">
                <div class="role">AI助手</div>
                <div class="content">
                    <h4>分析摘要</h4>
                    <p>${result.summary}</p>
                    
                    <h4>关键洞察</h4>
                    <ul>
                        ${result.key_insights.map(i => `<li>${i}</li>`).join('')}
                    </ul>
                    
                    <h4>建议</h4>
                    <ul>
                        ${result.recommendations.map(r => `<li>${r}</li>`).join('')}
                    </ul>
                </div>
            </div>
        `;
    } catch (error) {
        container.innerHTML = `
            <div class="message assistant">
                <div class="role">AI助手</div>
                <div class="content" style="color: var(--danger-color);">分析失败: ${error.message}</div>
            </div>
        `;
    }
}

function attachDoc(docId) {
    const doc = { id: docId, name: '文档' };
    if (!attachedDocuments.find(d => d.id === docId)) {
        attachedDocuments.push(doc);
        renderAttachedDocs();
    }
    showPage('chat');
}

function renderAttachedDocs() {
    const container = document.getElementById('attachedDocs');
    container.innerHTML = attachedDocuments.map((doc, index) => `
        <span class="doc-tag">
            📄 ${doc.name}
            <span class="remove" onclick="removeAttachedDoc(${index})">×</span>
        </span>
    `).join('');
}

function removeAttachedDoc(index) {
    attachedDocuments.splice(index, 1);
    renderAttachedDocs();
}
