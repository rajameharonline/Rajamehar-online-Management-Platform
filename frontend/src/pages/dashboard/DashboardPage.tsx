// Dashboard page: composes small components only (PRD §11.1).
import { t } from '../../i18n';

export default function DashboardPage() {
  return <h1 className="p-6 text-2xl font-bold text-brand">{t('app.title')}</h1>;
}
