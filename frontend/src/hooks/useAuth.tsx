/** Session state: who is logged in and their roles, for route guards and PermissionGate. */
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';

import { fetchMe, login as apiLogin, logout as apiLogout } from '../api/auth';
import { hasSession } from '../api/client';
import type { Me } from '../types';

interface AuthState {
  me: Me | null;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadMe = async () => {
    try {
      setMe(await fetchMe());
    } catch {
      apiLogout();
      setMe(null);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (hasSession()) {
      loadMe();
    } else {
      setIsLoading(false);
    }
  }, []);

  const login = async (username: string, password: string) => {
    await apiLogin(username, password);
    await loadMe();
  };

  const logout = () => {
    apiLogout();
    setMe(null);
  };

  return <AuthContext.Provider value={{ me, isLoading, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
