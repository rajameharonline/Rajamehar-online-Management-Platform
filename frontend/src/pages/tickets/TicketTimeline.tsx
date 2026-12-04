import type { TicketEvent } from '../../types';

const TYPE_LABEL: Record<TicketEvent['event_type'], string> = {
  comment: 'নোট',
  status: 'অবস্থা',
  assign: 'অ্যাসাইন',
  call: 'কল',
};

export default function TicketTimeline({ events }: { events: TicketEvent[] }) {
  if (events.length === 0) return <p className="text-sm text-navy/50">কোনো ইভেন্ট নেই</p>;
  return (
    <ul className="space-y-3">
      {[...events].reverse().map((e) => (
        <li key={e.id} className="rounded-md border border-navy/10 bg-white p-3 text-sm">
          <div className="mb-1 flex justify-between text-xs text-navy/50">
            <span>{TYPE_LABEL[e.event_type]} · {e.actor ?? 'সিস্টেম'}</span>
            <span>{new Date(e.created_at).toLocaleString('bn-BD', { timeZone: 'Asia/Dhaka' })}</span>
          </div>
          <p>{e.body}</p>
        </li>
      ))}
    </ul>
  );
}
