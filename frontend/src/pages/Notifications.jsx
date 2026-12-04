import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/axios';
import { useAuth } from '../contexts/useAuth';

export default function Notifications() {
  const { refreshNotificationsCount } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [nextPageUrl, setNextPageUrl] = useState(null);
  const [loading, setLoading] = useState(true);

  const markRead = useCallback(async () => {
    try {
      await api.post('/notifications/read/');
      refreshNotificationsCount();
    } catch {
      /* ignore */
    }
  }, [refreshNotificationsCount]);

  useEffect(() => {
    let ignore = false;
    api.get('/notifications/')
      .then(res => {
        if (ignore) return;
        setNotifications(res.data.results || res.data);
        setNextPageUrl(res.data.next || null);
        return markRead();
      })
      .catch(console.error)
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => { ignore = true; };
  }, [markRead]);

  const loadMore = async () => {
    if (!nextPageUrl) return;
    try {
      const res = await api.get(nextPageUrl);
      setNotifications(prev => [...prev, ...(res.data.results || res.data)]);
      setNextPageUrl(res.data.next || null);
      await markRead();
    } catch (err) {
      console.error(err);
    }
  };

  const notificationText = (notification) => (
    notification.type === 'comment'
      ? `оставил комментарий к посту «${notification.post_title}»`
      : `лайкнул ваш пост «${notification.post_title}»`
  );

  if (loading) return <div className="container">Загрузка...</div>;

  return (
    <div className="container" style={{ maxWidth: '760px' }}>
      <h2 style={{ marginBottom: '1.2rem' }}>🔔 Уведомления</h2>

      {notifications.length === 0 && (
        <div className="no-posts">Уведомлений пока нет</div>
      )}

      {notifications.map(notification => (
        <div
          key={notification.id}
          style={{
            display: 'flex',
            gap: '0.9rem',
            alignItems: 'flex-start',
            background: notification.is_read ? '#1e293b' : 'rgba(249, 115, 22, 0.15)',
            border: '1px solid rgba(255, 255, 255, 0.08)',
            borderRadius: '16px',
            padding: '1rem 1.2rem',
            marginBottom: '0.8rem',
          }}
        >
          <span style={{ fontSize: '1.3rem' }}>
            {notification.type === 'comment' ? '💬' : '❤️'}
          </span>
          <div style={{ flex: 1 }}>
            <div style={{ color: '#e2e8f0', lineHeight: 1.5 }}>
              <strong style={{ color: '#f97316' }}>{notification.actor?.username}</strong>{' '}
              {notificationText(notification)}
            </div>
            <div style={{ display: 'flex', gap: '1rem', marginTop: '0.35rem', fontSize: '0.85rem' }}>
              <Link to={`/post/${notification.post}`} className="read-more">
                Открыть пост
              </Link>
              <span style={{ color: '#94a3b8' }}>
                {new Date(notification.created_at).toLocaleString('ru-RU', {
                  dateStyle: 'short',
                  timeStyle: 'short',
                })}
              </span>
            </div>
          </div>
        </div>
      ))}

      {nextPageUrl && (
        <button
          onClick={loadMore}
          className="read-more"
          style={{ marginTop: '0.5rem', cursor: 'pointer', border: 'none' }}
        >
          Показать ещё
        </button>
      )}
    </div>
  );
}
