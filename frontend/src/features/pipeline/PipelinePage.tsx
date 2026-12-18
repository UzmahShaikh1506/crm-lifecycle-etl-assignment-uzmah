import React, { useState } from 'react';
import { api } from '../../services/api';
import { useApi } from '../../hooks/useApi';
import { PipelineRun } from '../../types';
import { PageHeader } from '../../components/ui/PageHeader';
import { Button } from '../../components/ui/Button';
import { MetricStrip } from '../../components/ui/MetricStrip';
import { StatusBadge, statusVariant } from '../../components/ui/StatusBadge';
import { LoadingState, ErrorState } from '../../components/ui/LoadingState';

const PIPELINE_STEPS = ['Extract', 'Validate & Clean', 'Deduplicate', 'Score', 'Classify & Route', 'Load'];

const card: React.CSSProperties = {
  background: 'var(--background)', borderRadius: 'var(--radius-md)',
  border: '1px solid var(--border)', padding: 'var(--spacing-lg)',
  marginTop: 'var(--spacing-lg)',
};

export const PipelinePage: React.FC = () => {
  const { data: status, loading, error, refetch } = useApi(() => api.pipelineStatus(), []);
  const [running, setRunning] = useState(false);
  const [lastResult, setLastResult] = useState<PipelineRun | null>(null);
  const [activeStep, setActiveStep] = useState(-1);

  const handleRun = async (incremental: boolean) => {
    setRunning(true);
    setLastResult(null);
    setActiveStep(0);

    // Animate steps
    const stepDuration = 300;
    for (let i = 0; i < PIPELINE_STEPS.length; i++) {
      setActiveStep(i);
      await new Promise((r) => setTimeout(r, stepDuration));
    }

    try {
      const result = await api.runPipeline('2026-11-16', incremental);
      setLastResult(result);
      setActiveStep(PIPELINE_STEPS.length);
      refetch();
    } catch (e: any) {
      setLastResult({ run_id: '', timestamp: '', ref_date: '', incremental, status: 'error', duration_seconds: 0, error: e.message });
      setActiveStep(-1);
    } finally {
      setRunning(false);
    }
  };

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} />;

  return (
    <div>
      <PageHeader
        title="ETL Pipeline"
        subtitle="Execute and monitor the CRM data pipeline"
        action={
          <div style={{ display: 'flex', gap: 'var(--spacing-sm)' }}>
            <Button onClick={() => handleRun(false)} disabled={running}>
              {running ? 'Running…' : 'Run Pipeline'}
            </Button>
            <Button variant="secondary" onClick={() => handleRun(true)} disabled={running}>
              Incremental Run
            </Button>
          </div>
        }
      />

      {/* Pipeline steps visualization */}
      <div style={card}>
        <h2 style={{ fontSize: '16px', fontWeight: 600, marginBottom: 'var(--spacing-lg)' }}>
          Processing Sequence
        </h2>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0' }}>
          {PIPELINE_STEPS.map((step, i) => {
            const isActive = i === activeStep;
            const isDone = i < activeStep;
            const isPending = i > activeStep || activeStep === -1;

            let bg = 'var(--surface-neutral)';
            let color = 'var(--text-secondary)';
            let border = '1px solid var(--border)';
            if (isActive) {
              bg = 'var(--lavender-soft)';
              color = 'var(--lavender-dark)';
              border = '1px solid var(--lavender-dark)';
            } else if (isDone) {
              bg = 'var(--success-bg)';
              color = 'var(--success)';
              border = '1px solid var(--success)';
            }

            return (
              <React.Fragment key={step}>
                <div style={{
                  flex: 1, padding: '12px 16px', background: bg, color,
                  border, borderRadius: 'var(--radius-sm)',
                  textAlign: 'center', fontSize: '13px', fontWeight: 500,
                  transition: 'all 0.2s',
                }}>
                  <div style={{ fontSize: '11px', color: isDone ? 'var(--success)' : 'var(--text-secondary)', marginBottom: '2px' }}>
                    Step {i + 1}
                  </div>
                  {step}
                  {isDone && <span style={{ marginLeft: '4px' }}>✓</span>}
                  {isActive && running && <span style={{ marginLeft: '4px' }}>⟳</span>}
                </div>
                {i < PIPELINE_STEPS.length - 1 && (
                  <div style={{ padding: '0 4px', color: 'var(--border)', fontSize: '16px' }}>→</div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Last result */}
      {lastResult && (
        <div style={card}>
          <h2 style={{ fontSize: '16px', fontWeight: 600, marginBottom: 'var(--spacing-md)' }}>
            Execution Result
          </h2>
          <MetricStrip metrics={[
            { label: 'Status', value: lastResult.status.toUpperCase() },
            { label: 'Duration', value: `${lastResult.duration_seconds}s` },
            { label: 'Clean Leads', value: lastResult.clean_leads ?? '—' },
            { label: 'Rejected', value: lastResult.quarantined ?? '—' },
            { label: 'Duplicates', value: lastResult.duplicates ?? '—' },
          ]} />

          {lastResult.log && (
            <details style={{ marginTop: 'var(--spacing-md)' }}>
              <summary style={{ cursor: 'pointer', fontSize: '13px', color: 'var(--brand-primary)', fontWeight: 500 }}>
                View execution log
              </summary>
              <pre style={{
                marginTop: 'var(--spacing-sm)', padding: 'var(--spacing-md)',
                background: 'var(--surface-neutral)', borderRadius: 'var(--radius-sm)',
                fontSize: '12px', lineHeight: '1.6', overflow: 'auto', maxHeight: '400px',
                whiteSpace: 'pre-wrap', wordBreak: 'break-word',
              }}>
                {lastResult.log}
              </pre>
            </details>
          )}
        </div>
      )}

      {/* Status */}
      <div style={card}>
        <h2 style={{ fontSize: '16px', fontWeight: 600, marginBottom: 'var(--spacing-md)' }}>
          Pipeline Status
        </h2>
        <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
          <div>Database: {status?.db_exists ? <StatusBadge status="Available" variant="success" /> : <StatusBadge status="Not found" variant="error" />}</div>
          <div style={{ marginTop: '8px' }}>Total runs this session: {status?.total_runs ?? 0}</div>
          {status?.last_run && (
            <div style={{ marginTop: '8px' }}>
              Last run: {new Date(status.last_run.timestamp).toLocaleString()} —{' '}
              <StatusBadge status={status.last_run.status} variant={statusVariant(status.last_run.status)} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
