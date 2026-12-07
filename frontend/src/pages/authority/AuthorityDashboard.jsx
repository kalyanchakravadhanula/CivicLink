import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useAutoRefresh } from '../../hooks/useAutoRefresh';
import { complaintService } from '../../services/complaintService';
import { MetricCard } from '../../components/cards/MetricCard';
import { AnalyticsChart } from '../../components/charts/AnalyticsChart';
import { HeatmapView } from '../../components/charts/HeatmapView';
import { BarChart3, TrendingUp, ShieldCheck, MapPin, Download, AlertTriangle, Inbox } from 'lucide-react';

// Executive analytics: every figure comes from the live analytics endpoints
// (/analytics/authority-dashboard/, /analytics/trends/, /analytics/hotspots/,
// /analytics/city-pulse/). There are NO mock fallbacks — loading and error
// states are shown instead of fabricated numbers.
export const AuthorityDashboard = () => {
  const [kpis, setKpis] = useState(null);
  const [cityPulse, setCityPulse] = useState(null);
  const [trends, setTrends] = useState(null);
  const [hotspots, setHotspots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [exporting, setExporting] = useState(false);

  const { user } = useAuth();

  const fetchExecutiveData = async (quiet = false) => {
    if (!quiet) setLoading(true);
    setError('');
    try {
      const [kpiRes, pulseRes, trendRes, hotRes] = await Promise.all([
        complaintService.getAuthorityDashboard(),
        complaintService.getOverview(),
        complaintService.getTrends(14),
        complaintService.getHotspots()
      ]);
      setKpis(kpiRes);
      setCityPulse(pulseRes);
      setTrends(trendRes);
      setHotspots(hotRes.hotspots || []);
    } catch (err) {
      console.error(err);
      setError('Failed to load analytics. Check that the backend is running and you have Authority access.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchExecutiveData();
  }, []);

  useAutoRefresh(fetchExecutiveData, 15000);

  const handleExport = async () => {
    setExporting(true);
    try {
      await complaintService.exportReport('csv');
    } catch (err) {
      alert('Export failed: ' + (err.response?.data?.error || err.message));
    } finally {
      setExporting(false);
    }
  };

  if (loading) {
    return (
      <div className="loading-state" role="status">
        <span className="spinner" />
        <span>Loading executive analytics&hellip;</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '2.2rem', margin: '2rem auto', maxWidth: '600px' }}>
        <span className="empty-icon" style={{ background: 'var(--cl-danger-soft)', color: 'var(--cl-danger)', margin: '0 auto 0.75rem' }}>
          <AlertTriangle size={24} />
        </span>
        <p className="text-danger">{error}</p>
        <button className="btn btn-primary mt-1" onClick={() => fetchExecutiveData()}>Retry</button>
      </div>
    );
  }

  const totalComplaints = kpis?.total_complaints ?? 0;
  const resolvedComplaints = kpis?.resolved_complaints ?? 0;
  const resolutionRate = totalComplaints > 0
    ? `${((resolvedComplaints / totalComplaints) * 100).toFixed(1)}%`
    : '—';

  const statusChartData = (kpis?.status_breakdown || []).map(s => ({ name: s.status_name, count: s.count }));
  const categoryChartData = (cityPulse?.category_breakdown || []).map(c => ({ name: c.category_name, count: c.count }));
  const trendsChartData = trends
    ? trends.labels.map((label, i) => ({ name: label, intake: trends.intake[i], resolved: trends.resolved[i] }))
    : [];
  const deptPerf = cityPulse?.department_statistics || [];

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h2 className="page-title">{user?.designation || 'Executive Municipal Analytics'}</h2>
          <p className="page-sub">
            {`${user?.first_name || ''} ${user?.last_name || ''}`.trim()} &middot; {kpis?.scope || 'All areas'}
          </p>
        </div>
        <button className="btn btn-primary" onClick={handleExport} disabled={exporting}>
          <Download size={16} /> {exporting ? 'Exporting...' : 'Export CSV Report'}
        </button>
      </div>

      <div className="kpi-grid">
        <MetricCard title="Total Complaints" value={totalComplaints} subtitle="All time, in your area" icon={BarChart3} color="#1565c0" />
        <MetricCard title="Resolution Rate" value={resolutionRate} subtitle={`${resolvedComplaints} resolved`} icon={ShieldCheck} color="#1e7b45" />
        <MetricCard title="SLA Compliance" value={`${kpis?.sla_compliance_rate ?? 0}%`} subtitle={`${kpis?.sla_breached_count ?? 0} breached`} icon={TrendingUp} color="#c05621" />
        <MetricCard title="Avg Satisfaction" value={kpis?.avg_citizen_satisfaction ?? '—'} subtitle="Out of 5 (closed tickets)" icon={ShieldCheck} color="#6a3ea1" />
      </div>

      <div className="card">
        <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>
          <AlertTriangle size={17} /> Needs Your Attention
        </h3>
        {kpis?.attention?.length ? (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr><th>Ticket</th><th>Complaint</th><th>District</th><th>Department</th><th>Priority</th><th>Status</th><th /></tr>
              </thead>
              <tbody>
                {kpis.attention.map((c) => (
                  <tr key={c.id}>
                    <td className="font-mono text-sm">{c.ticket_number}</td>
                    <td>{c.title}</td>
                    <td>{c.district}</td>
                    <td>{c.department}</td>
                    <td><span className={`badge badge-priority-${c.priority}`}>{c.priority}</span></td>
                    <td>{c.status}{c.is_sla_breached && <span className="badge badge-breach" style={{ marginLeft: '0.4rem' }}>OVERDUE</span>}</td>
                    <td><Link className="btn btn-secondary btn-sm" to={`/complaints/${c.id}`}>Open &amp; Direct</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state"><p>No open complaints in your area.</p></div>
        )}
      </div>

      <div className="card-grid-2">
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>Intake vs Resolution (14 days)</h3>
          {trendsChartData.length ? (
            <AnalyticsChart type="line" data={trendsChartData} />
          ) : (
            <div className="empty-state"><p>No trend data available for this period.</p></div>
          )}
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>Complaints by Status</h3>
          {statusChartData.length ? (
            <AnalyticsChart type="bar" data={statusChartData} />
          ) : (
            <div className="empty-state"><p>No complaints recorded.</p></div>
          )}
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>Category Breakdown</h3>
          {categoryChartData.length ? (
            <AnalyticsChart type="bar" data={categoryChartData} />
          ) : (
            <div className="empty-state"><p>No complaints recorded.</p></div>
          )}
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>Department Performance</h3>
          {deptPerf.length ? (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr><th>Department</th><th>Total</th><th>Resolved</th><th>Rate</th></tr>
                </thead>
                <tbody>
                  {deptPerf.map((d) => (
                    <tr key={d.code || d.department}>
                      <td>{d.department}</td>
                      <td>{d.total}</td>
                      <td>{d.resolved}</td>
                      <td style={{ color: d.resolution_rate >= 70 ? 'var(--cl-success)' : d.resolution_rate >= 40 ? 'var(--cl-warning)' : 'var(--cl-danger)', fontWeight: 600 }}>
                        {d.resolution_rate}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-state"><p>No department data yet.</p></div>
          )}
        </div>
      </div>

      {/* Hotspots: ranked wards (DB-derived counts) */}
      <div className="card">
        <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>
          <MapPin size={17} /> Active Complaint Hotspots (top wards)
        </h3>
        {hotspots.length ? (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr><th>#</th><th>Ward</th><th>Active Complaints</th></tr>
              </thead>
              <tbody>
                {hotspots.map((h, idx) => (
                  <tr key={h.ward}>
                    <td>{idx + 1}</td>
                    <td style={{ fontWeight: 600, color: 'var(--cl-navy)' }}>{h.ward}</td>
                    <td><span className="badge badge-plain">{h.active_count}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state">
            <span className="empty-icon"><Inbox size={24} /></span>
            <p>No wards with active complaints.</p>
          </div>
        )}
      </div>

      {/* Geo heatmap of public complaints */}
      <div className="card">
        <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>Public Complaint Geo Map</h3>
        <div style={{ height: '420px' }}>
          <HeatmapView hotspots={cityPulse?.map_markers || []} />
        </div>
      </div>
    </div>
  );
};

export default AuthorityDashboard;
