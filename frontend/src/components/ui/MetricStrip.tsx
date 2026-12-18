import React from 'react';

interface Metric {
  label: string;
  value: string | number;
}

interface MetricStripProps {
  metrics: Metric[];
}

export const MetricStrip: React.FC<MetricStripProps> = ({ metrics }) => (
  <div style={{
    display: 'flex',
    gap: '0',
    background: 'var(--lavender-light)',
    borderRadius: 'var(--radius-md)',
    border: '1px solid var(--lavender-soft)',
    overflow: 'hidden',
  }}>
    {metrics.map((m, i) => (
      <div key={m.label} style={{
        flex: 1,
        padding: '14px 20px',
        borderRight: i < metrics.length - 1 ? '1px solid var(--lavender-soft)' : 'none',
        textAlign: 'center',
      }}>
        <div style={{ fontSize: '12px', color: 'var(--text-secondary)', fontWeight: 500, marginBottom: '4px' }}>
          {m.label}
        </div>
        <div style={{ fontSize: '20px', fontWeight: 600, color: 'var(--text-primary)', fontVariantNumeric: 'tabular-nums' }}>
          {typeof m.value === 'number' ? m.value.toLocaleString() : m.value}
        </div>
      </div>
    ))}
  </div>
);
