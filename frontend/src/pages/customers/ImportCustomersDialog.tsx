import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { api, ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { useToast } from '../../components/ui/Toast';

interface ImportResult {
  total: number;
  valid: number;
  created: number;
  errors: { row: number; field: string; message: string }[];
}

const FILE_ERRORS: Record<string, string> = {
  not_utf8: 'ফাইলটি UTF-8 CSV নয় — Excel থেকে "CSV UTF-8" হিসেবে সেভ করুন',
  file_too_large: 'ফাইল ২ MB-এর বেশি',
  too_many_rows: 'একবারে সর্বোচ্চ ৫০০০ সারি',
};

function upload(file: File, commit: boolean) {
  const form = new FormData();
  form.append('file', file);
  form.append('commit', commit ? 'true' : 'false');
  return api<ImportResult>('/customers/import/', { method: 'POST', body: form });
}

/** Two steps: check the file (nothing saved), then import — all rows or none. */
export default function ImportCustomersDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [fileError, setFileError] = useState('');
  const toast = useToast();
  const qc = useQueryClient();
  const run = useMutation({ mutationFn: ({ f, commit }: { f: File; commit: boolean }) => upload(f, commit) });

  const close = () => {
    setFile(null);
    setResult(null);
    setFileError('');
    onClose();
  };
  const submit = (commit: boolean) => {
    if (!file) return;
    setFileError('');
    run.mutate(
      { f: file, commit },
      {
        onSuccess: (r) => {
          setResult(r);
          if (r.created) {
            toast('success', `${r.created} জন গ্রাহক যুক্ত হয়েছে`);
            qc.invalidateQueries({ queryKey: ['customers'] });
            close();
          }
        },
        onError: (e) => {
          const code = e instanceof ApiError ? e.message : '';
          setFileError(FILE_ERRORS[code] ?? (code.startsWith('missing_columns') ? `কলাম নেই: ${code.split(':')[1]}` : 'ফাইল পড়া যায়নি'));
        },
      },
    );
  };
  const ready = result !== null && result.errors.length === 0 && result.valid > 0;

  return (
    <Dialog open={open} onClose={close} title="CSV থেকে গ্রাহক ইমপোর্ট">
      <div className="space-y-3 text-sm">
        <p className="text-navy/70">
          কলাম: <code>customer_code, name, phone</code> (আবশ্যক), <code>email, address, zone, joined_at</code> (ঐচ্ছিক,
          তারিখ YYYY-MM-DD)। শুধু নতুন গ্রাহক যুক্ত হয়; একটি সারিতেও ভুল থাকলে কিছুই সেভ হবে না।
        </p>
        <input
          type="file"
          accept=".csv,text/csv"
          aria-label="CSV ফাইল"
          onChange={(e) => {
            setFile(e.target.files?.[0] ?? null);
            setResult(null);
            setFileError('');
          }}
        />
        {fileError && <p className="text-danger">{fileError}</p>}
        {result && (
          <div className="rounded-md border border-navy/10 p-3">
            <div>
              মোট সারি {result.total} · সঠিক {result.valid} · ভুল {result.errors.length}
            </div>
            {result.errors.length > 0 && (
              <ul className="mt-2 max-h-48 space-y-1 overflow-y-auto text-xs text-danger">
                {result.errors.map((e, i) => (
                  <li key={i}>
                    সারি {e.row} · {e.field}: {e.message}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
        <div className="flex justify-end gap-2">
          <Button variant="secondary" disabled={!file} isLoading={run.isPending && !ready} onClick={() => submit(false)}>
            যাচাই করুন
          </Button>
          <Button disabled={!ready} isLoading={run.isPending && ready} onClick={() => submit(true)}>
            ইমপোর্ট করুন
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
