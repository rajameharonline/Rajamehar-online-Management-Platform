import { Navigate, Outlet } from 'react-router-dom';

import { useAuth } from '../../hooks/useAuth';

export default function RequireAuth() {
  const { me, isLoading } = useAuth();
  if (isLoading) return <div className="flex h-screen items-center justify-center text-navy/50">লোড হচ্ছে…</div>;
  if (!me) return <Navigate to="/login" replace />;
  return <Outlet />;
}
