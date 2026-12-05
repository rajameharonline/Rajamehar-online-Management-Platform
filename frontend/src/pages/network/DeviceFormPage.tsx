import PageHeader from '../../components/layout/PageHeader';
import DeviceForm from './DeviceForm';

export default function DeviceFormPage() {
  return (
    <div>
      <PageHeader title="নতুন ডিভাইস" breadcrumbs={['নেটওয়ার্ক ডিভাইস']} />
      <DeviceForm />
    </div>
  );
}
