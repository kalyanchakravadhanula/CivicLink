import apiClient from './client';

export const loginUser = async (username, password) => {
  const response = await apiClient.post('/accounts/token/', { username, password });
  return response.data;
};

export const registerUser = async (userData) => {
  const response = await apiClient.post('/accounts/register/', userData);
  return response.data;
};

export const getMe = async () => {
  const response = await apiClient.get('/accounts/me/');
  return response.data;
};

export const fetchStaffMembers = async (departmentId, role) => {
  const params = {};
  if (departmentId) params.department = departmentId;
  if (role) params.role = role;
  const response = await apiClient.get('/accounts/staff/', { params });
  return response.data;
};

export const fetchUsersList = async () => {
  const response = await apiClient.get('/accounts/users/');
  return response.data;
};

export const createStaffUser = async (staffData) => {
  const response = await apiClient.post('/accounts/users/', staffData);
  return response.data;
};
