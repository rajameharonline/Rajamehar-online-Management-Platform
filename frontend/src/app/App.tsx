/** Router: one route per page; RBAC guards live in the sidebar + PermissionGate. */
import { Route, Routes } from 'react-router-dom';

import AppLayout from '../components/layout/AppLayout';
import CashClosingPage from '../pages/accounting/CashClosingPage';
import ExpensesPage from '../pages/accounting/ExpensesPage';
import FinanceReportPage from '../pages/accounting/FinanceReportPage';
import RequireAuth from '../components/layout/RequireAuth';
import ConnectionDetailPage from '../pages/connections/ConnectionDetailPage';
import ConnectionFormPage from '../pages/connections/ConnectionFormPage';
import ConnectionsListPage from '../pages/connections/ConnectionsListPage';
import CustomerDetailPage from '../pages/customers/CustomerDetailPage';
import CustomerFormPage from '../pages/customers/CustomerFormPage';
import CustomersListPage from '../pages/customers/CustomersListPage';
import DashboardPage from '../pages/dashboard/DashboardPage';
import InvoiceDetailPage from '../pages/invoices/InvoiceDetailPage';
import InvoicesListPage from '../pages/invoices/InvoicesListPage';
import LeadDetailPage from '../pages/leads/LeadDetailPage';
import LeadFormPage from '../pages/leads/LeadFormPage';
import LeadsListPage from '../pages/leads/LeadsListPage';
import LoginPage from '../pages/login/LoginPage';
import AlertsListPage from '../pages/monitoring/AlertsListPage';
import IncidentDetailPage from '../pages/monitoring/IncidentDetailPage';
import IncidentsListPage from '../pages/monitoring/IncidentsListPage';
import MacMismatchListPage from '../pages/monitoring/MacMismatchListPage';
import CredentialsListPage from '../pages/network/CredentialsListPage';
import ZonesPage from '../pages/zones/ZonesPage';
import MessagesPage from '../pages/notifications/MessagesPage';
import DeviceDetailPage from '../pages/network/DeviceDetailPage';
import DeviceFormPage from '../pages/network/DeviceFormPage';
import DevicesListPage from '../pages/network/DevicesListPage';
import OnuDetailPage from '../pages/network/onus/OnuDetailPage';
import OnusListPage from '../pages/network/onus/OnusListPage';
import InvoicePrintPage from '../pages/print/InvoicePrintPage';
import ReceiptPrintPage from '../pages/print/ReceiptPrintPage';
import PaymentResultPage from '../pages/pay/PaymentResultPage';
import PublicPayPage from '../pages/pay/PublicPayPage';
import PaymentDetailPage from '../pages/payments/PaymentDetailPage';
import PaymentsListPage from '../pages/payments/PaymentsListPage';
import PlanDetailPage from '../pages/plans/PlanDetailPage';
import PlanFormPage from '../pages/plans/PlanFormPage';
import PlansListPage from '../pages/plans/PlansListPage';
import DowntimeReportPage from '../pages/reports/DowntimeReportPage';
import TopUsersPage from '../pages/reports/TopUsersPage';
import StaffListPage from '../pages/staff/StaffListPage';
import TicketDetailPage from '../pages/tickets/TicketDetailPage';
import TicketFormPage from '../pages/tickets/TicketFormPage';
import TicketsListPage from '../pages/tickets/TicketsListPage';
import WorkOrderDetailPage from '../pages/work-orders/WorkOrderDetailPage';
import WorkOrdersListPage from '../pages/work-orders/WorkOrdersListPage';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/pay/:token" element={<PublicPayPage />} />
      <Route path="/payment/result" element={<PaymentResultPage />} />
      <Route element={<RequireAuth />}>
        <Route path="/invoices/:id/print" element={<InvoicePrintPage />} />
        <Route path="/payments/:id/receipt" element={<ReceiptPrintPage />} />
        <Route element={<AppLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/customers" element={<CustomersListPage />} />
          <Route path="/customers/new" element={<CustomerFormPage />} />
          <Route path="/customers/:id" element={<CustomerDetailPage />} />
          <Route path="/connections" element={<ConnectionsListPage />} />
          <Route path="/connections/new" element={<ConnectionFormPage />} />
          <Route path="/connections/:id" element={<ConnectionDetailPage />} />
          <Route path="/invoices" element={<InvoicesListPage />} />
          <Route path="/invoices/:id" element={<InvoiceDetailPage />} />
          <Route path="/payments" element={<PaymentsListPage />} />
          <Route path="/payments/:id" element={<PaymentDetailPage />} />
          <Route path="/tickets" element={<TicketsListPage />} />
          <Route path="/tickets/new" element={<TicketFormPage />} />
          <Route path="/tickets/:id" element={<TicketDetailPage />} />
          <Route path="/accounting/expenses" element={<ExpensesPage />} />
          <Route path="/accounting/cash" element={<CashClosingPage />} />
          <Route path="/reports/usage" element={<TopUsersPage />} />
          <Route path="/reports/finance" element={<FinanceReportPage />} />
          <Route path="/work-orders" element={<WorkOrdersListPage />} />
          <Route path="/work-orders/:id" element={<WorkOrderDetailPage />} />
          <Route path="/leads" element={<LeadsListPage />} />
          <Route path="/leads/new" element={<LeadFormPage />} />
          <Route path="/leads/:id" element={<LeadDetailPage />} />
          <Route path="/plans" element={<PlansListPage />} />
          <Route path="/plans/new" element={<PlanFormPage />} />
          <Route path="/plans/:id" element={<PlanDetailPage />} />
          <Route path="/network/devices" element={<DevicesListPage />} />
          <Route path="/network/devices/new" element={<DeviceFormPage />} />
          <Route path="/network/devices/:id" element={<DeviceDetailPage />} />
          <Route path="/network/onus" element={<OnusListPage />} />
          <Route path="/network/onus/:id" element={<OnuDetailPage />} />
          <Route path="/network/credentials" element={<CredentialsListPage />} />
          <Route path="/zones" element={<ZonesPage />} />
          <Route path="/notifications" element={<MessagesPage />} />
          <Route path="/staff" element={<StaffListPage />} />
          <Route path="/monitoring/alerts" element={<AlertsListPage />} />
          <Route path="/monitoring/incidents" element={<IncidentsListPage />} />
          <Route path="/monitoring/incidents/:id" element={<IncidentDetailPage />} />
          <Route path="/reports/downtime" element={<DowntimeReportPage />} />
          <Route path="/monitoring/mac-mismatches" element={<MacMismatchListPage />} />
        </Route>
      </Route>
    </Routes>
  );
}
