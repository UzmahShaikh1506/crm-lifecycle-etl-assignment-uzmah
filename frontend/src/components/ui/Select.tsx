import React from 'react';

interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  options: { value: string; label: string }[];
  label?: string;
}

const selectStyle: React.CSSProperties = {
  padding: '7px 12px',
  fontSize: '14px',
  fontFamily: 'var(--font-family)',
  border: '1px solid var(--border)',
  borderRadius: 'var(--radius-sm)',
  background: 'var(--background)',
  color: 'var(--text-primary)',
  outline: 'none',
  minWidth: '140px',
};

export const Select: React.FC<SelectProps> = ({ options, label, style, ...props }) => (
  <div>
    {label && (
      <label style={{ fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: '4px', display: 'block' }}>
        {label}
      </label>
    )}
    <select style={{ ...selectStyle, ...style }} {...props}>
      {options.map((o) => (
        <option key={o.value} value={o.value}>{o.label}</option>
      ))}
    </select>
  </div>
);
