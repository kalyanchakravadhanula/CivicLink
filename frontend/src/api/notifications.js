import apiClient from './client';

export const fetchNotifications = async () => {
  const response = await apiClient.get('/notifications/');
  return response.data;
};

export const markNotificationRead = async (id) => {
  const response = await apiClient.post(`/notifications/${id}/mark_read/`);
  return response.data;
};

export const markAllNotificationsRead = async () => {
  const response = await apiClient.post('/notifications/mark_all_read/');
  return response.data;
};
