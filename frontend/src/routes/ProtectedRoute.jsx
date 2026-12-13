import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute({ role }) {
  const { user, loading } = useAuth();
  if (loading) return <p role="status">Restoring your session...</p>;
  if (!user) return <Navigate to="/login" replace />;
  const allowed = !role || (Array.isArray(role) ? role.includes(user.role) : user.role === role);
  return allowed ? <Outlet /> : <Navigate to="/overview" replace />;
}
