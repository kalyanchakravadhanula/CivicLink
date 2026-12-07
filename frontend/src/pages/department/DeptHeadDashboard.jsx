import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useAutoRefresh } from '../../hooks/useAutoRefresh';
import { complaintService } from '../../services/complaintService';
import { authService } from '../../services/authService';
import { MetricCard } from '../../components/cards/MetricCard';
import { AnalyticsChart } from '../../components/charts/AnalyticsChart';
import { Users, AlertTriangle, ShieldCheck, CheckCircle2, UserPlus, Inbox } from 'lucide-react';

// Department Head triage: scoped server-side to this head's department.
// Officers are fetched for the head's own department only.
export const DeptHeadDashboard = () => {
  const { user } = useAuth();
  const [complaints, setComplaints] = useState([]);
  const [officers, setOfficers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [assigning, setAssigning] = useState(null); // complaint currently showing the officer select
  const [selectedOfficer, setSelectedOfficer] = useState('');
  const [actionError, setActionError] = useState('');

  const fetchData = async (quiet = false) => {
    if (!quiet) setLoading(true);
    try {
      const [compRes, offRes] = await Promise.all([
        complaintService.getComplaints(),
        authService.getDepartmentOfficers(user?.department)
      ]);
      setComplaints(compRes.results || compRes);
      setOfficers(Array.isArray(offRes) ? offRes : (offRes.results || offRes));
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  useAutoRefresh(fetchData);

  const handleAssign = async () => {
    if (!assigning || !selectedOfficer) return;
    setActionError('');
    try {
      await complaintService.assignOfficer(assigning.id, Number(selectedOfficer));
      setAssigning(null);
      setSelectedOfficer('');
      fetchData();
    } catch (err) {
      setActionError(err.response?.data?.error || 'Assignment failed. The officer may belong to another department.');
    }
  };

  const totalTickets = complaints.length;
  const criticalCount = complaints.filter(c => c.priority === 'CRITICAL').length;
  const unassignedCount = complaints.filter(c => !c.assigned_officer && ['SUBMITTED', 'AI_ANALYZED'].includes(c.status)).length;
  const breachedCount = complaints.filter(c => c.is_sla_breached).length;

  // Real distributions derived from the department's complaint list
  const statusData = Object.entries(
    complaints.reduce((acc, c) => {
      acc[c.status_display || c.status] = (acc[c.status_display || c.status] || 0) + 1;
      return acc;
    }, {})
  ).map(([name, count]) => ({ name, count }));

  const priorityData = Object.entries(
    complaints.reduce((acc, c) => {
      acc[c.priority] = (acc[c.priority] || 0) + 1;
      return acc;
    }, {})
  ).map(([name, count]) => ({ name, count }));

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h2 className="page-title">Department Triage &amp; Dispatch</h2>
          <p className="page-sub">
            Department: <strong style={{ color: 'var(--cl-text)' }}>{user?.department_name || 'Unassigned'}</strong>
            {' '}&mdash; triage and dispatch tickets for your department.
          </p>
        </div>
      </div>

      <div className="kpi-grid">
        <MetricCard title="Total Tickets" value={totalTickets} subtitle="In your department" icon={ShieldCheck} color="#1565c0" />
        <MetricCard title="Critical Severity" value={criticalCount} subtitle="Requires immediate dispatch" icon={AlertTriangle} color="#c0392b" />
        <MetricCard title="Awaiting Assignment" value={unassignedCount} subtitle="Untriaged complaints" icon={UserPlus} color="#c05621" />
        <MetricCard title="SLA Breached" value={breachedCount} subtitle="Past deadline" icon={CheckCircle2} color="#9a5b00" />
      </div>

      {actionError && (
        <div className="alert alert-error">
          <AlertTriangle size={17} /> {actionError}
        </div>
      )}

      <div className="card-grid-2">
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>Status Distribution</h3>
          {statusData.length ? (
            <AnalyticsChart type="bar" title="" data={statusData} />
          ) : (
            <div className="empty-state"><p>No complaints yet.</p></div>
          )}
        </div>
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>Priority Distribution (AI triage)</h3>
          {priorityData.length ? (
            <AnalyticsChart type="bar" title="" data={priorityData} />
          ) : (
            <div className="empty-state"><p>No complaints yet.</p></div>
          )}
        </div>
      </div>

      {/* Complaints Table */}
      <div className="card">
        <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>Department Complaints</h3>
        {loading ? (
          <div className="loading-state" role="status">
            <span className="spinner" />
            <span>Loading complaints&hellip;</span>
          </div>
        ) : complaints.length === 0 ? (
          <div className="empty-state">
            <span className="empty-icon"><Inbox size={24} /></span>
            <p>No complaints in your department yet.</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Ticket</th>
                  <th>Complaint</th>
                  <th>Citizen</th>
                  <th>Priority (AI)</th>
                  <th>Status</th>
                  <th>SLA Deadline</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {complaints.map((c) => (
                  <tr key={c.id}>
                    <td className="font-mono text-sm" style={{ color: 'var(--cl-primary)' }}>{c.ticket_number}</td>
                    <td>
                      <Link to={`/complaints/${c.id}`} style={{ fontWeight: 600, color: 'var(--cl-navy)' }}>{c.title}</Link>
                      <div className="faint text-sm">{c.category_display}</div>
                    </td>
                    <td>{c.citizen_name}</td>
                    <td><span className={`badge badge-priority-${c.priority}`}>{c.priority}</span></td>
                    <td><span className={`badge badge-status-${c.status}`}>{(c.status_display || c.status).replace('_', ' ')}</span></td>
                    <td style={{ color: c.is_sla_breached ? 'var(--cl-danger)' : 'var(--cl-muted)', fontSize: '0.8rem' }}>
                      {c.sla_deadline ? new Date(c.sla_deadline).toLocaleDateString() : '—'}
                      {c.is_sla_breached && ' (breached)'}
                    </td>
                    <td>
                      {c.assigned_officer && assigning?.id !== c.id
                        && !['REOPENED', 'ESCALATED'].includes(c.status) ? (
                        <span className="text-success text-sm" style={{ fontWeight: 600 }}>
                          {c.assigned_officer_name || `Officer #${c.assigned_officer}`}
                          {!['RESOLVED', 'CLOSED', 'REJECTED'].includes(c.status) && (
                            <button className="btn btn-secondary btn-sm" style={{ marginLeft: '0.5rem' }}
                              onClick={() => { setAssigning(c); setSelectedOfficer(''); setActionError(''); }}>
                              Change
                            </button>
                          )}
                        </span>
                      ) : assigning?.id === c.id ? (
                        <div style={{ display: 'flex', gap: '0.4rem' }}>
                          <select
                            className="form-control"
                            style={{ padding: '0.25rem', fontSize: '0.75rem', maxWidth: '160px' }}
                            value={selectedOfficer}
                            onChange={(e) => setSelectedOfficer(e.target.value)}
                          >
                            <option value="">Select officer...</option>
                            {officers.filter(o => o.role === 'OFFICER').map(o => (
                              <option key={o.id} value={o.id}>{`${o.first_name} ${o.last_name}`.trim() || o.username}</option>
                            ))}
                          </select>
                          <button className="btn btn-primary btn-sm" onClick={handleAssign}>
                            Dispatch
                          </button>
                        </div>
                      ) : ['RESOLVED', 'CLOSED', 'REJECTED'].includes(c.status) ? (
                        <span className="faint text-sm">Completed</span>
                      ) : (
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => { setAssigning(c); setSelectedOfficer(''); setActionError(''); }}
                        >
                          Assign
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Officers List */}
      <div className="card">
        <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>
          <Users size={17} /> Department Officers
        </h3>
        {officers.length === 0 ? (
          <div className="empty-state" style={{ padding: '1.5rem 0.5rem' }}>
            <p>No officers registered in your department.</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Username</th>
                  <th>Role</th>
                  <th>Contact</th>
                  <th>Department</th>
                </tr>
              </thead>
              <tbody>
                {officers.map((o) => (
                  <tr key={o.id}>
                    <td>{o.first_name ? `${o.first_name} ${o.last_name || ''}`.trim() : '—'}</td>
                    <td>{o.username}</td>
                    <td><span className="badge badge-plain">{o.role}</span></td>
                    <td>{o.phone || o.email || '—'}</td>
                    <td>{o.department_name || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default DeptHeadDashboard;
