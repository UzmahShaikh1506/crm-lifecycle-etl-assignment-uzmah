import React, { useState } from 'react';
import { api } from '../../services/api';
import { useApi } from '../../hooks/useApi';
import { PageHeader } from '../../components/ui/PageHeader';
import { StatusBadge, priorityVariant } from '../../components/ui/StatusBadge';
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/LoadingState';

const card: React.CSSProperties = {
  background: 'var(--background)', borderRadius: 'var(--radius-md)',
  border: '1px solid var(--border)', overflow: 'hidden',
};

const stageRow: React.CSSProperties = {
  display: 'flex', alignItems: 'center', padding: '12px 16px',
  borderBottom: '1px solid var(--surface-neutral)', cursor: 'pointer',
  transition: 'background 0.1s',
};

const th: React.CSSProperties = {
  textAlign: 'left', padding: '8px 12px', fontSize: '12px',
  fontWeight: 500, color: 'var(--text-secondary)', background: 'var(--surface-neutral)',
  borderBottom: '1px solid var(--border)',
};

const td: React.CSSProperties = {
  padding: '6px 12px', fontSize: '13px', borderBottom: '1px solid var(--surface-neutral)',
};

export const LifecyclePage: React.FC = () => {
  const [selectedStage, setSelectedStage] = useState('');
  const { data, loading, error, refetch } = useApi(
    () => api.lifecycle(selectedStage), [selectedStage]
  );

  if (loading && !data) return <LoadingState />;
  if (error) return <ErrorState message={error} onRetry={refetch} />;
  if (!data) return null;

  const total = data.stages.reduce((s, d) => s + d.count, 0);

  return (
    <div>
      <PageHeader title="Customer Lifecycle" subtitle="Stage distribution and classification" />

      <div style={{ display: 'grid', gridTemplateColumns: '380px 1fr', gap: 'var(--spacing-lg)', alignItems: 'start' }}>
        {/* Stage list */}
        <div style={card}>
          <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--border)', fontSize: '14px', fontWeight: 600 }}>
            Lifecycle Stages
          </div>
          {data.stages.map((s) => (
            <div
              key={s.lifecycle_stage}
              style={{
                ...stageRow,
                background: selectedStage === s.lifecycle_stage ? 'var(--lavender-light)' : 'transparent',
                borderLeft: selectedStage === s.lifecycle_stage ? '3px solid var(--brand-primary)' : '3px solid transparent',
              }}
              onClick={() => setSelectedStage(selectedStage === s.lifecycle_stage ? '' : s.lifecycle_stage)}
            >
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: '14px', fontWeight: 500 }}>{s.lifecycle_stage}</div>
                <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                  {s.team} · Avg score: {s.avg_score}
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: '18px', fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>{s.count}</div>
                <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                  {((s.count / total) * 100).toFixed(1)}%
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Stage detail */}
        <div style={card}>
          <div style={{ padding: '12px 16px', borderBottom: '1px solid var(--border)', fontSize: '14px', fontWeight: 600 }}>
            {selectedStage || 'Select a stage'} {selectedStage && `— ${data.stage_customers.length} leads`}
          </div>
          {!selectedStage ? (
            <EmptyState message="Click a stage to view its leads." />
          ) : loading ? (
            <LoadingState />
          ) : data.stage_customers.length === 0 ? (
            <EmptyState message="No leads in this stage." />
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table>
                <thead>
                  <tr>
                    {['ID', 'Name', 'Company', 'Score', 'Priority', 'Reason'].map((h) => (
                      <th key={h} style={th}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.stage_customers.map((c) => (
                    <tr key={c.lead_id}>
                      <td style={{ ...td, fontWeight: 500, color: 'var(--brand-primary)' }}>{c.lead_id}</td>
                      <td style={td}>{c.first_name} {c.last_name}</td>
                      <td style={td}>{c.company}</td>
                      <td style={{ ...td, fontVariantNumeric: 'tabular-nums', fontWeight: 500 }}>{c.lead_score}</td>
                      <td style={td}><StatusBadge status={c.priority} variant={priorityVariant(c.priority)} /></td>
                      <td style={{ ...td, fontSize: '12px', color: 'var(--text-secondary)', maxWidth: '240px' }}>{c.route_reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
