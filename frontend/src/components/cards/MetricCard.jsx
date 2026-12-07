import React from 'react';

export const MetricCard = ({ title, value, subtitle, icon: Icon, color = '#1565c0' }) => {
  return (
    <div className="kpi-card">
      <div className="kpi-head">
        <span className="kpi-title">{title}</span>
        {Icon && (
          <span className="kpi-icon" style={{ background: `${color}14`, color }}>
            <Icon size={18} />
          </span>
        )}
      </div>
      <div className="kpi-value">{value}</div>
      {subtitle && <span className="kpi-subtitle">{subtitle}</span>}
    </div>
  );
};

export default MetricCard;
