import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { api } from '../../api/client';
import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import type { Column } from '../../components/table/types';
import Button from '../../components/ui/Button';
import { DateTimeText } from '../../components/ui/format';
import PermissionGate from '../../components/ui/PermissionGate';
import StatusBadge from '../../components/ui/StatusBadge';
import Tabs from '../../components/ui/Tabs';
import { useToast } from '../../components/ui/Toast';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { NotificationMessage } from '../../types/admin';

const TEMPLATE_LABEL: Record<string, string> = {
  invoice_issued: 'বিল তৈরি',
  payment_received: 'পেমেন্ট গৃহীত',
  due_reminder: 'বকেয়া রিমাইন্ডার',
  suspended: 'সংযোগ বন্ধ',
  alert_opened: 'স্টাফ অ্যালার্ট',
  alert_resolved: 'অ্যালার্ট সমাধান',
};

const FILTERS: Record<string, Record<string, string>> = {
  customer: { audience: 'customer' },
  failed: { status: 'failed' },
  all: {},
};

/** Every outgoing email/SMS. Failed rows (after automatic retries) can be retried by an admin. */
export default function MessagesPage() {
  const [tab, setTab] = useState('customer');
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<NotificationMessage>(
    'messages',
    '/notifications/messages/',
    FILTERS[tab],
  );
  const qc = useQueryClient();
  const toast = useToast();
  const retry = useMutation({
    mutationFn: (id: number) => api(`/notifications/messages/${id}/retry/`, { method: 'POST' }),
    onSuccess: () => {
      toast('success', 'আবার পাঠানো হচ্ছে');
      qc.invalidateQueries({ queryKey: ['messages'] });
    },
    onError: () => toast('danger', 'আবার পাঠানো যায়নি'),
  });

  const columns: Column<NotificationMessage>[] = [
    { key: 'created_at', label: 'সময়', priority: 1, cell: (m) => <DateTimeText value={m.created_at} /> },
    {
      key: 'customer',
      label: 'গ্রাহক',
      priority: 1,
      cell: (m) =>
        m.customer ? (
          <Link to={`/customers/${m.customer}`} className="text-primary hover:underline">
            {m.customer_name} <span className="text-navy/50">{m.customer_code}</span>
          </Link>
        ) : (
          <span className="text-navy/50">স্টাফ</span>
        ),
    },
    { key: 'template', label: 'ধরন', priority: 2, cell: (m) => TEMPLATE_LABEL[m.template_code] ?? m.template_code },
    { key: 'to', label: 'প্রাপক', priority: 3, cell: (m) => `${m.channel === 'sms' ? 'SMS' : 'ইমেইল'}: ${m.to_addr}` },
    { key: 'status', label: 'অবস্থা', priority: 1, cell: (m) => <StatusBadge status={m.status} /> },
    {
      key: 'error',
      label: 'ত্রুটি',
      priority: 3,
      cell: (m) => (m.error ? <span className="text-xs text-danger">{m.error}</span> : '—'),
    },
    {
      key: 'actions',
      label: '',
      priority: 2,
      cell: (m) =>
        m.status === 'failed' ? (
          <PermissionGate roles={['admin']}>
            <Button
              variant="ghost"
              isLoading={retry.isPending && retry.variables === m.id}
              onClick={() => retry.mutate(m.id)}
            >
              আবার পাঠান
            </Button>
          </PermissionGate>
        ) : null,
    },
  ];

  return (
    <div>
      <PageHeader title="নোটিফিকেশন লগ" />
      <Tabs
        items={[
          { value: 'customer', label: 'গ্রাহক' },
          { value: 'failed', label: 'ব্যর্থ' },
          { value: 'all', label: 'সব' },
        ]}
        value={tab}
        onChange={(v) => {
          setTab(v);
          setPage(1);
        }}
      />
      <DataTable
        columns={columns}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(m) => String(m.id)}
        emptyMessage="কোনো বার্তা নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
