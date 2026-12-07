import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { api, ApiError, downloadFile } from '../../../api/client';
import Button from '../../../components/ui/Button';
import FileSize from '../../../components/ui/FileSize';
import { DateTimeText } from '../../../components/ui/format';
import { EmptyState, ErrorState, Skeleton } from '../../../components/ui/States';
import { useToast } from '../../../components/ui/Toast';

interface Attachment {
  id: string;
  original_name: string;
  content_type: string;
  size: number;
  uploaded_by: string;
  created_at: string;
}

/** Ticket files (PRD §4.3). Uploading also adds a note to the ticket timeline. */
export default function AttachmentsSection({ ticketId }: { ticketId: string }) {
  const qc = useQueryClient();
  const toast = useToast();
  const [inputKey, setInputKey] = useState(0);
  const list = useQuery({
    queryKey: ['ticket-attachments', ticketId],
    queryFn: () => api<Attachment[]>(`/crm/tickets/${ticketId}/attachments/`),
  });
  const upload = useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append('file', file);
      return api<Attachment>(`/crm/tickets/${ticketId}/attachments/`, {
        method: 'POST',
        body: form,
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['ticket-attachments', ticketId] });
      qc.invalidateQueries({ queryKey: ['ticket', ticketId] });
      toast('success', 'ফাইল যুক্ত হয়েছে');
      setInputKey((k) => k + 1);
    },
    onError: (e) =>
      toast(
        'danger',
        e instanceof ApiError && e.status === 400
          ? 'শুধু JPG/PNG/WEBP ছবি বা PDF, সর্বোচ্চ ৫ MB'
          : 'আপলোড ব্যর্থ হয়েছে',
      ),
  });

  return (
    <section className="mt-6">
      <div className="mb-2 flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-navy">সংযুক্ত ফাইল</h2>
        <label className="cursor-pointer">
          <input
            key={inputKey}
            type="file"
            accept="image/jpeg,image/png,image/webp,application/pdf"
            className="sr-only"
            aria-label="ফাইল যুক্ত করুন"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) upload.mutate(f);
            }}
          />
          <Button type="button" variant="secondary" isLoading={upload.isPending} className="pointer-events-none">
            ফাইল যুক্ত করুন
          </Button>
        </label>
      </div>
      {list.isLoading && <Skeleton rows={2} />}
      {list.error && <ErrorState message="ফাইল লোড করা যায়নি" />}
      {list.data?.length === 0 && <EmptyState message="কোনো ফাইল নেই" />}
      <ul className="divide-y divide-navy/10 rounded-lg border border-navy/10 bg-white text-sm">
        {list.data?.map((a) => (
          <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
            <button
              type="button"
              className="text-primary hover:underline"
              onClick={() =>
                downloadFile(`/crm/attachments/${a.id}/download/`, a.original_name).catch(() =>
                  toast('danger', 'ডাউনলোড ব্যর্থ হয়েছে'),
                )
              }
            >
              {a.original_name}
            </button>
            <span className="text-xs text-navy/50">
              <FileSize bytes={a.size} /> · {a.uploaded_by} · <DateTimeText value={a.created_at} />
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
