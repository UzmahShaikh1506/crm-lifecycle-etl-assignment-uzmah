import React, { useState, useCallback } from 'react';
import { api } from '../../services/api';
import { useApi } from '../../hooks/useApi';
import { Lead } from '../../types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { Pagination } from '../../components/ui/Pagination';
import { StatusBadge, priorityVariant } from '../../components/ui/StatusBadge';
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/LoadingState';
import { CustomerDetailPanel } from './CustomerDetailPanel';

const th: React.CSSProperties = {
  textAlign: 'left', padding: '10px 12px', fontSize: '12px',
  fontWeight: 500, color: 'var(--text-secondary)', background: 'var(--surface-neutral)',
  borderBottom: '1px solid var(--border)', cursor: 'pointer', userSelect: 'none',
  whiteSpace: 'nowrap',
};

const td: React.CSSProperties = {
  padding: '8px 12px', fontSize: '13px', borderBottom: '1px solid var(--surface-neutral)',
};

export const CustomersPage: React.FC = () => {
  const [search, setSearch] = useState('');
  const [stage, setStage] = useState('');
  const [source, setSource] = useState('');
  const [team, setTeam] = useState('');
  const [sort, setSort] = useState('lead_id');
  const [dir, setDir] = useState('asc');
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string | null>(null);

  const params: Record<string, string> = {
    search, stage, source, team, sort, dir, page: String(page), per_page: '20',
  };

  const { data, loading, error, refetch } = useApi(
    () => api.customers(params), [search, stage, source, team, sort, dir, page]
  );

  const handleSort = useCallback((col: string) => {
    if (sort === col) {
      setDir(dir === 'asc' ? 'desc' : 'asc');
    } else {
      setSort(col);
      setDir('asc');
    }
    setPage(1);
  }, [sort, dir]);

  const sortIcon = (col: string) => sort === col ? (dir === 'asc' ? ' ↑' : ' ↓') : '';

  if (error) return <ErrorState message={error} onRetry={refetch} />;

  const filters = data?.filters;

  return (
    <div>
      <PageHeader title="Customers" subtitle={data ? `${data.total} records` : 'Loading…'} />

      {/* Filters */}
      <div style={{
        display: 'flex', gap: 'var(--spacing-md)', marginBottom: 'var(--spacing-lg)',
        flexWrap: 'wrap', alignItems: 'flex-end',
      }}>
        <div style={{ flex: '1 1 200px', maxWidth: '300px' }}>
          <Input
            placeholder="Search by name, email, company…"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>
        <Select
          value={stage}
          onChange={(e) => { setStage(e.target.value); setPage(1); }}
          options={[
            { value: '', label: 'All Stages' },
            ...(filters?.stages || []).map((s) => ({ value: s, label: s })),
          ]}
        />
        <Select
          value={source}
          onChange={(e) => { setSource(e.target.value); setPage(1); }}
          options={[
            { value: '', label: 'All Sources' },
            ...(filters?.sources || []).map((s) => ({ value: s, label: s })),
          ]}
        />
        <Select
          value={team}
          onChange={(e) => { setTeam(e.target.value); setPage(1); }}
          options={[
            { value: '', label: 'All Teams' },
            ...(filters?.teams || []).map((s) => ({ value: s, label: s })),
          ]}
        />
      </div>

      {/* Table */}
      <div style={{
        background: 'var(--background)', borderRadius: 'var(--radius-md)',
        border: '1px solid var(--border)', overflow: 'hidden',
      }}>
        {loading ? <LoadingState /> : !data?.data.length ? <EmptyState message="No customers match your filters." /> : (
          <>
            <div style={{ overflowX: 'auto' }}>
              <table>
                <thead>
                  <tr>
                    {[
                      ['lead_id', 'ID'], ['first_name', 'Name'], ['email', 'Email'],
                      ['company', 'Company'], ['lifecycle_stage', 'Stage'],
                      ['team', 'Team'], ['lead_score', 'Score'], ['priority', 'Priority'],
                    ].map(([col, label]) => (
                      <th key={col} style={th} onClick={() => handleSort(col)}>
                        {label}{sortIcon(col)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.data.map((lead: Lead) => (
                    <tr
                      key={lead.lead_id}
                      onClick={() => setSelected(lead.lead_id)}
                      style={{
                        cursor: 'pointer',
                        background: selected === lead.lead_id ? 'var(--lavender-light)' : 'transparent',
                      }}
                      onMouseEnter={(e) => {
                        if (selected !== lead.lead_id)
                          (e.currentTarget as HTMLElement).style.background = 'var(--surface-neutral)';
                      }}
                      onMouseLeave={(e) => {
                        if (selected !== lead.lead_id)
                          (e.currentTarget as HTMLElement).style.background = 'transparent';
                      }}
                    >
                      <td style={{ ...td, fontWeight: 500, color: 'var(--brand-primary)' }}>{lead.lead_id}</td>
                      <td style={td}>{lead.first_name} {lead.last_name}</td>
                      <td style={{ ...td, fontSize: '12px', color: 'var(--text-secondary)' }}>{lead.email}</td>
                      <td style={td}>{lead.company}</td>
                      <td style={td}><StatusBadge status={lead.lifecycle_stage} variant="brand" /></td>
                      <td style={{ ...td, fontSize: '12px' }}>{lead.team}</td>
                      <td style={{ ...td, fontVariantNumeric: 'tabular-nums', fontWeight: 500 }}>{lead.lead_score}</td>
                      <td style={td}><StatusBadge status={lead.priority} variant={priorityVariant(lead.priority)} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={data.page} totalPages={data.total_pages} onPageChange={setPage} />
          </>
        )}
      </div>

      {/* Detail panel */}
      {selected && (
        <CustomerDetailPanel leadId={selected} onClose={() => setSelected(null)} />
      )}
    </div>
  );
};
