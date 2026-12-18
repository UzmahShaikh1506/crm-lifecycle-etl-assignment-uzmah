import React from 'react';
import { api } from '../../services/api';
import { useApi } from '../../hooks/useApi';
import { PageHeader } from '../../components/ui/PageHeader';
import { MetricStrip } from '../../components/ui/MetricStrip';
import { LoadingState, ErrorState } from '../../components/ui/LoadingState';
import { StatusBadge, statusVariant } from '../../components/ui/StatusBadge';

const card: React.CSSProperties = {
  background: 'var(--background)',
  borderRadius: 'var(--radius-md)',
  border: '1px solid var(--border)',
  padding: 'var(--spacing-lg)',
  marginTop: 'var(--spacing-lg)',
};

const sectionTitle: React.CSSProperties = {
  fontSize: '16px',
  fontWeight: 600,
  marginBottom: 'var(--spacing-md)',
};

const barOuter: React.CSSProperties = {
  background: 'var(--lavender-light)',
  borderRadius: 'var(--radius-sm)',
  height: '24px',
  overflow: 'hidden',
  position: 'relative',
};

export const OverviewPage: React.FC = () => {
  const { data, loading, error, refetch } = useApi(() => api.overview(), []);

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} onRetry={refetch} />;
  if (!data) return null;

  const total = data.lifecycle_distribution.reduce((s, d) => s + d.count, 0);

  return (
    <div>
      <PageHeader title="Overview" subtitle="CRM pipeline operational summary" />

      <MetricStrip metrics={[
        { label: 'Total Customers', value: data.total_customers },
        { label: 'Valid Records', value: data.valid_records },
        { label: 'Rejected', value: data.rejected_records },
        { label: 'Activities', value: data.total_activities },
        { label: 'Latest Run', value: data.latest_run?.status || 'Never' },
      ]} />

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--spacing-lg)' }}>
        {/* Lifecycle Distribution */}
        <div style={card}>
          <h2 style={sectionTitle}>Lifecycle Distribution</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {data.lifecycle_distribution.map((s) => (
              <div key={s.lifecycle_stage}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', marginBottom: '3px' }}>
                  <span>{s.lifecycle_stage}</span>
                  <span style={{ fontWeight: 500, fontVariantNumeric: 'tabular-nums' }}>
                    {s.count} <span style={{ color: 'var(--text-secondary)' }}>({((s.count / total) * 100).toFixed(1)}%)</span>
                  </span>
                </div>
                <div style={barOuter}>
                  <div style={{
                    height: '100%',
                    width: `${(s.count / total) * 100}%`,
                    background: 'var(--brand-primary)',
                    borderRadius: 'var(--radius-sm)',
                    transition: 'width 0.3s',
                    opacity: 0.75,
                  }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Team Workload */}
        <div style={card}>
          <h2 style={sectionTitle}>Team Workload</h2>
          <table style={{ width: '100%' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--border)' }}>
                <th style={{ textAlign: 'left', padding: '8px 0', fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>Team</th>
                <th style={{ textAlign: 'left', padding: '8px 0', fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>Priority</th>
                <th style={{ textAlign: 'right', padding: '8px 0', fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>Leads</th>
              </tr>
            </thead>
            <tbody>
              {data.team_workload.map((t, i) => (
                <tr key={i} style={{ borderBottom: '1px solid var(--surface-neutral)' }}>
                  <td style={{ padding: '6px 0', fontSize: '13px' }}>{t.team}</td>
                  <td style={{ padding: '6px 0' }}>
                    <StatusBadge status={t.priority} variant={t.priority === 'High' ? 'error' : t.priority === 'Medium' ? 'warning' : 'neutral'} />
                  </td>
                  <td style={{ textAlign: 'right', padding: '6px 0', fontSize: '13px', fontVariantNumeric: 'tabular-nums' }}>
                    {t.count}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Runs */}
      {data.runs.length > 0 && (
        <div style={card}>
          <h2 style={sectionTitle}>Recent Pipeline Runs</h2>
          <table style={{ width: '100%' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--border)' }}>
                {['Run ID', 'Timestamp', 'Status', 'Duration', 'Clean Leads', 'Rejected'].map((h) => (
                  <th key={h} style={{ textAlign: 'left', padding: '8px 0', fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.runs.map((r) => (
                <tr key={r.run_id} style={{ borderBottom: '1px solid var(--surface-neutral)' }}>
                  <td style={{ padding: '6px 0', fontSize: '13px', fontWeight: 500 }}>{r.run_id}</td>
                  <td style={{ padding: '6px 0', fontSize: '13px' }}>{new Date(r.timestamp).toLocaleString()}</td>
                  <td style={{ padding: '6px 0' }}><StatusBadge status={r.status} variant={statusVariant(r.status)} /></td>
                  <td style={{ padding: '6px 0', fontSize: '13px', fontVariantNumeric: 'tabular-nums' }}>{r.duration_seconds}s</td>
                  <td style={{ padding: '6px 0', fontSize: '13px', fontVariantNumeric: 'tabular-nums' }}>{r.clean_leads ?? '—'}</td>
                  <td style={{ padding: '6px 0', fontSize: '13px', fontVariantNumeric: 'tabular-nums' }}>{r.quarantined ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
