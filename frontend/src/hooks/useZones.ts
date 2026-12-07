import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../api/client';
import type { Zone, ZoneType } from '../types/admin';

export const ZONE_TYPE_LABEL: Record<ZoneType, string> = { branch: 'ব্রাঞ্চ', pop: 'POP', area: 'এলাকা' };

export interface ZoneNode extends Zone {
  depth: number;
  path: string;
}

/** Depth-first order with the full path ("ঢাকা › মিরপুর POP"), for tables and pickers. */
export function flattenZones(zones: Zone[]): ZoneNode[] {
  const byParent = new Map<number | null, Zone[]>();
  zones.forEach((z) => byParent.set(z.parent, [...(byParent.get(z.parent) ?? []), z]));
  const out: ZoneNode[] = [];
  const walk = (parent: number | null, depth: number, prefix: string) => {
    (byParent.get(parent) ?? [])
      .sort((a, b) => a.name.localeCompare(b.name))
      .forEach((z) => {
        const path = prefix ? `${prefix} › ${z.name}` : z.name;
        out.push({ ...z, depth, path });
        walk(z.id, depth + 1, path);
      });
  };
  walk(null, 0, '');
  return out;
}

export function useZones() {
  const query = useQuery({ queryKey: ['zones'], queryFn: () => api<Zone[]>('/customers/zones/') });
  return { ...query, nodes: flattenZones(query.data ?? []) };
}

export interface ZoneInput {
  name: string;
  type: ZoneType;
  parent: number | null;
}

export function useSaveZone() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: ZoneInput & { id?: number }) =>
      api<Zone>(id ? `/customers/zones/${id}/` : '/customers/zones/', { method: id ? 'PATCH' : 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['zones'] }),
  });
}

export function useDeleteZone() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api<void>(`/customers/zones/${id}/`, { method: 'DELETE' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['zones'] }),
  });
}
