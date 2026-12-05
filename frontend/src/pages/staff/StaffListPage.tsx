import { useState } from 'react';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { ApiError } from '../../api/client';
import { FormField, TextInput } from '../../components/ui/FormField';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import StatusBadge from '../../components/ui/StatusBadge';
import { useToast } from '../../components/ui/Toast';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Role, Staff } from '../../types';
import EditStaffDialog from './EditStaffDialog';
import RoleCheckboxes from './RoleCheckboxes';
import { useCreateStaff } from './useStaff';

export default function StaffListPage() {
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<Staff>('staff', '/accounts/staff/');
  const create = useCreateStaff();
  const [editing, setEditing] = useState<Staff | null>(null);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ username: '', password: '', email: '' });
  const [roles, setRoles] = useState<Role[]>([]);
  const [formError, setFormError] = useState('');
  const toast = useToast();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    try {
      await create.mutateAsync({ ...form, roles });
      setOpen(false);
      setForm({ username: '', password: '', email: '' });
      setRoles([]);
      toast('success', 'স্টাফ যুক্ত হয়েছে');
    } catch (err) {
      setFormError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
      toast('danger', 'স্টাফ যুক্ত করা যায়নি');
    }
  };

  return (
    <div>
      <PageHeader
        title="স্টাফ"
        actions={
          <PermissionGate roles={['admin']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => setOpen(true)}>
              নতুন স্টাফ
            </Button>
          </PermissionGate>
        }
      />
      <DataTable
        columns={[
          {
            key: 'username',
            label: 'ইউজারনেম',
            priority: 1,
            cell: (r) => (
              <button type="button" className="text-primary hover:underline" onClick={() => setEditing(r)}>
                {r.username}
              </button>
            ),
          },
          { key: 'is_active', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.is_active ? 'active' : 'suspended'} /> },
          { key: 'roles', label: 'রোল', priority: 2, cell: (r) => r.roles.join(', ') || '—' },
          { key: 'email', label: 'ইমেইল', priority: 3 },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage="কোনো স্টাফ নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
      <Dialog title="নতুন স্টাফ" open={open} onClose={() => setOpen(false)}>
        <form onSubmit={submit} className="space-y-3">
          <FormField label="ইউজারনেম" required>
            <TextInput value={form.username} onChange={(e) => setForm((f) => ({ ...f, username: e.target.value }))} required />
          </FormField>
          <FormField label="ইমেইল">
            <TextInput
              type="email"
              value={form.email}
              onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
            />
          </FormField>
          <FormField label="পাসওয়ার্ড" required>
            <TextInput
              type="password"
              value={form.password}
              onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))}
              required
            />
          </FormField>
          <FormField label="রোল">
            <RoleCheckboxes value={roles} onChange={setRoles} />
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
      {editing && <EditStaffDialog staff={editing} onClose={() => setEditing(null)} />}
    </div>
  );
}
