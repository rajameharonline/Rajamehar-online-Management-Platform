import { Link } from 'react-router-dom';

import { DateText, Money } from '../../../components/ui/format';
import { ErrorState, Skeleton } from '../../../components/ui/States';
import ConnectionContextCard from './ConnectionContextCard';
import { useTicketContext } from './useTicketContext';

/** Customer, live connection/device state and dues next to the ticket (PRD §4.3 P0). */
export default function TicketContextPanel({ ticketId }: { ticketId: string }) {
  const { data, isLoading, error } = useTicketContext(ticketId);
  if (isLoading) return <Skeleton rows={3} />;
  if (error || !data) return <ErrorState message="গ্রাহক ও সংযোগের তথ্য লোড করা যায়নি" />;
  if (!data.customer) return null; // outage master ticket: no single customer

  const { customer, dues } = data;
  const owes = dues !== null && Number(dues.balance) > 0;
  return (
    <section className="mb-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <div>
          <Link to={`/customers/${customer.id}`} className="font-semibold text-primary hover:underline">
            {customer.name}
          </Link>
          <span className="ml-2 text-navy/50">{customer.customer_code}</span>
          <div className="text-navy/70">
            <a href={`tel:${customer.phone}`} className="hover:underline">
              {customer.phone}
            </a>
            {customer.address && ` · ${customer.address}`}
          </div>
        </div>
        {dues && (
          <div className={owes ? 'text-danger' : 'text-navy/70'}>
            বকেয়া <Money value={dues.balance} />
            {dues.open_invoices > 0 && (
              <span className="ml-1 text-xs">
                ({dues.open_invoices}টি বিল, সবচেয়ে পুরনো <DateText value={dues.oldest_due_date} />)
              </span>
            )}
          </div>
        )}
      </div>
      {data.connections.length === 0 ? (
        <p className="text-sm text-navy/50">কোনো সক্রিয় সংযোগ নেই</p>
      ) : (
        <div className="grid gap-3 lg:grid-cols-2">
          {data.connections.map((c) => (
            <ConnectionContextCard key={c.id} c={c} />
          ))}
        </div>
      )}
    </section>
  );
}
