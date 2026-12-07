/** Detail template: PageHeader + summary card + Tabs (তথ্য/টাইমলাইন/বিল/সংযোগ/টিকেট/ডকুমেন্ট) (PRD §12.4). */
import { useState } from 'react';
import { useParams } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import Tabs from '../../components/ui/Tabs';
import { ErrorState, Skeleton } from '../../components/ui/States';
import CustomerSummaryCard from './CustomerSummaryCard';
import CustomerDocumentsTab from './documents/CustomerDocumentsTab';
import CustomerConnectionsTab from './tabs/CustomerConnectionsTab';
import CustomerInfoTab from './tabs/CustomerInfoTab';
import CustomerInvoicesTab from './tabs/CustomerInvoicesTab';
import CustomerTicketsTab from './tabs/CustomerTicketsTab';
import CustomerTimelineTab from './timeline/CustomerTimelineTab';
import { useCustomer } from './useCustomer';

const TABS = [
  { value: 'info', label: 'তথ্য' },
  { value: 'timeline', label: 'টাইমলাইন' },
  { value: 'invoices', label: 'বিল' },
  { value: 'connections', label: 'সংযোগ' },
  { value: 'tickets', label: 'টিকেট' },
  { value: 'documents', label: 'ডকুমেন্ট' },
];

export default function CustomerDetailPage() {
  const { id = '' } = useParams();
  const { data: customer, isLoading, error } = useCustomer(id);
  const [tab, setTab] = useState('info');

  if (isLoading) return <Skeleton rows={6} />;
  if (error || !customer) return <ErrorState message="গ্রাহক পাওয়া যায়নি" />;

  return (
    <div>
      <PageHeader title={customer.name} breadcrumbs={['গ্রাহক']} />
      <CustomerSummaryCard customer={customer} />
      <Tabs items={TABS} value={tab} onChange={setTab} />
      {tab === 'info' && <CustomerInfoTab customer={customer} />}
      {tab === 'timeline' && <CustomerTimelineTab customerId={customer.id} />}
      {tab === 'invoices' && <CustomerInvoicesTab customerId={customer.id} />}
      {tab === 'connections' && <CustomerConnectionsTab customerId={customer.id} />}
      {tab === 'tickets' && <CustomerTicketsTab customerId={customer.id} />}
      {tab === 'documents' && <CustomerDocumentsTab customerId={customer.id} />}
    </div>
  );
}
