import React from 'react';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost';
  size?: 'sm' | 'md';
}

export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'md',
  className = '',
  children,
  ...props
}) => {
  const base: React.CSSProperties = {
    fontFamily: 'var(--font-family)',
    fontSize: '14px',
    fontWeight: 500,
    borderRadius: 'var(--radius-sm)',
    border: 'none',
    cursor: props.disabled ? 'not-allowed' : 'pointer',
    display: 'inline-flex',
    alignItems: 'center',
    gap: 'var(--spacing-sm)',
    padding: size === 'sm' ? '6px 12px' : '8px 16px',
    transition: 'background 0.15s, opacity 0.15s',
    opacity: props.disabled ? 0.5 : 1,
  };

  const styles: Record<string, React.CSSProperties> = {
    primary: { ...base, background: 'var(--brand-button)', color: '#fff' },
    secondary: { ...base, background: 'var(--lavender-soft)', color: 'var(--lavender-dark)' },
    ghost: { ...base, background: 'transparent', color: 'var(--text-secondary)', border: '1px solid var(--border)' },
  };

  return (
    <button style={styles[variant]} className={className} {...props}>
      {children}
    </button>
  );
};
