import { useMutation, useQueryClient } from '@tanstack/react-query';

import { api } from '../../../api/client';
import { useToast } from '../../../components/ui/Toast';
import ZoneSelect from '../../../components/ui/ZoneSelect';
import { useAuth } from '../../../hooks/useAuth';
import { useZones } from '../../../hooks/useZones';
import type { Customer, Role } from '../../../types';

const EDITORS: Role[] = ['admin', 'billing', 'support'];

/** Shows the zone path; office staff can move the customer to another zone in place (audited PATCH). */
export default function CustomerZoneField({ customer }: { customer: Customer }) {
  const { me } = useAuth();
  const { nodes } = useZones();
  const qc = useQueryClient();
  const toast = useToast();
  const save = useMutation({
    mutationFn: (zone: number | null) =>
      api<Customer>(`/customers/${customer.id}/`, { method: 'PATCH', body: { zone } }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['customer', customer.id] });
      qc.invalidateQueries({ queryKey: ['zones'] });
      toast('success', 'জোন পরিবর্তন হয়েছে');
    },
    onError: () => toast('danger', 'জোন পরিবর্তন করা যায়নি'),
  });
  const canEdit = !!me && (me.is_superuser || me.roles.some((r) => EDITORS.includes(r)));
  if (!canEdit) return <>{nodes.find((n) => n.id === customer.zone)?.path ?? '—'}</>;
  return (
    <div className="max-w-xs">
      <ZoneSelect value={customer.zone} onChange={(z) => save.mutate(z)} />
    </div>
  );
}
