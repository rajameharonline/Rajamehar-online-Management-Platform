import { useMutation, useQuery } from '@tanstack/react-query';

import { ApiError } from '../../api/client';
import type { PublicInvoice } from '../../types';

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';

/** Customer-facing calls: plain fetch, never the staff JWT (the token in the URL is the only key). */
async function publicFetch<T>(path: string, method: 'GET' | 'POST' = 'GET'): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, { method, headers: { 'Content-Type': 'application/json' } });
  const text = await res.text();
  const data = text ? JSON.parse(text) : undefined;
  if (!res.ok) throw new ApiError(res.status, data);
  return data as T;
}

export function usePublicInvoice(token: string) {
  return useQuery({
    queryKey: ['public-pay', token],
    queryFn: () => publicFetch<PublicInvoice>(`/payments/public/pay/${encodeURIComponent(token)}/`),
    retry: false,
  });
}

export function usePublicCheckout(token: string) {
  return useMutation({
    mutationFn: () =>
      publicFetch<{ bkash_url: string }>(`/payments/public/pay/${encodeURIComponent(token)}/bkash/`, 'POST'),
  });
}
