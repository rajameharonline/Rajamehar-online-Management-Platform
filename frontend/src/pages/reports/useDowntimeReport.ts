import { useQuery } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { DowntimeReport } from '../../types';

export function useDowntimeReport(start: string, end: string) {
  return useQuery({
    queryKey: ['downtime-report', start, end],
    queryFn: () => api<DowntimeReport>(`/monitoring/reports/downtime/?start=${start}&end=${end}`),
    enabled: !!start && !!end && start <= end,
  });
}

/** "1 ঘ 30 মি" style duration from minutes. */
export function formatMinutes(min: number): string {
  const total = Math.round(min);
  const h = Math.floor(total / 60);
  const m = total % 60;
  const n = (x: number) => x.toLocaleString('bn-BD');
  return h ? `${n(h)} ঘ ${n(m)} মি` : `${n(m)} মি`;
}

/** CSV of the per-connection rows, built in the browser (UTF-8 BOM so Excel shows Bengali). */
export function connectionsCsv(r: DowntimeReport): string {
  const head = 'pppoe_username,customer,incidents,downtime_minutes,availability_pct';
  const esc = (v: string) => `"${v.replace(/"/g, '""')}"`;
  const rows = r.connections.map((c) =>
    [esc(c.pppoe_username ?? ''), esc(c.customer_name), c.incidents, c.downtime_minutes, c.availability_pct].join(','),
  );
  return '﻿' + [head, ...rows].join('\n');
}
