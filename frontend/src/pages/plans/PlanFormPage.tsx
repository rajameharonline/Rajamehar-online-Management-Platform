import PageHeader from '../../components/layout/PageHeader';
import PlanForm from './PlanForm';

export default function PlanFormPage() {
  return (
    <div>
      <PageHeader title="নতুন প্ল্যান" breadcrumbs={['প্ল্যান']} />
      <PlanForm />
    </div>
  );
}
