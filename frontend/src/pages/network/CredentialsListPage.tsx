import { useState } from 'react';

import PageHeader from '../../components/layout/PageHeader';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { ApiError } from '../../api/client';
import { FormField, Select, TextInput } from '../../components/ui/FormField';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import { DateText } from '../../components/ui/format';
import { useToast } from '../../components/ui/Toast';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { CredentialRef } from '../../types';
import { useCreateCredential } from './useDevice';

const KINDS: CredentialRef['kind'][] = ['api', 'ssh', 'snmp', 'radius'];

export default function CredentialsListPage() {
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<CredentialRef>(
    'credentials',
    '/network/credentials/',
  );
  const create = useCreateCredential();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ vault_key: '', kind: 'api' as CredentialRef['kind'] });
  const [formError, setFormError] = useState('');
  const toast = useToast();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    try {
      await create.mutateAsync(form);
      setOpen(false);
      setForm({ vault_key: '', kind: 'api' });
      toast('success', 'ক্রেডেনশিয়াল যুক্ত হয়েছে');
    } catch (err) {
      setFormError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
      toast('danger', 'ক্রেডেনশিয়াল যুক্ত করা যায়নি');
    }
  };

  return (
    <div>
      <PageHeader
        title="ক্রেডেনশিয়াল"
        actions={
          <PermissionGate roles={['admin']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => setOpen(true)}>
              নতুন ক্রেডেনশিয়াল
            </Button>
          </PermissionGate>
        }
      />
      <DataTable
        columns={[
          { key: 'vault_key', label: 'ভল্ট কী', priority: 1 },
          { key: 'kind', label: 'ধরন', priority: 1 },
          { key: 'updated_at', label: 'আপডেট হয়েছে', priority: 2, cell: (r) => <DateText value={r.updated_at} /> },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage="কোনো ক্রেডেনশিয়াল নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
      <Dialog title="নতুন ক্রেডেনশিয়াল" open={open} onClose={() => setOpen(false)}>
        <form onSubmit={submit} className="space-y-3">
          <FormField label="ভল্ট কী" required hint="letters, digits, underscore">
            <TextInput
              value={form.vault_key}
              onChange={(e) => setForm((f) => ({ ...f, vault_key: e.target.value }))}
              required
            />
          </FormField>
          <FormField label="ধরন" required>
            <Select value={form.kind} onChange={(e) => setForm((f) => ({ ...f, kind: e.target.value as CredentialRef['kind'] }))}>
              {KINDS.map((k) => (
                <option key={k} value={k}>
                  {k}
                </option>
              ))}
            </Select>
          </FormField>
          {formError && <p className="text-xs text-danger">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" type="button" onClick={() => setOpen(false)}>
              বাতিল
            </Button>
            <Button type="submit" isLoading={create.isPending}>
              সেভ করুন
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
