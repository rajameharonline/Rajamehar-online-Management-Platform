/** Dashboard template: PageHeader + StatCard row (PRD §12.4). */
import PageHeader from '../../components/layout/PageHeader';
import StatCard from '../../components/ui/StatCard';
import { ErrorState, Skeleton } from '../../components/ui/States';
import { useDashboardStats } from './useDashboardStats';

export default function DashboardPage() {
  const { data, isLoading, error } = useDashboardStats();

  return (
    <div>
      <PageHeader title="ড্যাশবোর্ড" />
      {isLoading && <Skeleton rows={2} />}
      {error && <ErrorState message="সারাংশ আনতে সমস্যা হয়েছে" />}
      {data && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="সক্রিয় গ্রাহক" value={data.activeCustomers.toLocaleString('bn-BD')} />
          <StatCard label="অপরিশোধিত ইনভয়েস" value={data.openInvoices.toLocaleString('bn-BD')} />
          <StatCard label="খোলা টিকেট" value={data.openTickets.toLocaleString('bn-BD')} />
          <StatCard label="সক্রিয় সংযোগ" value={data.activeConnections.toLocaleString('bn-BD')} />
        </div>
      )}
    </div>
  );
}
