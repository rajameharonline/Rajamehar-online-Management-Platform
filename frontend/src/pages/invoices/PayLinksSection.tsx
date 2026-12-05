import { useState } from 'react';

import { ApiError } from '../../api/client';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import { DateText } from '../../components/ui/format';
import PermissionGate from '../../components/ui/PermissionGate';
import StatusBadge from '../../components/ui/StatusBadge';
import { useToast } from '../../components/ui/Toast';
import { useCreatePayLink, usePayLinks, useRevokePayLink } from './usePayLinks';

/** Staff create a bKash self-pay link for the customer. The server keeps only a hash of the
 * token, so the full URL is shown exactly once, right after creation. */
export default function PayLinksSection({ invoiceId, payable }: { invoiceId: string; payable: boolean }) {
  const { data: links, isLoading, error } = usePayLinks(invoiceId);
  const create = useCreatePayLink(invoiceId);
  const revoke = useRevokePayLink(invoiceId);
  const toast = useToast();
  const [newUrl, setNewUrl] = useState('');

  const onCreate = () =>
    create.mutate(undefined, {
      onSuccess: (link) => {
        setNewUrl(link.url ?? '');
        toast('success', 'পেমেন্ট লিংক তৈরি হয়েছে');
      },
      onError: (err) =>
        toast('danger', err instanceof ApiError && err.status === 409 ? 'ইনভয়েসটি পরিশোধযোগ্য নয়' : 'লিংক তৈরি ব্যর্থ হয়েছে'),
    });

  const copy = () =>
    navigator.clipboard
      .writeText(newUrl)
      .then(() => toast('success', 'লিংক কপি হয়েছে'))
      .catch(() => toast('danger', 'কপি করা যায়নি, নিজে নির্বাচন করে কপি করুন'));

  return (
    <section className="mt-6">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-sm font-semibold text-navy">পেমেন্ট লিংক (bKash)</h2>
        {payable && (
          <PermissionGate roles={['admin', 'billing', 'support']}>
            <Button variant="secondary" isLoading={create.isPending} onClick={onCreate}>
              নতুন লিংক
            </Button>
          </PermissionGate>
        )}
      </div>
      {newUrl && (
        <div className="mb-3 rounded-lg border border-primary/30 bg-primary-200/20 p-3 text-sm">
          <div className="mb-1 text-xs text-navy/60">এই লিংকটি শুধু এখনই দেখানো হচ্ছে — গ্রাহককে পাঠিয়ে দিন।</div>
          <div className="flex flex-wrap items-center gap-2">
            <code data-testid="pay-link-url" className="break-all font-mono text-xs text-navy">
              {newUrl}
            </code>
            <Button variant="ghost" onClick={copy}>
              কপি
            </Button>
          </div>
        </div>
      )}
      <DataTable
        columns={[
          { key: 'created_at', label: 'তৈরি', priority: 1, cell: (r) => <DateText value={r.created_at} /> },
          { key: 'state', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.state} /> },
          { key: 'expires_at', label: 'মেয়াদ', priority: 2, cell: (r) => <DateText value={r.expires_at} /> },
          { key: 'created_by', label: 'তৈরি করেছেন', priority: 3 },
          {
            key: 'last_used_at',
            label: 'শেষ ব্যবহার',
            priority: 3,
            cell: (r) => (r.last_used_at ? <DateText value={r.last_used_at} /> : '—'),
          },
          {
            key: 'actions',
            label: '',
            priority: 1,
            cell: (r) =>
              r.state === 'active' ? (
                <PermissionGate roles={['admin', 'billing']}>
                  <Button
                    variant="ghost"
                    isLoading={revoke.isPending && revoke.variables === r.id}
                    onClick={() =>
                      revoke.mutate(r.id, {
                        onSuccess: () => toast('success', 'লিংক বাতিল হয়েছে'),
                        onError: () => toast('danger', 'বাতিল ব্যর্থ হয়েছে'),
                      })
                    }
                  >
                    বাতিল করুন
                  </Button>
                </PermissionGate>
              ) : null,
          },
        ]}
        rows={links ?? []}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো পেমেন্ট লিংক নেই"
      />
    </section>
  );
}
