/** Hides a button/section when the user lacks one of the allowed roles (PRD §12.3). */
import type { ReactNode } from 'react';

import { useAuth } from '../../hooks/useAuth';
import type { Role } from '../../types';

interface Props {
  roles: Role[];
  children: ReactNode;
  fallback?: ReactNode;
}

export default function PermissionGate({ roles, children, fallback = null }: Props) {
  const { me } = useAuth();
  if (!me) return <>{fallback}</>;
  const allowed = me.is_superuser || me.roles.some((r) => roles.includes(r));
  return <>{allowed ? children : fallback}</>;
}
