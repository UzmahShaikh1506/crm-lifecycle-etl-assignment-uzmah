import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AppShell } from '../components/layout/AppShell';
import { OverviewPage } from '../features/overview/OverviewPage';
import { CustomersPage } from '../features/customers/CustomersPage';
import { LifecyclePage } from '../features/lifecycle/LifecyclePage';
import { PipelinePage } from '../features/pipeline/PipelinePage';
import { DataQualityPage } from '../features/data-quality/DataQualityPage';
import { RunHistoryPage } from '../features/run-history/RunHistoryPage';

export const App: React.FC = () => (
  <BrowserRouter>
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<OverviewPage />} />
        <Route path="customers" element={<CustomersPage />} />
        <Route path="lifecycle" element={<LifecyclePage />} />
        <Route path="pipeline" element={<PipelinePage />} />
        <Route path="data-quality" element={<DataQualityPage />} />
        <Route path="run-history" element={<RunHistoryPage />} />
      </Route>
    </Routes>
  </BrowserRouter>
);
