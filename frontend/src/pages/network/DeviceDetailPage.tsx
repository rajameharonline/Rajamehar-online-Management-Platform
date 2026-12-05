import { useParams } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import { ErrorState, Skeleton } from '../../components/ui/States';
import { DateText } from '../../components/ui/format';
import StatusBadge from '../../components/ui/StatusBadge';
import OltPortsSection from './OltPortsSection';
import { useDevice } from './useDevice';

export default function DeviceDetailPage() {
  const { id = '' } = useParams();
  const { data: device, isLoading, error } = useDevice(id);

  if (isLoading) return <Skeleton rows={5} />;
  if (error || !device) return <ErrorState message="ডিভাইস পাওয়া যায়নি" />;

  return (
    <div>
      <PageHeader title={device.name} breadcrumbs={['নেটওয়ার্ক ডিভাইস']} />
      <div className="flex flex-wrap gap-6 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <div>
          <div className="text-xs text-navy/50">ধরন</div>
          <div className="font-medium">{device.type}</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">IP</div>
          <div className="font-medium">{device.mgmt_ip}</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">ভেন্ডর/মডেল</div>
          <div className="font-medium">{device.vendor || '—'} {device.model}</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">অবস্থা</div>
          <StatusBadge status={device.is_active ? 'active' : 'suspended'} />
        </div>
        <div>
          <div className="text-xs text-navy/50">হেলথ</div>
          <StatusBadge status={device.health_status} />
          {device.health_latency_ms !== null && (
            <span className="ml-2 text-xs tabular-nums text-navy/50">{device.health_latency_ms} ms</span>
          )}
        </div>
        <div>
          <div className="text-xs text-navy/50">শেষ চেক</div>
          <DateText value={device.health_checked_at} />
        </div>
        {device.type === 'olt' && (
          <div>
            <div className="text-xs text-navy/50">পোলিং</div>
            <div className="font-medium">{device.polling_method || '—'}</div>
          </div>
        )}
      </div>
      {device.type === 'olt' && <OltPortsSection deviceId={device.id} />}
    </div>
  );
}
