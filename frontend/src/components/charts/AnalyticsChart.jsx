import React from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts';

// Civic-portal palette for auto-detected series (single/dual/triple).
const SERIES_COLORS = ['#1565c0', '#1e7b45', '#c77700'];

const tooltipStyle = {
  backgroundColor: '#ffffff',
  borderColor: '#d9e1ec',
  color: '#1e2b3c',
  borderRadius: '8px',
  fontSize: '0.8rem',
  boxShadow: '0 4px 14px rgba(15, 44, 76, 0.08)'
};

export const AnalyticsChart = ({ type = 'line', title, data, options = {} }) => {
  // Convert Chart.js style data ({ labels: [...], datasets: [...] }) to Recharts array format if needed
  let chartData = [];
  let series = [];

  if (Array.isArray(data)) {
    chartData = data;
    if (chartData.length > 0) {
      const sample = chartData[0];
      const keys = Object.keys(sample).filter(k => k !== 'name' && k !== 'label');
      series = keys.map((k, idx) => ({
        key: k,
        color: SERIES_COLORS[idx % SERIES_COLORS.length]
      }));
    }
  } else if (data && data.labels && Array.isArray(data.labels)) {
    const labels = data.labels;
    const datasets = data.datasets || [];

    chartData = labels.map((label, idx) => {
      const item = { name: label };
      datasets.forEach((ds, dsIdx) => {
        const key = ds.label || `Series ${dsIdx + 1}`;
        item[key] = ds.data ? ds.data[idx] : 0;
      });
      return item;
    });

    series = datasets.map((ds, dsIdx) => ({
      key: ds.label || `Series ${dsIdx + 1}`,
      color: ds.borderColor || ds.backgroundColor || SERIES_COLORS[dsIdx % SERIES_COLORS.length]
    }));
  }

  return (
    <div style={{ height: '320px', width: '100%' }}>
      {title && (
        <h4 style={{ color: 'var(--cl-navy)', fontSize: '0.98rem', fontWeight: '700', marginBottom: '0.9rem' }}>
          {title}
        </h4>
      )}
      <ResponsiveContainer width="100%" height={title ? '85%' : '100%'}>
        {type === 'line' ? (
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e6ecf3" />
            <XAxis dataKey="name" stroke="#c3cedd" tick={{ fill: '#5c6b7e', fontSize: 12 }} />
            <YAxis stroke="#c3cedd" tick={{ fill: '#5c6b7e', fontSize: 12 }} />
            <Tooltip contentStyle={tooltipStyle} />
            <Legend wrapperStyle={{ color: '#5c6b7e', fontSize: '12px' }} />
            {series.map(s => (
              <Line key={s.key} type="monotone" dataKey={s.key} stroke={typeof s.color === 'string' && s.color.startsWith('rgba') ? '#1565c0' : s.color} strokeWidth={2} dot={{ r: 3 }} />
            ))}
          </LineChart>
        ) : (
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e6ecf3" />
            <XAxis dataKey="name" stroke="#c3cedd" tick={{ fill: '#5c6b7e', fontSize: 12 }} />
            <YAxis stroke="#c3cedd" tick={{ fill: '#5c6b7e', fontSize: 12 }} />
            <Tooltip contentStyle={tooltipStyle} cursor={{ fill: 'rgba(21, 101, 192, 0.06)' }} />
            <Legend wrapperStyle={{ color: '#5c6b7e', fontSize: '12px' }} />
            {series.map(s => (
              <Bar key={s.key} dataKey={s.key} fill={typeof s.color === 'string' && s.color.startsWith('rgba') ? '#1565c0' : s.color} radius={[4, 4, 0, 0]} />
            ))}
          </BarChart>
        )}
      </ResponsiveContainer>
    </div>
  );
};

export default AnalyticsChart;
