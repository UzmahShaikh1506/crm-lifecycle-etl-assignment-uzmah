import React, { useState } from 'react';
import { api } from '../../services/api';
import { useApi } from '../../hooks/useApi';
import { PageHeader } from '../../components/ui/PageHeader';
import { Select } from '../../components/ui/Select';
import { Input } from '../../components/ui/Input';
import { MetricStrip } from '../../components/ui/MetricStrip';
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/LoadingState';

const th: React.CSSProperties = {
  textAlign: 'left', padding: '10px 12px', fontSize: '12px',
  fontWeight: 500, color: 'var(--text-secondary)', background: 'var(--surface-neutral)',
  borderBottom: '1px solid var(--border)',
};

const td: React.CSSProperties = {
  padding: '8px 12px', fontSize: '13px', borderBottom: '1px solid var(--surface-neutral)',
};

export const DataQualityPage: React.FC = () => {
  const [sourceFilter, setSourceFilter] = useState('');
  const [reasonFilter, setReasonFilter] = useState('');

  const params: Record<string, string> = {};
  if (sourceFilter) params.source = sourceFilter;
  if (reasonFilter) params.reason = reasonFilter;

  const { data, loading, error, refetch } = useApi(
    () => api.dataQuality(Object.keys(params).length > 0 ? params : undefined),
    [sourceFilter, reasonFilter]
  );

  if (loading && !data) return <LoadingState />;
  if (error) return <ErrorState message={error} onRetry={refetch} />;
  if (!data) return null;

  return (
    <div>
      <PageHeader title="Data Quality" subtitle="Inspect rejected and quarantined records" />

      <MetricStrip metrics={[
        { label: 'Total Rejected', value: data.total },
        ...data.summary.map((s) => ({
          label: s.source_table.charAt(0).toUpperCase() + s.source_table.slice(1),
          value: s.count,
        })),
      ]} />

      {/* Rejection reasons summary */}
      {data.reasons.length > 0 && (
        <div style={{
          background: 'var(--background)', borderRadius: 'var(--radius-md)',
          border: '1px solid var(--border)', padding: 'var(--spacing-lg)',
          marginTop: 'var(--spacing-lg)',
        }}>
          <h2 style={{ fontSize: '16px', fontWeight: 600, marginBottom: 'var(--spacing-md)' }}>
            Rejection Reasons
          </h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {data.reasons.map((r) => (
              <div key={r.reject_reason} style={{
                display: 'flex', justifyContent: 'space-between', fontSize: '13px',
                padding: '6px 12px', background: 'var(--surface-neutral)',
                borderRadius: 'var(--radius-sm)',
              }}>
                <span style={{ fontFamily: 'monospace', fontSize: '12px' }}>{r.reject_reason}</span>
                <span style={{ fontWeight: 500, fontVariantNumeric: 'tabular-nums' }}>{r.count}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filters */}
      <div style={{ display: 'flex', gap: 'var(--spacing-md)', marginTop: 'var(--spacing-lg)', alignItems: 'flex-end' }}>
        <Select
          value={sourceFilter}
          onChange={(e) => setSourceFilter(e.target.value)}
          options={[
            { value: '', label: 'All Sources' },
            ...data.summary.map((s) => ({ value: s.source_table, label: s.source_table })),
          ]}
        />
        <div style={{ flex: '1', maxWidth: '300px' }}>
          <Input
            placeholder="Filter by rejection reason…"
            value={reasonFilter}
            onChange={(e) => setReasonFilter(e.target.value)}
          />
        </div>
      </div>

      {/* Rejects table */}
      <div style={{
        background: 'var(--background)', borderRadius: 'var(--radius-md)',
        border: '1px solid var(--border)', overflow: 'hidden',
        marginTop: 'var(--spacing-md)',
      }}>
        {data.rejects.length === 0 ? <EmptyState message="No rejected records match your filters." /> : (
          <div style={{ overflowX: 'auto' }}>
            <table>
              <thead>
                <tr>
                  <th style={th}>Source</th>
                  <th style={th}>Record ID</th>
                  <th style={th}>Rejection Reason</th>
                </tr>
              </thead>
              <tbody>
                {data.rejects.map((r, i) => (
                  <tr key={i}>
                    <td style={td}>{r.source_table}</td>
                    <td style={{ ...td, fontWeight: 500 }}>{r.lead_id || r.activity_id || r.record_id || '—'}</td>
                    <td style={{ ...td, fontFamily: 'monospace', fontSize: '12px', color: 'var(--error)' }}>
                      {r.reject_reason}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
