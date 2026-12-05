import { Link } from 'react-router-dom';

import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import PermissionGate from '../../components/ui/PermissionGate';
import { useToast } from '../../components/ui/Toast';
import { useOltPorts, usePollOlt } from './onus/useOnus';

/** PON ports of an OLT with online/total ONU counts, plus "poll now". */
export default function OltPortsSection({ deviceId }: { deviceId: string }) {
  const { data: ports, isLoading, error, refetch } = useOltPorts(deviceId, true);
  const poll = usePollOlt(deviceId);
  const toast = useToast();

  return (
    <section className="mt-6">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-navy">PON পোর্ট</h2>
        <div className="flex items-center gap-2">
          <Link to={`/network/onus?device=${deviceId}`} className="text-sm text-primary hover:underline">
            সব ONU দেখুন
          </Link>
          <PermissionGate roles={['admin', 'noc']}>
            <Button
              variant="secondary"
              isLoading={poll.isPending}
              onClick={() =>
                poll.mutate(undefined, {
                  onSuccess: () => {
                    toast('success', 'পোল শুরু হয়েছে, কিছুক্ষণ পর তথ্য হালনাগাদ হবে');
                    setTimeout(() => refetch(), 3000);
                  },
                  onError: () => toast('danger', 'পোল শুরু করা যায়নি'),
                })
              }
            >
              এখনই পোল করুন
            </Button>
          </PermissionGate>
        </div>
      </div>
      <DataTable
        columns={[
          { key: 'port_no', label: 'পোর্ট', priority: 1, cell: (r) => `PON${r.port_no}` },
          { key: 'online', label: 'অনলাইন', align: 'right', priority: 1, cell: (r) => `${r.online} / ${r.total}` },
          { key: 'max_onu', label: 'সর্বোচ্চ ONU', align: 'right', priority: 3 },
        ]}
        rows={ports ?? []}
        isLoading={isLoading}
        error={error as Error | null}
        rowKey={(r) => String(r.id)}
        emptyMessage="এখনো পোল হয়নি — SNMP ক্রেডেনশিয়াল সেট করে পোল করুন"
      />
    </section>
  );
}
