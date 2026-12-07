import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ShieldAlert } from 'lucide-react';

export const ProtectedRoute = ({ children, allowedRoles }) => {
  const { user, loading } = useAuth();

  // Wait for the initial session check before deciding (prevents the
  // flash-redirect to /login while /accounts/me/ is still validating).
  if (loading) {
    return (
      <div className="loading-state" role="status">
        <span className="spinner" />
        <span>Checking session&hellip;</span>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const isSuperuser = user.is_superuser === true;

  if (allowedRoles && !allowedRoles.includes(user.role) && !isSuperuser) {
    return (
      <div className="card" style={{ textAlign: 'center', margin: '2.5rem auto', maxWidth: '520px' }}>
        <span className="empty-icon" style={{ background: 'var(--cl-danger-soft)', color: 'var(--cl-danger)', margin: '0 auto 0.75rem' }}>
          <ShieldAlert size={24} />
        </span>
        <h3>Access Restricted</h3>
        <p className="muted mt-05">
          Your active role ({user.role}) is not authorized to view this page.
        </p>
      </div>
    );
  }

  return children;
};

export default ProtectedRoute;
