import React, { useState } from 'react';
import { api } from '../../services/api';
import { useApi } from '../../hooks/useApi';
import { PipelineRun } from '../../types';
import { PageHeader } from '../../components/ui/PageHeader';
import { StatusBadge, statusVariant } from '../../components/ui/StatusBadge';
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/LoadingState';

const th: React.CSSProperties = {
  textAlign: 'left', padding: '10px 12px', fontSize: '12px',
  fontWeight: 500, color: 'var(--text-secondary)', background: 'var(--surface-neutral)',
  borderBottom: '1px solid var(--border)',
};

const td: React.CSSProperties = {
  padding: '8px 12px', fontSize: '13px', borderBottom: '1px solid var(--surface-neutral)',
};

export const RunHistoryPage: React.FC = () => {
  const { data, loading, error, refetch } = useApi(() => api.runs(), []);
  const [expanded, setExpanded] = useState<string | null>(null);

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} onRetry={refetch} />;

  const runs = data?.runs || [];

  return (
    <div>
      <PageHeader title="Run History" subtitle={`${runs.length} pipeline execution(s) this session`} />

      <div style={{
        background: 'var(--background)', borderRadius: 'var(--radius-md)',
        border: '1px solid var(--border)', overflow: 'hidden',
      }}>
        {runs.length === 0 ? (
          <EmptyState message="No pipeline runs yet. Go to ETL Pipeline to run one." />
        ) : (
          <table>
            <thead>
              <tr>
                {['Run ID', 'Timestamp', 'Mode', 'Status', 'Duration', 'Clean Leads', 'Rejected', 'Duplicates', ''].map((h) => (
                  <th key={h} style={th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {runs.map((r: PipelineRun) => (
                <React.Fragment key={r.run_id}>
                  <tr style={{
                    cursor: r.log ? 'pointer' : 'default',
                    background: expanded === r.run_id ? 'var(--lavender-light)' : 'transparent',
                  }}>
                    <td style={{ ...td, fontWeight: 500 }}>{r.run_id}</td>
                    <td style={td}>{new Date(r.timestamp).toLocaleString()}</td>
                    <td style={td}>
                      <StatusBadge
                        status={r.incremental ? 'Incremental' : 'Full'}
                        variant={r.incremental ? 'brand' : 'neutral'}
                      />
                    </td>
                    <td style={td}>
                      <StatusBadge status={r.status} variant={statusVariant(r.status)} />
                    </td>
                    <td style={{ ...td, fontVariantNumeric: 'tabular-nums' }}>{r.duration_seconds}s</td>
                    <td style={{ ...td, fontVariantNumeric: 'tabular-nums' }}>{r.clean_leads ?? '—'}</td>
                    <td style={{ ...td, fontVariantNumeric: 'tabular-nums' }}>{r.quarantined ?? '—'}</td>
                    <td style={{ ...td, fontVariantNumeric: 'tabular-nums' }}>{r.duplicates ?? '—'}</td>
                    <td style={td}>
                      {r.log && (
                        <button
                          onClick={() => setExpanded(expanded === r.run_id ? null : r.run_id)}
                          style={{
                            fontSize: '12px', color: 'var(--brand-primary)',
                            background: 'none', border: 'none', cursor: 'pointer', fontWeight: 500,
                          }}
                        >
                          {expanded === r.run_id ? 'Hide log' : 'View log'}
                        </button>
                      )}
                    </td>
                  </tr>
                  {expanded === r.run_id && r.log && (
                    <tr>
                      <td colSpan={9} style={{ padding: 0 }}>
                        <pre style={{
                          margin: 0, padding: 'var(--spacing-md) var(--spacing-lg)',
                          background: 'var(--surface-neutral)', fontSize: '12px',
                          lineHeight: '1.6', overflow: 'auto', maxHeight: '300px',
                          whiteSpace: 'pre-wrap', wordBreak: 'break-word',
                        }}>
                          {r.log}
                        </pre>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};
