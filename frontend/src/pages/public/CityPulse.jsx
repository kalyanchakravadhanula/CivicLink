import React, { useState, useEffect } from 'react';
import { complaintService } from '../../services/complaintService';
import { SubPageBanner } from '../../components/common/SubPageBanner';
import { HeatmapView } from '../../components/charts/HeatmapView';
import {
  FileText, CheckCircle, Clock, AlertCircle, BarChart3, RefreshCw, Building2
} from 'lucide-react';

// City Pulse page: live public analytics — headline stats, category
// breakdown, department performance and a complaint map.
export const CityPulse = () => {
  const [pulse, setPulse] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchPulse = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await complaintService.getCityPulse();
      setPulse(data);
    } catch (err) {
      setError('Live city statistics are unavailable right now.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchPulse(); }, []);

  const total = pulse?.total_complaints ?? 0;
  const activeRate = total > 0 && pulse?.active_complaints != null
    ? ((pulse.active_complaints / total) * 100).toFixed(1) : null;

  const tiles = [
    { icon: FileText, bg: '#158a4c', value: pulse?.total_complaints ?? '—', label: 'Total Complaints', sub: 'All time' },
    { icon: CheckCircle, bg: '#168348', value: pulse?.resolved_complaints ?? '—', label: 'Resolved', sub: pulse?.resolution_rate != null ? `${pulse.resolution_rate}% resolution rate` : '' },
    { icon: Clock, bg: '#c77700', value: pulse?.active_complaints ?? '—', label: 'In Progress', sub: activeRate != null ? `${activeRate}% of all complaints` : '' },
    { icon: AlertCircle, bg: '#c0392b', value: pulse?.sla_breached_count ?? '—', label: 'Overdue', sub: 'SLA Breached' }
  ];

  const categories = pulse?.category_breakdown || [];
  const maxCat = Math.max(1, ...categories.map((c) => c.count));
  const deptStats = pulse?.department_statistics || [];
  const markers = pulse?.map_markers || [];

  return (
    <div>
      <SubPageBanner
        eyebrow="City Pulse"
        title="Live city insights"
        sub="Real-time, non-sensitive statistics aggregated from the CivicLink database — how the city is performing across civic services."
      />

      <section className="section">
        <div className="section-inner">
          {error ? (
            <div className="card">
              <div className="empty-state">
                <span className="empty-icon"><AlertCircle size={22} /></span>
                <p>{error}</p>
                <button className="btn btn-secondary btn-sm" onClick={fetchPulse}>
                  <RefreshCw size={14} /> Retry
                </button>
              </div>
            </div>
          ) : (
            <>
              {/* Headline stats */}
              <div className="pulse-stats" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))' }}>
                {tiles.map(({ icon: Icon, bg, value, label, sub }) => (
                  <div key={label} className="pulse-tile">
                    <span className="pulse-tile-icon" style={{ background: bg }}>
                      <Icon size={19} />
                    </span>
                    <div style={{ minWidth: 0 }}>
                      <div className="pulse-value">{loading ? '—' : value}</div>
                      <div className="pulse-label">{label}</div>
                      {sub && <div className="pulse-tile-sub">{loading ? 'Loading…' : sub}</div>}
                    </div>
                  </div>
                ))}
              </div>

              {/* Category breakdown + department table */}
              <div className="help-grid" style={{ marginTop: '1.5rem', gridTemplateColumns: '1fr 1.2fr' }}>
                <div className="card">
                  <h3 className="card-title" style={{ fontSize: '1.05rem' }}>
                    <span className="service-icon" style={{ width: 30, height: 30 }}><BarChart3 size={16} /></span>
                    Complaints by category
                  </h3>
                  {categories.length === 0 ? (
                    <p className="muted" style={{ fontSize: '0.85rem' }}>No category data yet.</p>
                  ) : (
                    <div style={{ display: 'grid', gap: '0.7rem', marginTop: '0.4rem' }}>
                      {categories.map((c) => (
                        <div key={c.category_code}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', marginBottom: '0.2rem' }}>
                            <span style={{ color: 'var(--cl-text)', fontWeight: 600 }}>{c.category_name}</span>
                            <span className="muted">{c.count}</span>
                          </div>
                          <div style={{ height: 8, background: 'var(--cl-bg-alt)', borderRadius: 999, overflow: 'hidden' }}>
                            <div style={{ height: '100%', width: `${(c.count / maxCat) * 100}%`, background: 'linear-gradient(90deg, #1a9a56, #158a4c)', borderRadius: 999 }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="card">
                  <h3 className="card-title" style={{ fontSize: '1.05rem' }}>
                    <span className="service-icon" style={{ width: 30, height: 30 }}><Building2 size={16} /></span>
                    Department performance
                  </h3>
                  <div className="table-wrap" style={{ marginTop: '0.3rem' }}>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Department</th>
                          <th>Total</th>
                          <th>Resolved</th>
                          <th>Rate</th>
                        </tr>
                      </thead>
                      <tbody>
                        {deptStats.map((d) => (
                          <tr key={d.code}>
                            <td>{d.department}</td>
                            <td>{d.total}</td>
                            <td>{d.resolved}</td>
                            <td>{d.resolution_rate}%</td>
                          </tr>
                        ))}
                        {!loading && deptStats.length === 0 && (
                          <tr><td colSpan={4} className="muted">No department data yet.</td></tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              {/* Complaint map */}
              <div className="card" style={{ marginTop: '1.5rem' }}>
                <h3 className="card-title" style={{ fontSize: '1.05rem', marginBottom: '0.7rem' }}>
                  <span className="service-icon" style={{ width: 30, height: 30 }}><BarChart3 size={16} /></span>
                  Complaint map
                </h3>
                <div style={{ height: 420, borderRadius: 'var(--r-md)', overflow: 'hidden' }}>
                  <HeatmapView hotspots={markers} />
                </div>
              </div>
            </>
          )}
        </div>
      </section>
    </div>
  );
};

export default CityPulse;
