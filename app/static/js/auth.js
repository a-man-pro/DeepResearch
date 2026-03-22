const API_BASE = '/api';
const TOKEN_KEY = 'deepresearch_token';
const REFRESH_TOKEN_KEY = 'deepresearch_refresh_token';

function getAccessToken() {
    return localStorage.getItem(TOKEN_KEY);
}

function getRefreshToken() {
    return localStorage.getItem(REFRESH_TOKEN_KEY);
}

function setTokens(accessToken, refreshToken) {
    localStorage.setItem(TOKEN_KEY, accessToken);
    if (refreshToken) {
        localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
    }
}

function clearTokens() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
}

function isAuthenticated() {
    return !!getAccessToken();
}

async function login(username, password) {
    const response = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ username, password })
    });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || '登录失败');
    }
    
    const data = await response.json();
    setTokens(data.access_token, data.refresh_token);
    
    window.location.href = '/static/index.html';
}

async function ssoLogin() {
    try {
        const response = await fetch(`${API_BASE}/auth/sso/authorize`);
        const data = await response.json();
        window.location.href = data.authorize_url;
    } catch (error) {
        alert('SSO登录失败: ' + error.message);
    }
}

async function logout() {
    try {
        await fetch(`${API_BASE}/auth/logout`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${getAccessToken()}`
            }
        });
    } catch (error) {
        console.error('Logout error:', error);
    }
    
    clearTokens();
    window.location.href = '/static/login.html';
}

async function refreshAccessToken() {
    const refreshToken = getRefreshToken();
    if (!refreshToken) {
        clearTokens();
        window.location.href = '/static/login.html';
        return null;
    }
    
    try {
        const response = await fetch(`${API_BASE}/auth/refresh`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ refresh_token: refreshToken })
        });
        
        if (!response.ok) {
            clearTokens();
            window.location.href = '/static/login.html';
            return null;
        }
        
        const data = await response.json();
        setTokens(data.access_token, data.refresh_token);
        return data.access_token;
    } catch (error) {
        clearTokens();
        window.location.href = '/static/login.html';
        return null;
    }
}

function handleCallback() {
    const urlParams = new URLSearchParams(window.location.search);
    const accessToken = urlParams.get('access_token');
    const refreshToken = urlParams.get('refresh_token');
    
    if (accessToken) {
        setTokens(accessToken, refreshToken);
        window.history.replaceState({}, document.title, window.location.pathname);
    }
}

async function checkAuth() {
    if (!isAuthenticated()) {
        handleCallback();
    }
    
    if (!isAuthenticated()) {
        window.location.href = '/static/login.html';
        return false;
    }
    
    return true;
}
