import React, { createContext, useContext, useState, useEffect } from 'react';
import { useAuth } from './AuthContext';
import { fetchNotifications, markAllNotificationsRead as markAllApi, markNotificationRead as markOneApi } from '../api/notifications';

const NotificationContext = createContext(null);

export const NotificationProvider = ({ children }) => {
  const { user } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const loadNotifications = async () => {
    if (!user) return;
    try {
      const data = await fetchNotifications();
      const list = data.results || data || [];
      setNotifications(list);
      setUnreadCount(list.filter(n => !n.is_read).length);
    } catch (err) {
      console.error('Failed to load notifications', err);
    }
  };

  useEffect(() => {
    if (user) {
      loadNotifications();

      // Setup WebSocket connection for real-time notifications.
      // The SPA has no session cookie, so the handshake is authenticated with
      // the JWT access token as a query parameter; the server verifies it and
      // derives the private room from the token's user (clients can never
      // subscribe to another user's room). Path is proxied same-origin in dev
      // (vite.config.js) and prod.
      const wsScheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
      const accessToken = sessionStorage.getItem('access_token') || '';
      const wsUrl = `${wsScheme}://${window.location.host}/ws/civic/user/?token=${encodeURIComponent(accessToken)}`;

      let socket;
      try {
        socket = new WebSocket(wsUrl);
        socket.onmessage = (event) => {
          const payload = JSON.parse(event.data);
          if (payload.type === 'NOTIFICATION' || payload.type === 'COMPLAINT_UPDATE') {
            loadNotifications();
          }
        };
        socket.onclose = (event) => {
          // Handshake rejections are close codes 4401/4403 at the ASGI level,
          // but through a dev/reverse proxy browsers often surface them as an
          // abnormal closure (1006) instead. Either way there is no realtime
          // channel: the UI degrades gracefully — notifications keep loading
          // over REST on demand (loadNotifications / mark-read actions).
          if (event.code === 4401 || event.code === 4403 || event.code === 1006) {
            console.warn(`Realtime channel closed (code ${event.code}); continuing with REST polling.`);
          }
        };
      } catch (err) {
        console.warn('WebSocket connection not active', err);
      }

      // Polling backs up the live channel so a demo never looks stale.
      const poll = setInterval(loadNotifications, 10000);

      return () => {
        clearInterval(poll);
        if (socket) socket.close();
      };
    } else {
      setNotifications([]);
      setUnreadCount(0);
    }
  }, [user]);

  const markAllRead = async () => {
    try {
      await markAllApi();
      setNotifications(prev => prev.map(n => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch (err) {
      console.error('Failed to mark all read', err);
    }
  };

  const markOneRead = async (id) => {
    try {
      await markOneApi(id);
      setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n));
      setUnreadCount(prev => Math.max(0, prev - 1));
    } catch (err) {
      console.error('Failed to mark notification read', err);
    }
  };

  return (
    <NotificationContext.Provider value={{
      notifications,
      unreadCount,
      loadNotifications,
      markAllRead,
      markOneRead
    }}>
      {children}
    </NotificationContext.Provider>
  );
};

export const useNotifications = () => {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error('useNotifications must be used within NotificationProvider');
  }
  return context;
};
