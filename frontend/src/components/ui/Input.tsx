import React from 'react';

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
}

const inputStyle: React.CSSProperties = {
  width: '100%',
  padding: '7px 12px',
  fontSize: '14px',
  fontFamily: 'var(--font-family)',
  border: '1px solid var(--border)',
  borderRadius: 'var(--radius-sm)',
  background: 'var(--background)',
  color: 'var(--text-primary)',
  outline: 'none',
};

export const Input: React.FC<InputProps> = ({ label, style, ...props }) => (
  <div>
    {label && (
      <label style={{ fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: '4px', display: 'block' }}>
        {label}
      </label>
    )}
    <input style={{ ...inputStyle, ...style }} {...props} />
  </div>
);
