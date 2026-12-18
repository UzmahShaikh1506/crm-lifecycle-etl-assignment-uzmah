import React from 'react';

interface StatusBadgeProps {
  status: string;
  variant?: 'success' | 'warning' | 'error' | 'neutral' | 'brand';
}

const colorMap: Record<string, { bg: string; color: string }> = {
  success: { bg: 'var(--success-bg)', color: 'var(--success)' },
  warning: { bg: 'var(--warning-bg)', color: 'var(--warning)' },
  error:   { bg: 'var(--error-bg)', color: 'var(--error)' },
  neutral: { bg: 'var(--surface-neutral)', color: 'var(--text-secondary)' },
  brand:   { bg: 'var(--surface-peach)', color: 'var(--brand-primary)' },
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, variant = 'neutral' }) => {
  const c = colorMap[variant] || colorMap.neutral;
  return (
    <span style={{
      display: 'inline-block',
      padding: '2px 8px',
      fontSize: '12px',
      fontWeight: 500,
      borderRadius: 'var(--radius-sm)',
      background: c.bg,
      color: c.color,
    }}>
      {status}
    </span>
  );
};

export function priorityVariant(p: string): StatusBadgeProps['variant'] {
  if (p === 'High') return 'error';
  if (p === 'Medium') return 'warning';
  return 'neutral';
}

export function statusVariant(s: string): StatusBadgeProps['variant'] {
  if (s === 'success') return 'success';
  if (s === 'failed' || s === 'error') return 'error';
  if (s === 'timeout') return 'warning';
  return 'neutral';
}
