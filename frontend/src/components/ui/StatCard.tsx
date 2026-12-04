interface Props {
  label: string;
  value: string;
  trend?: string;
}

export default function StatCard({ label, value, trend }: Props) {
  return (
    <div className="rounded-lg border border-navy/10 bg-white p-4">
      <div className="text-xs text-navy/50">{label}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums text-navy">{value}</div>
      {trend && <div className="mt-1 text-xs text-success-text">{trend}</div>}
    </div>
  );
}
