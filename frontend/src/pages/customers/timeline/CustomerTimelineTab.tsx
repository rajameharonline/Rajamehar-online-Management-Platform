import { useState } from 'react';
import { Link } from 'react-router-dom';

import Button from '../../../components/ui/Button';
import { DateTimeText, Money } from '../../../components/ui/format';
import { EmptyState, ErrorState, Skeleton } from '../../../components/ui/States';
import type { TimelineItem } from '../../../types/crm';
import LogCallDialog from './LogCallDialog';
import { useTimeline } from './useTimeline';

const DOT: Record<TimelineItem['kind'], string> = {
  invoice: 'bg-primary',
  payment: 'bg-success',
  adjustment: 'bg-warning',
  ticket_open: 'bg-danger',
  ticket_close: 'bg-success',
  work_order: 'bg-accent',
  status: 'bg-navy',
  call: 'bg-primary-500',
  message: 'bg-muted',
};

/** PRD §4.3 P1 client timeline: bills, payments, tickets, work orders, calls, messages. */
export default function CustomerTimelineTab({ customerId }: { customerId: string }) {
  const q = useTimeline(customerId);
  const [calling, setCalling] = useState(false);
  const items = q.data?.pages.flat() ?? [];

  return (
    <div>
      <div className="mb-3 flex justify-end">
        <Button variant="secondary" onClick={() => setCalling(true)}>
          কল লগ করুন
        </Button>
      </div>
      {q.isLoading && <Skeleton rows={5} />}
      {q.error && <ErrorState message="টাইমলাইন আনা যায়নি" />}
      {q.data && items.length === 0 && <EmptyState message="এখনো কোনো ইতিহাস নেই" />}
      <ol className="relative ml-2 border-l border-navy/10">
        {items.map((i, n) => (
          <li key={`${i.kind}-${i.at}-${n}`} className="mb-4 ml-4">
            <span className={`absolute -left-1.5 mt-1.5 h-3 w-3 rounded-full ${DOT[i.kind]}`} />
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <p className="text-sm font-medium text-navy">
                {i.link ? (
                  <Link to={i.link} className="hover:underline">
                    {i.title}
                  </Link>
                ) : (
                  i.title
                )}
                {i.amount !== null && (
                  <span className="ml-2 font-normal">
                    <Money value={i.amount} />
                  </span>
                )}
              </p>
              <span className="text-xs text-navy/50">
                <DateTimeText value={i.at} />
              </span>
            </div>
            {i.detail && <p className="whitespace-pre-line text-sm text-navy/70">{i.detail}</p>}
          </li>
        ))}
      </ol>
      {q.hasNextPage && (
        <Button variant="ghost" isLoading={q.isFetchingNextPage} onClick={() => q.fetchNextPage()}>
          আরও দেখুন
        </Button>
      )}
      {calling && <LogCallDialog customerId={customerId} onClose={() => setCalling(false)} />}
    </div>
  );
}
