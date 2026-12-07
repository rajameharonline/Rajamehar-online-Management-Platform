/** Detail-style page without tabs: summary + action bar + timeline. */
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import Button from '../../components/ui/Button';
import { FormField, Select, TextInput } from '../../components/ui/FormField';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import { useToast } from '../../components/ui/Toast';
import WorkOrdersSection from '../work-orders/WorkOrdersSection';
import AttachmentsSection from './attachments/AttachmentsSection';
import TicketContextPanel from './context/TicketContextPanel';
import TicketTimeline from './TicketTimeline';
import { useAddComment, useChangeStatus, useTicket } from './useTicket';

const STATUS_OPTIONS = ['open', 'in_progress', 'escalated', 'resolved', 'closed'] as const;

export default function TicketDetailPage() {
  const { id = '' } = useParams();
  const { data: ticket, isLoading, error } = useTicket(id);
  const addComment = useAddComment(id);
  const changeStatus = useChangeStatus(id);
  const [comment, setComment] = useState('');
  const toast = useToast();

  if (isLoading) return <Skeleton rows={6} />;
  if (error || !ticket) return <ErrorState message="টিকেট পাওয়া যায়নি" />;

  const submitComment = (e: React.FormEvent) => {
    e.preventDefault();
    if (!comment.trim()) return;
    addComment.mutate(comment, {
      onSuccess: () => setComment(''),
      onError: () => toast('danger', 'নোট যুক্ত করা যায়নি'),
    });
  };

  return (
    <div>
      <PageHeader
        title={ticket.ticket_no}
        breadcrumbs={['টিকেট']}
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge status={ticket.priority} />
            <Select
              value={ticket.status}
              disabled={['resolved', 'closed'].includes(ticket.status)}
              onChange={(e) =>
                changeStatus.mutate(e.target.value as (typeof STATUS_OPTIONS)[number], {
                  onSuccess: () => toast('success', 'অবস্থা আপডেট হয়েছে'),
                  onError: () => toast('danger', 'অবস্থা পরিবর্তন ব্যর্থ হয়েছে'),
                })
              }
            >
              {STATUS_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </Select>
          </div>
        }
      />
      {ticket.incident !== null && (
        <div className="mb-4 rounded-lg border border-danger/20 bg-danger/5 p-3 text-sm text-navy">
          স্বয়ংক্রিয় আউটেজ মাস্টার টিকেট —{' '}
          <Link to={`/monitoring/incidents/${ticket.incident}`} className="text-primary hover:underline">
            প্রভাবিত সংযোগের তালিকা দেখুন
          </Link>
        </div>
      )}
      <TicketContextPanel ticketId={ticket.id} />
      <form onSubmit={submitComment} className="mb-4 flex items-end gap-2">
        <FormField label="নোট যুক্ত করুন">
          <TextInput value={comment} onChange={(e) => setComment(e.target.value)} className="w-80" />
        </FormField>
        <Button type="submit" isLoading={addComment.isPending}>
          যুক্ত করুন
        </Button>
      </form>
      <TicketTimeline events={ticket.events} />
      <AttachmentsSection ticketId={ticket.id} />
      <WorkOrdersSection ticketId={ticket.id} defaultKind="repair" />
    </div>
  );
}
