import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import CustomerPicker from '../../components/ui/CustomerPicker';
import Dialog from '../../components/ui/Dialog';
import { FormField, Select, Textarea, TextInput } from '../../components/ui/FormField';
import { useToast } from '../../components/ui/Toast';
import type { Customer } from '../../types';
import type { WorkOrderKind } from '../../types/crm';
import { KIND_LABEL, useCreateWorkOrder } from './useWorkOrders';

interface Props {
  open: boolean;
  onClose: () => void;
  ticketId?: string;
  leadId?: number;
  defaultKind?: WorkOrderKind;
}

/** New work order; from a ticket or lead the customer comes from there, else pick one. */
export default function CreateWorkOrderDialog({ open, onClose, ticketId, leadId, defaultKind = 'repair' }: Props) {
  const create = useCreateWorkOrder();
  const navigate = useNavigate();
  const toast = useToast();
  const [kind, setKind] = useState<WorkOrderKind>(defaultKind);
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [address, setAddress] = useState('');
  const [description, setDescription] = useState('');
  const [error, setError] = useState('');
  const needsCustomer = !ticketId && leadId === undefined;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      const wo = await create.mutateAsync({
        kind,
        ticket: ticketId,
        lead: leadId,
        customer: customer?.id,
        address,
        description,
      });
      toast('success', `${wo.wo_no} তৈরি হয়েছে`);
      onClose();
      navigate(`/work-orders/${wo.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
      toast('danger', 'ওয়ার্ক অর্ডার তৈরি করা যায়নি');
    }
  };

  return (
    <Dialog title="নতুন ওয়ার্ক অর্ডার" open={open} onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <FormField label="ধরন" required>
          <Select value={kind} onChange={(e) => setKind(e.target.value as WorkOrderKind)}>
            {(Object.keys(KIND_LABEL) as WorkOrderKind[]).map((k) => (
              <option key={k} value={k}>
                {KIND_LABEL[k]}
              </option>
            ))}
          </Select>
        </FormField>
        {needsCustomer && (
          <FormField label="গ্রাহক" required>
            <CustomerPicker value={customer} onChange={setCustomer} />
          </FormField>
        )}
        <FormField label="ঠিকানা" hint="খালি রাখলে গ্রাহকের ঠিকানা">
          <TextInput value={address} onChange={(e) => setAddress(e.target.value)} maxLength={255} />
        </FormField>
        <FormField label="কাজের বিবরণ">
          <Textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={3} />
        </FormField>
        {error && <p className="text-xs text-danger">{error}</p>}
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="ghost" type="button" onClick={onClose}>
            বাতিল
          </Button>
          <Button type="submit" isLoading={create.isPending} disabled={needsCustomer && !customer}>
            তৈরি করুন
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
