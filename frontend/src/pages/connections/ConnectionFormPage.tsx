import PageHeader from '../../components/layout/PageHeader';
import ConnectionForm from './ConnectionForm';

export default function ConnectionFormPage() {
  return (
    <div>
      <PageHeader title="নতুন সংযোগ" breadcrumbs={['সংযোগ']} />
      <ConnectionForm />
    </div>
  );
}
