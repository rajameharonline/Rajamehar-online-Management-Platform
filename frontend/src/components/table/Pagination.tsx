import Button from '../ui/Button';

interface Props {
  page: number;
  pageSize: number;
  count: number;
  onChange: (page: number) => void;
}

export default function Pagination({ page, pageSize, count, onChange }: Props) {
  const totalPages = Math.max(1, Math.ceil(count / pageSize));
  if (totalPages <= 1) return null;
  return (
    <div className="mt-3 flex items-center justify-between text-sm text-navy/60">
      <span>{`মোট ${count.toLocaleString('bn-BD')} টি, পাতা ${page} / ${totalPages}`}</span>
      <div className="flex gap-2">
        <Button variant="secondary" disabled={page <= 1} onClick={() => onChange(page - 1)}>
          পূর্ববর্তী
        </Button>
        <Button variant="secondary" disabled={page >= totalPages} onClick={() => onChange(page + 1)}>
          পরবর্তী
        </Button>
      </div>
    </div>
  );
}
