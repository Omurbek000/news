import { useCallback, useEffect, useState } from 'react';
import api from '../api/axios';
import { AuthContext } from './useAuth';

const getStoredTokens = () => {
  try {
    return JSON.parse(localStorage.getItem('tokens') || '{}');
  } catch {
    return {};
  }
};

const sumUnread = (dialogs) =>
  dialogs.reduce((total, dialog) => total + (dialog.unread_count || 0), 0);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(getStoredTokens().access));
  const [unreadCount, setUnreadCount] = useState(0);
  const [notificationsCount, setNotificationsCount] = useState(0);

  useEffect(() => {
    if (!getStoredTokens().access) return;
    api.get('/users/me/')
      .then(res => setUser(res.data))
      .catch(() => {
        localStorage.removeItem('tokens');
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const fetchUnreadCount = useCallback(async () => {
    try {
      const res = await api.get('/messages/dialogs/');
      setUnreadCount(sumUnread(res.data.results || res.data));
    } catch { /* ignore */ }
  }, []);

  const fetchNotificationsCount = useCallback(async () => {
    try {
      const res = await api.get('/notifications/unread-count/');
      setNotificationsCount(res.data.count || 0);
    } catch { /* ignore */ }
  }, []);

  useEffect(() => {
    if (!user) return;
    api.get('/messages/dialogs/')
      .then(res => setUnreadCount(sumUnread(res.data.results || res.data)))
      .catch(() => {});
    api.get('/notifications/unread-count/')
      .then(res => setNotificationsCount(res.data.count || 0))
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    const handleForcedLogout = () => {
      localStorage.removeItem('tokens');
      setUser(null);
      setUnreadCount(0);
      setNotificationsCount(0);
    };
    window.addEventListener('auth:logout', handleForcedLogout);
    return () => window.removeEventListener('auth:logout', handleForcedLogout);
  }, []);

  const login = async (username, password) => {
    const res = await api.post('/auth/login/', { username, password });
    localStorage.setItem('tokens', JSON.stringify({ access: res.data.access, refresh: res.data.refresh }));
    const userRes = await api.get('/users/me/');
    setUser(userRes.data);
    return res.data;
  };

  const register = (data) => api.post('/auth/register/', data);

  const logout = async () => {
    const tokens = getStoredTokens();
    if (tokens.refresh) {
      try {
        await api.post('/auth/logout/', { refresh: tokens.refresh });
      } catch {
        /* токен уже недействителен — всё равно чистим локально */
      }
    }
    localStorage.removeItem('tokens');
    setUser(null);
    setUnreadCount(0);
    setNotificationsCount(0);
  };

  const updateUser = (data) => api.patch('/users/me/', data).then(res => setUser(res.data));

  const uploadAvatar = async (file) => {
    const formData = new FormData();
    formData.append('avatar', file);
    const res = await api.patch('/users/me/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    setUser(res.data);
    return res.data;
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, updateUser, uploadAvatar, unreadCount, refreshUnreadCount: fetchUnreadCount, notificationsCount, refreshNotificationsCount: fetchNotificationsCount }}>
      {children}
    </AuthContext.Provider>
  );
};
