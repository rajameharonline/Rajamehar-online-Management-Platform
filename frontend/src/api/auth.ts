import type { Me } from '../types';
import { api, clearTokens, setTokens } from './client';

export async function login(username: string, password: string): Promise<void> {
  const data = await api<{ access: string; refresh: string }>('/auth/token/', {
    method: 'POST',
    body: { username, password },
  });
  setTokens(data.access, data.refresh);
}

export function logout(): void {
  clearTokens();
}

export function fetchMe(): Promise<Me> {
  return api<Me>('/accounts/me/');
}
