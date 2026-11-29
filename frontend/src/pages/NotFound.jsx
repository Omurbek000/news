import { Link } from 'react-router-dom';

export default function NotFound() {
  return (
    <div className="container" style={{ textAlign: 'center', padding: '4rem 1rem' }}>
      <h1 style={{ fontSize: '4rem', marginBottom: '1rem' }}>404</h1>
      <p style={{ marginBottom: '1.5rem' }}>Страница не найдена</p>
      <Link to="/" className="read-more">← На главную</Link>
    </div>
  );
}
