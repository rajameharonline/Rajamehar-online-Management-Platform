import { useState } from 'react';

import { downloadFile } from '../../../api/client';
import DataTable from '../../../components/table/DataTable';
import { ConfirmDialog } from '../../../components/ui/Dialog';
import FileSize from '../../../components/ui/FileSize';
import { DateText } from '../../../components/ui/format';
import PermissionGate from '../../../components/ui/PermissionGate';
import { useToast } from '../../../components/ui/Toast';
import { type CustomerDocument, KIND_LABEL, useDeleteDocument, useDocuments } from './useDocuments';
import UploadDocumentForm from './UploadDocumentForm';

/** NID scan, photo, agreement... Files are private: download goes through the audited API. */
export default function CustomerDocumentsTab({ customerId }: { customerId: string }) {
  const { data, isLoading, error } = useDocuments(customerId);
  const remove = useDeleteDocument(customerId);
  const toast = useToast();
  const [toDelete, setToDelete] = useState<CustomerDocument | null>(null);

  const download = (d: CustomerDocument) =>
    downloadFile(`/customers/documents/${d.id}/download/`, d.original_name).catch(() =>
      toast('danger', 'ডাউনলোড ব্যর্থ হয়েছে'),
    );

  return (
    <div className="space-y-4">
      <UploadDocumentForm customerId={customerId} />
      <DataTable
        columns={[
          {
            key: 'kind',
            label: 'ধরন',
            priority: 1,
            cell: (r) => KIND_LABEL[r.kind],
          },
          {
            key: 'original_name',
            label: 'ফাইল',
            priority: 1,
            cell: (r) => (
              <button type="button" onClick={() => download(r)} className="text-primary hover:underline">
                {r.original_name}
              </button>
            ),
          },
          {
            key: 'size',
            label: 'আকার',
            align: 'right',
            priority: 3,
            cell: (r) => <FileSize bytes={r.size} />,
          },
          {
            key: 'note',
            label: 'নোট',
            priority: 3,
            cell: (r) => r.note || '—',
          },
          {
            key: 'uploaded_by',
            label: 'আপলোড',
            priority: 2,
            cell: (r) => (
              <>
                {r.uploaded_by} · <DateText value={r.created_at} />
              </>
            ),
          },
          {
            key: 'id',
            label: '',
            priority: 3,
            cell: (r) => (
              <PermissionGate roles={['admin']}>
                <button type="button" onClick={() => setToDelete(r)} className="text-danger hover:underline">
                  মুছুন
                </button>
              </PermissionGate>
            ),
          },
        ]}
        rows={data?.results ?? []}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো ডকুমেন্ট নেই"
      />
      <ConfirmDialog
        title="ডকুমেন্ট মুছবেন?"
        open={toDelete !== null}
        danger
        isLoading={remove.isPending}
        onClose={() => setToDelete(null)}
        onConfirm={() => {
          if (toDelete)
            remove.mutate(toDelete.id, {
              onSuccess: () => toast('success', 'মুছে ফেলা হয়েছে'),
              onError: () => toast('danger', 'মুছা যায়নি'),
            });
          setToDelete(null);
        }}
      >
        <p className="text-sm text-navy/70">
          {toDelete?.original_name} তালিকা থেকে সরানো হবে (অডিটের জন্য ফাইলটি রাখা থাকবে)।
        </p>
      </ConfirmDialog>
    </div>
  );
}
