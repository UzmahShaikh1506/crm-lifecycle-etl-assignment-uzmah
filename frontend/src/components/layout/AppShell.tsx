import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';

const NAV_ITEMS = [
  { path: '/', label: 'Overview' },
  { path: '/customers', label: 'Customers' },
  { path: '/lifecycle', label: 'Customer Lifecycle' },
  { path: '/pipeline', label: 'ETL Pipeline' },
  { path: '/data-quality', label: 'Data Quality' },
  { path: '/run-history', label: 'Run History' },
];

const headerStyle: React.CSSProperties = {
  background: 'var(--background)',
  borderBottom: '1px solid var(--border)',
  position: 'sticky',
  top: 0,
  zIndex: 100,
};

const topBarStyle: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '12px 32px',
};

const logoStyle: React.CSSProperties = {
  fontSize: '18px',
  fontWeight: 600,
  color: 'var(--text-primary)',
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
};

const navStyle: React.CSSProperties = {
  display: 'flex',
  gap: '0',
  padding: '0 32px',
  background: 'var(--surface-warm)',
};

const linkBase: React.CSSProperties = {
  padding: '10px 16px',
  fontSize: '13px',
  fontWeight: 500,
  color: 'var(--text-secondary)',
  textDecoration: 'none',
  borderBottom: '2px solid transparent',
  transition: 'color 0.15s, border-color 0.15s',
};

const linkActive: React.CSSProperties = {
  ...linkBase,
  color: 'var(--brand-primary)',
  borderBottomColor: 'var(--brand-primary)',
};

const mainStyle: React.CSSProperties = {
  maxWidth: '1280px',
  margin: '0 auto',
  padding: 'var(--spacing-lg) var(--spacing-xl)',
};

export const AppShell: React.FC = () => (
  <div style={{ minHeight: '100vh', background: 'var(--surface-neutral)' }}>
    <header style={headerStyle}>
      <div style={topBarStyle}>
        <div style={logoStyle}>
          <span style={{ color: 'var(--brand-primary)', fontSize: '20px' }}>■</span>
          Furnishka CRM
        </div>
        <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
          CRM Lifecycle ETL
        </span>
      </div>
      <nav style={navStyle}>
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === '/'}
            style={({ isActive }) => (isActive ? linkActive : linkBase)}
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
    </header>
    <main style={mainStyle}>
      <Outlet />
    </main>
  </div>
);
