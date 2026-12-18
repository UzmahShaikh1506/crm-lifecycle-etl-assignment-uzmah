import React from 'react';
import { api } from '../../services/api';
import { useApi } from '../../hooks/useApi';
import { StatusBadge, priorityVariant } from '../../components/ui/StatusBadge';
import { LoadingState } from '../../components/ui/LoadingState';
import { Button } from '../../components/ui/Button';

interface Props {
  leadId: string;
  onClose: () => void;
}

const overlay: React.CSSProperties = {
  position: 'fixed', top: 0, right: 0, bottom: 0,
  width: '480px', background: 'var(--background)',
  borderLeft: '1px solid var(--border)',
  boxShadow: '-4px 0 24px rgba(0,0,0,0.08)',
  zIndex: 200, overflowY: 'auto',
  padding: 'var(--spacing-lg)',
};

const section: React.CSSProperties = {
  marginTop: 'var(--spacing-lg)',
  paddingTop: 'var(--spacing-md)',
  borderTop: '1px solid var(--surface-neutral)',
};

const label: React.CSSProperties = {
  fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: '2px',
};

const val: React.CSSProperties = {
  fontSize: '14px', color: 'var(--text-primary)', marginBottom: 'var(--spacing-md)',
};

const miniTh: React.CSSProperties = {
  textAlign: 'left', padding: '6px 8px', fontSize: '11px',
  fontWeight: 500, color: 'var(--text-secondary)', borderBottom: '1px solid var(--border)',
};

const miniTd: React.CSSProperties = {
  padding: '5px 8px', fontSize: '12px', borderBottom: '1px solid var(--surface-neutral)',
};

export const CustomerDetailPanel: React.FC<Props> = ({ leadId, onClose }) => {
  const { data, loading } = useApi(() => api.customerDetail(leadId), [leadId]);

  return (
    <>
      <div
        style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.15)', zIndex: 199 }}
        onClick={onClose}
      />
      <div style={overlay}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2 style={{ fontSize: '18px', fontWeight: 600 }}>Customer Detail</h2>
          <Button variant="ghost" size="sm" onClick={onClose}>✕</Button>
        </div>

        {loading || !data ? <LoadingState /> : (
          <>
            {/* Identity */}
            <div style={{ marginTop: 'var(--spacing-lg)', background: 'var(--lavender-light)', borderRadius: 'var(--radius-md)', padding: 'var(--spacing-md)' }}>
              <div style={{ fontSize: '16px', fontWeight: 600 }}>{data.first_name} {data.last_name}</div>
              <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>{data.email}</div>
              <div style={{ display: 'flex', gap: 'var(--spacing-sm)', marginTop: 'var(--spacing-sm)', flexWrap: 'wrap' }}>
                <StatusBadge status={data.lifecycle_stage} variant="brand" />
                <StatusBadge status={data.priority} variant={priorityVariant(data.priority)} />
                <StatusBadge status={data.team} variant="neutral" />
              </div>
            </div>

            {/* Details grid */}
            <div style={{ ...section, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0 var(--spacing-lg)' }}>
              {[
                ['Lead ID', data.lead_id], ['Company', data.company],
                ['Industry', data.industry], ['Country', data.country],
                ['Source', data.source], ['Score', data.lead_score],
                ['Status', data.lead_status], ['Created', data.created_date],
              ].map(([l, v]) => (
                <div key={String(l)}>
                  <div style={label}>{l}</div>
                  <div style={val}>{String(v)}</div>
                </div>
              ))}
            </div>

            {/* Route reason */}
            <div style={section}>
              <div style={label}>Classification Reason</div>
              <div style={{ fontSize: '13px', color: 'var(--text-primary)', background: 'var(--surface-peach)', padding: '8px 12px', borderRadius: 'var(--radius-sm)' }}>
                {data.route_reason}
              </div>
            </div>

            {/* Activities */}
            {data.activities.length > 0 && (
              <div style={section}>
                <h3 style={{ fontSize: '14px', fontWeight: 600, marginBottom: 'var(--spacing-sm)' }}>
                  Activities ({data.activities.length})
                </h3>
                <table>
                  <thead><tr>
                    <th style={miniTh}>Date</th><th style={miniTh}>Type</th>
                  </tr></thead>
                  <tbody>
                    {data.activities.slice(0, 10).map((a) => (
                      <tr key={a.activity_id}>
                        <td style={miniTd}>{a.activity_date}</td>
                        <td style={miniTd}>{a.activity_type}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Orders */}
            {data.orders.length > 0 && (
              <div style={section}>
                <h3 style={{ fontSize: '14px', fontWeight: 600, marginBottom: 'var(--spacing-sm)' }}>
                  Orders ({data.orders.length})
                </h3>
                <table>
                  <thead><tr>
                    <th style={miniTh}>Date</th><th style={miniTh}>Amount</th><th style={miniTh}>Contract End</th>
                  </tr></thead>
                  <tbody>
                    {data.orders.map((o) => (
                      <tr key={o.order_id}>
                        <td style={miniTd}>{o.order_date}</td>
                        <td style={{ ...miniTd, fontVariantNumeric: 'tabular-nums' }}>${Number(o.amount).toLocaleString()}</td>
                        <td style={miniTd}>{o.contract_end_date}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Tickets */}
            {data.tickets.length > 0 && (
              <div style={section}>
                <h3 style={{ fontSize: '14px', fontWeight: 600, marginBottom: 'var(--spacing-sm)' }}>
                  Tickets ({data.tickets.length})
                </h3>
                <table>
                  <thead><tr>
                    <th style={miniTh}>Date</th><th style={miniTh}>Status</th><th style={miniTh}>Severity</th>
                  </tr></thead>
                  <tbody>
                    {data.tickets.map((t) => (
                      <tr key={t.ticket_id}>
                        <td style={miniTd}>{t.opened_date}</td>
                        <td style={miniTd}>{t.status}</td>
                        <td style={miniTd}>
                          <StatusBadge status={t.severity} variant={t.severity === 'High' ? 'error' : t.severity === 'Medium' ? 'warning' : 'neutral'} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {/* Opportunities */}
            {data.opportunities.length > 0 && (
              <div style={section}>
                <h3 style={{ fontSize: '14px', fontWeight: 600, marginBottom: 'var(--spacing-sm)' }}>
                  Opportunities ({data.opportunities.length})
                </h3>
                <table>
                  <thead><tr>
                    <th style={miniTh}>Stage</th><th style={miniTh}>Amount</th><th style={miniTh}>Close Date</th>
                  </tr></thead>
                  <tbody>
                    {data.opportunities.map((o) => (
                      <tr key={o.opp_id}>
                        <td style={miniTd}>{o.stage}</td>
                        <td style={{ ...miniTd, fontVariantNumeric: 'tabular-nums' }}>${Number(o.amount).toLocaleString()}</td>
                        <td style={miniTd}>{o.close_date}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </div>
    </>
  );
};
