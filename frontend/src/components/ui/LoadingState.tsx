import React from 'react';

export const LoadingState: React.FC<{ message?: string }> = ({ message = 'Loading…' }) => (
  <div style={{
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 'var(--spacing-xl)',
    color: 'var(--text-secondary)',
    fontSize: '14px',
  }}>
    {message}
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div style={{
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: 'var(--spacing-md)',
    padding: 'var(--spacing-xl)',
    color: 'var(--error)',
    fontSize: '14px',
  }}>
    <span>{message}</span>
    {onRetry && (
      <button onClick={onRetry} style={{
        padding: '6px 16px',
        fontSize: '13px',
        border: '1px solid var(--border)',
        borderRadius: 'var(--radius-sm)',
        background: 'var(--background)',
        cursor: 'pointer',
      }}>
        Retry
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{ message?: string }> = ({ message = 'No data available.' }) => (
  <div style={{
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 'var(--spacing-xl)',
    color: 'var(--text-secondary)',
    fontSize: '14px',
  }}>
    {message}
  </div>
);
