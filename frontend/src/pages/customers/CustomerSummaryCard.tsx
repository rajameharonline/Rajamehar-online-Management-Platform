import StatusBadge from '../../components/ui/StatusBadge';
import { DateText } from '../../components/ui/format';
import type { Customer } from '../../types';

export default function CustomerSummaryCard({ customer }: { customer: Customer }) {
  return (
    <div className="mb-4 flex flex-wrap items-center gap-6 rounded-lg border border-navy/10 bg-white p-4">
      <div>
        <div className="text-xs text-navy/50">কোড</div>
        <div className="font-medium">{customer.customer_code}</div>
      </div>
      <div>
        <div className="text-xs text-navy/50">ফোন</div>
        <div className="font-medium">{customer.phone}</div>
      </div>
      <div>
        <div className="text-xs text-navy/50">যোগদান</div>
        <div className="font-medium"><DateText value={customer.joined_at} /></div>
      </div>
      <div>
        <div className="text-xs text-navy/50">অবস্থা</div>
        <StatusBadge status={customer.status} />
      </div>
    </div>
  );
}
