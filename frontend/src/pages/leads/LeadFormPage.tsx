import PageHeader from '../../components/layout/PageHeader';
import LeadForm from './LeadForm';

export default function LeadFormPage() {
  return (
    <div>
      <PageHeader title="নতুন লিড" breadcrumbs={['লিড']} />
      <LeadForm />
    </div>
  );
}
