import { useState } from 'react';
import { Link } from 'react-router-dom';

import { ApiError } from '../../api/client';
import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import type { Column } from '../../components/table/types';
import Button from '../../components/ui/Button';
import { ConfirmDialog } from '../../components/ui/Dialog';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import { Money } from '../../components/ui/format';
import { useToast } from '../../components/ui/Toast';
import { type ZoneNode, ZONE_TYPE_LABEL, useDeleteZone, useZones } from '../../hooks/useZones';
import type { Zone } from '../../types/admin';
import ZoneDialog from './ZoneDialog';

/** Branch → POP → area tree; every count includes the zones under it. */
export default function ZonesPage() {
  const { nodes, isLoading, error } = useZones();
  const remove = useDeleteZone();
  const toast = useToast();
  const [editing, setEditing] = useState<Zone | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [toDelete, setToDelete] = useState<ZoneNode | null>(null);

  const openDialog = (zone: Zone | null) => {
    setEditing(zone);
    setDialogOpen(true);
  };

  const confirmDelete = async () => {
    if (!toDelete) return;
    try {
      await remove.mutateAsync(toDelete.id);
      toast('success', 'জোন মুছে ফেলা হয়েছে');
    } catch (err) {
      toast(
        'danger',
        err instanceof ApiError && err.status === 409 ? 'জোনে গ্রাহক, ডিভাইস বা সাব-জোন আছে' : 'মোছা যায়নি',
      );
    }
    setToDelete(null);
  };

  const columns: Column<ZoneNode>[] = [
    {
      key: 'name',
      label: 'নাম',
      priority: 1,
      cell: (z) => (
        <span style={{ paddingLeft: `${z.depth * 1.25}rem` }} className="inline-flex items-center gap-1.5">
          {z.depth > 0 && <span className="text-navy/30">└</span>}
          <Link to={`/customers?zone=${z.id}`} className="font-medium text-primary hover:underline">
            {z.name}
          </Link>
        </span>
      ),
    },
    { key: 'type', label: 'ধরন', priority: 1, cell: (z) => ZONE_TYPE_LABEL[z.type] },
    { key: 'customers', label: 'গ্রাহক', priority: 2, align: 'right', cell: (z) => z.stats?.customers ?? '—' },
    {
      key: 'active',
      label: 'সক্রিয় সংযোগ',
      priority: 3,
      align: 'right',
      cell: (z) => z.stats?.active_connections ?? '—',
    },
    { key: 'devices', label: 'ডিভাইস', priority: 3, align: 'right', cell: (z) => z.stats?.devices ?? '—' },
    {
      key: 'dues',
      label: 'বকেয়া',
      priority: 2,
      align: 'right',
      cell: (z) => (z.stats ? <Money value={z.stats.dues} /> : '—'),
    },
    {
      key: 'actions',
      label: '',
      priority: 2,
      cell: (z) => (
        <PermissionGate roles={['admin']}>
          <div className="flex justify-end gap-1">
            <Button variant="ghost" onClick={() => openDialog(z)}>
              সম্পাদনা
            </Button>
            <Button variant="ghost" onClick={() => setToDelete(z)}>
              মুছুন
            </Button>
          </div>
        </PermissionGate>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="জোন / POP"
        actions={
          <PermissionGate roles={['admin']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => openDialog(null)}>
              নতুন জোন
            </Button>
          </PermissionGate>
        }
      />
      <DataTable
        columns={columns}
        rows={nodes}
        isLoading={isLoading}
        error={error as Error | null}
        rowKey={(z) => String(z.id)}
        emptyMessage="কোনো জোন নেই — প্রথমে একটি ব্রাঞ্চ যুক্ত করুন"
      />
      <ZoneDialog open={dialogOpen} zone={editing} onClose={() => setDialogOpen(false)} />
      <ConfirmDialog
        title="জোন মুছবেন?"
        open={toDelete !== null}
        danger
        isLoading={remove.isPending}
        onConfirm={confirmDelete}
        onClose={() => setToDelete(null)}
      >
        {toDelete?.path} মুছে ফেলা হবে। শুধু খালি জোন (গ্রাহক, ডিভাইস বা সাব-জোন নেই) মোছা যায়।
      </ConfirmDialog>
    </div>
  );
}
