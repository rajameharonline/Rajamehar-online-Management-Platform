/** Shared value formatters: money, date, MAC — one format used everywhere (PRD §12.3). */
export function Money({ value }: { value: string | number }) {
  const n = Number(value);
  return <span className="tabular-nums">{`৳${n.toLocaleString('bn-BD', { minimumFractionDigits: 2 })}`}</span>;
}

export function DateText({ value }: { value: string | null }) {
  if (!value) return <span className="text-navy/50">—</span>;
  const d = new Date(value);
  return <span className="tabular-nums">{d.toLocaleDateString('bn-BD', { timeZone: 'Asia/Dhaka', year: 'numeric', month: 'short', day: 'numeric' })}</span>;
}

export function DateTimeText({ value }: { value: string | null }) {
  if (!value) return <span className="text-navy/50">—</span>;
  const opts = { timeZone: 'Asia/Dhaka', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' } as const;
  return <span className="tabular-nums">{new Date(value).toLocaleString('bn-BD', opts)}</span>;
}

/** "1.5 GB" (binary units). */
export function formatBytes(value: number): string {
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let n = value;
  let i = 0;
  while (n >= 1024 && i < units.length - 1) {
    n /= 1024;
    i += 1;
  }
  return `${n.toFixed(i ? 1 : 0)} ${units[i]}`;
}

export function BytesText({ value }: { value: number }) {
  return <span className="tabular-nums">{formatBytes(value)}</span>;
}

export function MacText({ value }: { value: string }) {
  return <span className="font-mono text-xs">{value}</span>;
}

/** Optical power in dBm; "—" when the OLT gave no reading. */
export function DbmText({ value }: { value: string | null }) {
  if (value === null) return <span className="text-navy/40">—</span>;
  return <span className="tabular-nums">{Number(value).toFixed(2)} dBm</span>;
}
