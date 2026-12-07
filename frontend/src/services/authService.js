import api from './api';

// All paths below are verified against the active Django URL configuration
// (backend/civiclink_backend/urls.py -> /api/accounts/...).
export const authService = {
  login: async (username, password) => {
    const response = await api.post('/accounts/token/', { username, password });
    if (response.data.access) {
      sessionStorage.setItem('access_token', response.data.access);
      sessionStorage.setItem('refresh_token', response.data.refresh);
      sessionStorage.setItem('user', JSON.stringify(response.data.user));
    }
    return response.data;
  },

  register: async (userData) => {
    // Public registration always creates a CITIZEN account (enforced server-side).
    const response = await api.post('/accounts/register/', userData);
    return response.data;
  },

  getProfile: async () => {
    const response = await api.get('/accounts/me/');
    sessionStorage.setItem('user', JSON.stringify(response.data));
    return response.data;
  },

  updateProfile: async (profileData) => {
    const response = await api.patch('/accounts/me/', profileData);
    sessionStorage.setItem('user', JSON.stringify(response.data));
    return response.data;
  },

  // Used by Department Head dashboards (IsOfficer permission server-side).
  getDepartmentOfficers: async (departmentId) => {
    const params = { role: 'OFFICER' };
    if (departmentId) params.department = departmentId;
    const response = await api.get('/accounts/staff/', { params });
    return response.data;
  },

  logout: () => {
    sessionStorage.removeItem('access_token');
    sessionStorage.removeItem('refresh_token');
    sessionStorage.removeItem('user');
  },

  getCurrentUser: () => {
    const userStr = sessionStorage.getItem('user');
    return userStr ? JSON.parse(userStr) : null;
  }
};
