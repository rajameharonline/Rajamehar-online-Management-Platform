/** Shared value formatters: money, date, MAC — one format used everywhere (PRD §12.3). */
export function Money({ value }: { value: string | number }) {
  const n = Number(value);
  return <span className="tabular-nums">{`৳${n.toLocaleString('bn-BD', { minimumFractionDigits: 2 })}`}</span>;
}

export function DateText({ value }: { value: string | null }) {
  if (!value) return <span className="text-text-muted">—</span>;
  const d = new Date(value);
  return <span className="tabular-nums">{d.toLocaleDateString('bn-BD', { timeZone: 'Asia/Dhaka', year: 'numeric', month: 'short', day: 'numeric' })}</span>;
}

export function MacText({ value }: { value: string }) {
  return <span className="font-mono text-xs">{value}</span>;
}
