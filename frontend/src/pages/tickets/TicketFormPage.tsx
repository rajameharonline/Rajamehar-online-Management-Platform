import PageHeader from '../../components/layout/PageHeader';
import TicketForm from './TicketForm';

export default function TicketFormPage() {
  return (
    <div>
      <PageHeader title="নতুন টিকেট" breadcrumbs={['টিকেট']} />
      <TicketForm />
    </div>
  );
}
