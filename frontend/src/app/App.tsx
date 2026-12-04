// Router: one route per page; RBAC guards are added here.
import { Route, Routes } from 'react-router-dom';

import DashboardPage from '../pages/dashboard/DashboardPage';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<DashboardPage />} />
    </Routes>
  );
}
