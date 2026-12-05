import { Link } from 'react-router-dom';

import Button from '../../../components/ui/Button';
import { DateTimeText } from '../../../components/ui/format';
import { useToast } from '../../../components/ui/Toast';
import { useDueFollowUps, useFollowUpDone } from './useTimeline';

/** My follow-ups due by the end of today (dashboard). Hidden when there are none. */
export default function FollowUpsWidget() {
  const { data } = useDueFollowUps();
  const done = useFollowUpDone();
  const toast = useToast();
  if (!data || data.results.length === 0) return null;
  return (
    <div className="mt-6 rounded-lg border border-navy/10 bg-white p-4">
      <h2 className="mb-2 text-sm font-semibold text-navy">আজকের ফলো-আপ ({data.count.toLocaleString('bn-BD')})</h2>
      <ul className="divide-y divide-navy/5">
        {data.results.map((c) => (
          <li key={c.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
            <div>
              <Link to={`/customers/${c.customer}`} className="font-medium text-primary hover:underline">
                {c.customer_name}
              </Link>{' '}
              <a href={`tel:${c.customer_phone}`} className="text-navy/70">
                {c.customer_phone}
              </a>
              <p className="text-navy/70">{c.summary}</p>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-navy/50">
                <DateTimeText value={c.follow_up_at} />
              </span>
              <Button
                variant="ghost"
                isLoading={done.isPending && done.variables === c.id}
                onClick={() => done.mutate(c.id, { onSuccess: () => toast('success', 'ফলো-আপ সম্পন্ন') })}
              >
                সম্পন্ন
              </Button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
