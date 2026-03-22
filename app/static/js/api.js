const API_BASE = '/api';

async function apiRequest(endpoint, options = {}) {
    const token = localStorage.getItem('deepresearch_token');
    
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
            ...(token && { 'Authorization': `Bearer ${token}` })
        }
    };
    
    const mergedOptions = {
        ...defaultOptions,
        ...options,
        headers: {
            ...defaultOptions.headers,
            ...options.headers
        }
    };
    
    let response = await fetch(`${API_BASE}${endpoint}`, mergedOptions);
    
    if (response.status === 401) {
        const newToken = await refreshAccessToken();
        if (newToken) {
            mergedOptions.headers['Authorization'] = `Bearer ${newToken}`;
            response = await fetch(`${API_BASE}${endpoint}`, mergedOptions);
        }
    }
    
    return response;
}

async function getCurrentUser() {
    const response = await apiRequest('/auth/me');
    if (!response.ok) {
        throw new Error('获取用户信息失败');
    }
    return response.json();
}

async function updateUser(userId, data) {
    const response = await apiRequest(`/users/${userId}`, {
        method: 'PUT',
        body: JSON.stringify(data)
    });
    if (!response.ok) {
        throw new Error('更新用户信息失败');
    }
    return response.json();
}

async function getSessions() {
    const response = await apiRequest('/sessions/');
    if (!response.ok) {
        throw new Error('获取会话列表失败');
    }
    return response.json();
}

async function getActiveSessions() {
    const response = await apiRequest('/sessions/active');
    if (!response.ok) {
        throw new Error('获取活跃会话失败');
    }
    return response.json();
}

async function revokeSession(sessionId) {
    const response = await apiRequest(`/sessions/${sessionId}`, {
        method: 'DELETE'
    });
    if (!response.ok) {
        throw new Error('撤销会话失败');
    }
    return response.json();
}

async function revokeAllSessions() {
    const response = await apiRequest('/sessions/', {
        method: 'DELETE'
    });
    if (!response.ok) {
        throw new Error('撤销所有会话失败');
    }
    return response.json();
}

async function getConversations(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    const response = await apiRequest(`/conversations/?${queryString}`);
    if (!response.ok) {
        throw new Error('获取对话列表失败');
    }
    return response.json();
}

async function createConversation(data) {
    const response = await apiRequest('/conversations/', {
        method: 'POST',
        body: JSON.stringify(data)
    });
    if (!response.ok) {
        throw new Error('创建对话失败');
    }
    return response.json();
}

async function getConversation(conversationId) {
    const response = await apiRequest(`/conversations/${conversationId}`);
    if (!response.ok) {
        throw new Error('获取对话详情失败');
    }
    return response.json();
}

async function updateConversation(conversationId, data) {
    const response = await apiRequest(`/conversations/${conversationId}`, {
        method: 'PUT',
        body: JSON.stringify(data)
    });
    if (!response.ok) {
        throw new Error('更新对话失败');
    }
    return response.json();
}

async function deleteConversation(conversationId) {
    const response = await apiRequest(`/conversations/${conversationId}`, {
        method: 'DELETE'
    });
    if (!response.ok) {
        throw new Error('删除对话失败');
    }
    return response.json();
}

async function getDocuments(params = {}) {
    const queryString = new URLSearchParams(params).toString();
    const response = await apiRequest(`/documents/?${queryString}`);
    if (!response.ok) {
        throw new Error('获取文档列表失败');
    }
    return response.json();
}

async function getDocument(documentId) {
    const response = await apiRequest(`/documents/${documentId}`);
    if (!response.ok) {
        throw new Error('获取文档详情失败');
    }
    return response.json();
}

async function uploadDocument(formData) {
    const token = localStorage.getItem('deepresearch_token');
    const response = await fetch(`${API_BASE}/documents/upload`, {
        method: 'POST',
        headers: {
            ...(token && { 'Authorization': `Bearer ${token}` })
        },
        body: formData
    });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || '上传文档失败');
    }
    return response.json();
}

async function deleteDocument(documentId) {
    const response = await apiRequest(`/documents/${documentId}`, {
        method: 'DELETE'
    });
    if (!response.ok) {
        throw new Error('删除文档失败');
    }
    return response.json();
}

async function analyzeDocument(documentId, analysisType = 'general', customPrompt = null) {
    const response = await apiRequest('/analysis/analyze', {
        method: 'POST',
        body: JSON.stringify({
            document_id: documentId,
            analysis_type: analysisType,
            custom_prompt: customPrompt
        })
    });
    if (!response.ok) {
        throw new Error('分析文档失败');
    }
    return response.json();
}

async function chat(message, conversationId = null, documentIds = []) {
    const response = await apiRequest('/analysis/chat', {
        method: 'POST',
        body: JSON.stringify({
            message,
            conversation_id: conversationId,
            document_ids: documentIds
        })
    });
    if (!response.ok) {
        throw new Error('发送消息失败');
    }
    return response.json();
}

async function attachDocumentToConversation(documentId, conversationId) {
    const response = await apiRequest(`/documents/${documentId}/attach/${conversationId}`, {
        method: 'POST'
    });
    if (!response.ok) {
        throw new Error('关联文档失败');
    }
    return response.json();
}
