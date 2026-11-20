/* API Service Module */

// Use relative path so it works with any host/port
const API_BASE_URL = window.MENTAL_HEALTH_API_URL || '/api';

class ApiService {
    constructor() {
        this.token = localStorage.getItem('access_token');
        this.role = localStorage.getItem('user_role');
    }

    // Set token after login
    setToken(token, role) {
        this.token = token;
        this.role = role;
        localStorage.setItem('access_token', token);
        localStorage.setItem('user_role', role);
    }

    // Get authorization header
    getAuthHeader() {
        const headers = {
            'Content-Type': 'application/json'
        };
        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }
        return headers;
    }

    // Generic fetch method
    async fetch(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        const headers = this.getAuthHeader();
        const config = {
            ...options,
            headers: {
                ...headers,
                ...options.headers
            }
        };

        try {
            const response = await fetch(url, config);
            
            // A 401 from a protected endpoint means an existing session is no
            // longer valid. A 401 from login simply means the supplied
            // credentials were rejected and should keep the server's message.
            if (response.status === 401 && endpoint !== '/auth/login') {
                this.clearAuth();
                if (typeof showPage === 'function') {
                    showPage('login');
                } else {
                    window.location.hash = '#login';
                }
                throw new Error('Session expired. Please login again.');
            }

            if (response.status === 401 && endpoint === '/auth/login') {
                this.clearAuth();
            }

            if (!response.ok) {
                const error = await response.json();
                let errorMessage = `HTTP Error: ${response.status}`;
                
                if (error.detail) {
                    // Handle validation errors (array of objects)
                    if (Array.isArray(error.detail)) {
                        errorMessage = error.detail.map(e => e.msg || JSON.stringify(e)).join('; ');
                    } else {
                        errorMessage = error.detail;
                    }
                }
                
                throw new Error(errorMessage);
            }

            return await response.json();
        } catch (error) {
            console.error(`API Error (${endpoint}):`, error);
            throw error;
        }
    }

    // Authentication
    async register(userData) {
        return this.fetch('/auth/register', {
            method: 'POST',
            body: JSON.stringify(userData)
        });
    }

    async login(username, password) {
        const response = await this.fetch('/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username, password }),
            headers: { 'Content-Type': 'application/json' }
        });
        return response;
    }

    // User Profile
    async getProfile() {
        return this.fetch('/users/profile');
    }

    async updateProfile(updates) {
        return this.fetch('/users/profile', {
            method: 'PUT',
            body: JSON.stringify(updates)
        });
    }

    // Chatbot
    async sendChatMessage(message, sessionId = null) {
        return this.fetch('/chatbot/message', {
            method: 'POST',
            body: JSON.stringify({
                message,
                session_id: sessionId
            })
        });
    }

    async getChatHistory(sessionId = null) {
        const params = sessionId ? `?session_id=${sessionId}` : '';
        return this.fetch(`/chatbot/history${params}`);
    }

    // Assessments
    async submitPHQ9(responses) {
        return this.fetch('/assessments/phq-9', {
            method: 'POST',
            body: JSON.stringify(responses)
        });
    }

    async submitGAD7(responses) {
        return this.fetch('/assessments/gad-7', {
            method: 'POST',
            body: JSON.stringify(responses)
        });
    }

    async submitDASSP21(responses) {
        return this.fetch('/assessments/dass-21', {
            method: 'POST',
            body: JSON.stringify(responses)
        });
    }

    async getAssessmentHistory() {
        return this.fetch('/assessments/history');
    }

    // Predictions
    async getCurrentPrediction() {
        return this.fetch('/predictions/current');
    }

    async generatePrediction(behavioralData) {
        return this.fetch('/predictions/generate', {
            method: 'POST',
            body: JSON.stringify(behavioralData)
        });
    }

    // Counseling sessions
    async getCounselors() {
        return this.fetch('/counselors');
    }

    async requestSession(sessionData) {
        return this.fetch('/sessions', {
            method: 'POST',
            body: JSON.stringify(sessionData)
        });
    }

    async getSessions() {
        return this.fetch('/sessions');
    }

    // Counselor endpoints
    async getCounselorStudents() {
        return this.fetch('/counselor/students');
    }

    async getStudentPredictions(studentId) {
        return this.fetch(`/counselor/student/${studentId}/predictions`);
    }

    async getHighRiskStudents() {
        return this.fetch('/counselor/high-risk-students');
    }

    async getNotifications() {
        return this.fetch('/notifications');
    }

    // Admin endpoints
    async getAdminDashboard() {
        return this.fetch('/admin/dashboard');
    }

    async generateReport(reportType) {
        return this.fetch(`/admin/reports?report_type=${reportType}`);
    }

    async getAdminUsers() {
        return this.fetch('/admin/users');
    }

    async updateUserStatus(userId, isActive) {
        return this.fetch(`/admin/users/${userId}/status`, {
            method: 'PUT',
            body: JSON.stringify({ is_active: isActive })
        });
    }

    // Health check
    async healthCheck() {
        return this.fetch('/health');
    }

    // Clear authentication
    clearAuth() {
        this.token = null;
        this.role = null;
        localStorage.removeItem('access_token');
        localStorage.removeItem('user_role');
    }
}

// Create global API service instance
const api = new ApiService();
