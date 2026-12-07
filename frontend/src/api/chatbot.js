import apiClient from './client';

export const queryChatbot = async (message) => {
  const response = await apiClient.post('/chatbot/query/', { message });
  return response.data;
};
