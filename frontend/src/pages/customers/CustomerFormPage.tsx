/** Form template: PageHeader + FormField group + save/cancel bar (PRD §12.4). */
import PageHeader from '../../components/layout/PageHeader';
import CustomerForm from './CustomerForm';

export default function CustomerFormPage() {
  return (
    <div>
      <PageHeader title="নতুন গ্রাহক" breadcrumbs={['গ্রাহক']} />
      <CustomerForm />
    </div>
  );
}
