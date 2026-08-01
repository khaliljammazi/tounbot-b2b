import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '';
let csrfToken = null;

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
});

// Request interceptor to add auth token if needed
api.interceptors.request.use(
  async (config) => {
    const method = (config.method || 'get').toLowerCase();
    if (['post', 'put', 'patch', 'delete'].includes(method)
        && config.url?.startsWith('/api/')) {
      if (!csrfToken) {
        const response = await axios.get(`${API_BASE_URL}/api/v1/csrf`, {
          withCredentials: true
        });
        csrfToken = response.data.csrf_token;
      }
      config.headers['X-CSRF-Token'] = csrfToken;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response?.status === 403
        && error.response?.data?.error?.code === 'csrf_failed'
        && !error.config?._csrfRetry) {
      error.config._csrfRetry = true;
      csrfToken = null;
      return axios.get(`${API_BASE_URL}/api/v1/csrf`, { withCredentials: true })
        .then(response => {
          csrfToken = response.data.csrf_token;
          error.config.headers['X-CSRF-Token'] = csrfToken;
          return api.request(error.config);
        });
    }
    if (error.response) {
      // Handle specific error cases
      switch (error.response.status) {
        case 401:
          // Redirect to login or handle unauthorized access
          console.error('Unauthorized access');
          break;
        case 403:
          console.error('Forbidden access');
          break;
        case 404:
          console.error('Resource not found');
          break;
        case 500:
          console.error('Server error');
          break;
        default:
          console.error('API Error:', error.response.data);
      }
    } else if (error.request) {
      console.error('No response received:', error.request);
    } else {
      console.error('Error setting up request:', error.message);
    }

    return Promise.reject(error);
  }
);

// Auth API methods
export const authAPI = {
  login: (username, password) => api.post('/api/auth/login', { username, password }),
  register: (userData) => api.post('/api/auth/register', userData),
  logout: () => api.post('/api/auth/logout'),
  me: () => api.get('/api/auth/me'),
  changePassword: (currentPassword, newPassword) =>
    api.post('/api/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword
    }),
  getUsers: (limit = 100) => api.get(`/api/auth/users?limit=${limit}`),
  updateUser: (userId, userData) => api.put(`/api/auth/users/${userId}`, userData),
};

// Chatbot API methods
export const chatbotAPI = {
  sendMessage: (data) => api.post('/api/chatbot/message', data),
  sendVoiceMessage: (data) => api.post('/api/chatbot/voice', data),
  getConversations: (limit = 20) => api.get(`/api/chatbot/conversations?limit=${limit}`),
  getConversation: (conversationId) => api.get(`/api/chatbot/conversations/${conversationId}`),
  getLanguages: () => api.get('/api/chatbot/languages'),
  getVoices: () => api.get('/api/chatbot/voices'),
  submitFeedback: (data) => api.post('/api/chatbot/feedback', data),
};

// Admin API methods
export const adminAPI = {
  getOverview: () => api.get('/api/v1/admin/overview'),
  getDashboard: () => api.get('/api/admin/dashboard'),
  getKnowledgeBase: (params) => api.get('/api/admin/knowledge-base', { params }),
  getKnowledgeCategories: () => api.get('/api/admin/knowledge-base/categories'),
  getConversations: (params) => api.get('/api/admin/conversations', { params }),
  getConversationDetail: (conversationId) => api.get(`/api/admin/conversations/${conversationId}`),
  getFeedback: (params) => api.get('/api/admin/feedback', { params }),
  exportFeedback: (params) => api.get('/api/admin/feedback/export', {
    params,
    responseType: 'blob'
  }),
  getQualityReport: () => api.get('/api/admin/quality-report'),
  getHealth: () => api.get('/api/admin/health'),
  getSettings: () => api.get('/api/admin/settings'),
  updateSettings: (settings) => api.put('/api/admin/settings', settings),
  startScrape: () => api.post('/api/v1/admin/scrape'),
  startIndex: () => api.post('/api/v1/admin/index'),
  getPipelineRuns: () => api.get('/api/v1/admin/runs'),
  getJob: (jobId) => api.get(`/api/v1/jobs/${jobId}`),
  startEvaluation: (name = 'multilingual-baseline') =>
    api.post('/api/v1/admin/evaluations', { name }),
  getEvaluation: (runId) => api.get(`/api/v1/admin/evaluations/${runId}`),
  getUnanswered: (status = 'open') => api.get('/api/v1/admin/unanswered', { params: { status } }),
  updateUnanswered: (id, data) => api.patch(`/api/v1/admin/unanswered/${id}`, data),
};

// Health check
export const healthCheck = () => api.get('/api/health');

export default api;
