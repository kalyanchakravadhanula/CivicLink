import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useAutoRefresh } from '../../hooks/useAutoRefresh';
import { fetchStaffMembers } from '../../api/auth';
import { complaintService } from '../../services/complaintService';
import { MetricCard } from '../../components/cards/MetricCard';
import { ComplaintCard } from '../../components/cards/ComplaintCard';
import { CheckCircle2, AlertTriangle, Clock, Upload, XCircle, CheckSquare, ClipboardList } from 'lucide-react';

// Officer action terminal: the backend scopes an officer's queue to their own
// department (+ untriaged) and their own assignments; here we further refine
// to complaints assigned to this officer.
export const OfficerDashboard = () => {
  const { user } = useAuth();
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [rejectModalOpen, setRejectModalOpen] = useState(false);
  const [selectedTicketId, setSelectedTicketId] = useState(null);
  const [rejectionReason, setRejectionReason] = useState('');
  const [resolutionNotes, setResolutionNotes] = useState({});
  const [actionError, setActionError] = useState('');

  const [workers, setWorkers] = useState([]);

  const fetchAssignedTickets = async (quiet = false) => {
    if (!quiet) setLoading(true);
    try {
      const data = await complaintService.getComplaints();
      const list = data.results || data;
      setTickets(list.filter(t => t.assigned_officer === user?.id));
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAssignedTickets();
    fetchStaffMembers(user?.department, 'FIELD_EMPLOYEE').then(setWorkers).catch(console.error);
  }, []);

  useAutoRefresh(fetchAssignedTickets);

  const handleSendWorker = async (ticketId, workerId) => {
    if (!workerId) return;
    try {
      await complaintService.assignFieldEmployee(ticketId, Number(workerId));
      fetchAssignedTickets(true);
    } catch (err) {
      alert(err.response?.data?.error || 'Could not assign the field worker.');
    }
  };

  const handleAccept = async (id) => {
    try {
      await complaintService.acceptComplaint(id);
      fetchAssignedTickets();
    } catch (err) {
      alert(err.response?.data?.error || 'Failed to accept ticket.');
    }
  };

  const handleOpenRejectModal = (id) => {
    setSelectedTicketId(id);
    setRejectionReason('');
    setActionError('');
    setRejectModalOpen(true);
  };

  const handleRejectSubmit = async (e) => {
    e.preventDefault();
    setActionError('');
    if (rejectionReason.length < 15) {
      setActionError('Rejection justification must be at least 15 characters.');
      return;
    }

    try {
      await complaintService.rejectComplaint(selectedTicketId, rejectionReason);
      setRejectModalOpen(false);
      fetchAssignedTickets();
    } catch (err) {
      setActionError(err.response?.data?.error || 'Failed to reject complaint.');
    }
  };

  const handleUploadProof = async (ticket, file) => {
    if (!file) {
      alert('Please select an image file as resolution proof.');
      return;
    }
    try {
      await complaintService.uploadResolutionProof(ticket.id, [file]);
      fetchAssignedTickets();
      alert('Resolution proof photo uploaded successfully!');
    } catch (err) {
      alert(err.response?.data?.error || 'Failed to upload resolution proof.');
    }
  };

  const handleResolveSubmit = async (ticket) => {
    try {
      await complaintService.resolveComplaint(ticket.id, resolutionNotes[ticket.id] || 'Work completed and verified on site.');
      fetchAssignedTickets();
      alert('Complaint flagged as RESOLVED successfully!');
    } catch (err) {
      alert(err.response?.data?.error || 'Failed to resolve complaint.');
    }
  };

  const assignedCount = tickets.length;
  const highPriorityCount = tickets.filter(t => t.priority === 'CRITICAL' || t.priority === 'HIGH').length;
  const pendingClosureCount = tickets.filter(t => ['IN_PROGRESS', 'ASSIGNED', 'FIELD_WORK'].includes(t.status)).length;

  // Real MTTR computed from this officer's resolved tickets (no hardcoded data)
  const resolvedDurations = tickets
    .filter(t => t.status === 'RESOLVED' && t.resolution_date && t.created_at)
    .map(t => (new Date(t.resolution_date) - new Date(t.created_at)) / 36e5);
  const avgMttr = resolvedDurations.length
    ? `${(resolvedDurations.reduce((a, b) => a + b, 0) / resolvedDurations.length).toFixed(1)} hrs`
    : '—';

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h2 className="page-title">Officer Action Terminal</h2>
          <p className="page-sub">
            Officer: <strong style={{ color: 'var(--cl-text)' }}>{user?.first_name || user?.username}</strong>
            {' '}&middot;{' '}Department: <strong style={{ color: 'var(--cl-text)' }}>{user?.department_name || 'Unassigned'}</strong>
          </p>
        </div>
      </div>

      {/* Metric Cards (all values derived from real ticket data) */}
      <div className="kpi-grid">
        <MetricCard title="Assigned Complaints" value={assignedCount} subtitle="Tickets assigned to you" icon={CheckCircle2} color="#1565c0" />
        <MetricCard title="High Priority Work Items" value={highPriorityCount} subtitle="Critical & High emergency tickets" icon={AlertTriangle} color="#c05621" />
        <MetricCard title="Open Work Items" value={pendingClosureCount} subtitle="Awaiting completion" icon={Clock} color="#9a5b00" />
        <MetricCard title="Avg Resolution Time" value={avgMttr} subtitle="Mean over your resolved tickets" icon={CheckSquare} color="#1e7b45" />
      </div>

      {/* Priority-Sorted Complaint List */}
      <div>
        <h3 className="card-title" style={{ marginBottom: '0.9rem' }}>
          <ClipboardList size={18} /> Assigned Work Queue
        </h3>

        {loading ? (
          <div className="loading-state" role="status">
            <span className="spinner" />
            <span>Loading work items&hellip;</span>
          </div>
        ) : tickets.length === 0 ? (
          <div className="card">
            <div className="empty-state">
              <span className="empty-icon"><ClipboardList size={24} /></span>
              <p>No assigned tickets in your active queue.</p>
            </div>
          </div>
        ) : (
          <div className="stack">
            {tickets.map((ticket) => (
              <div key={ticket.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                <ComplaintCard complaint={ticket} showActions={false} />

                {/* Direct Action Control Panel */}
                <div className="action-row" style={{ marginTop: 0 }}>
                  {ticket.status === 'ASSIGNED' && (
                    <>
                      <button className="btn btn-primary" onClick={() => handleAccept(ticket.id)}>
                        <CheckCircle2 size={16} /> Accept Assignment
                      </button>
                      <button className="btn btn-danger" onClick={() => handleOpenRejectModal(ticket.id)}>
                        <XCircle size={16} /> Reject Assignment
                      </button>
                    </>
                  )}

                  {['IN_PROGRESS', 'ASSIGNED', 'FIELD_WORK', 'REOPENED', 'ESCALATED'].includes(ticket.status) && (
                    <select className="form-control" style={{ maxWidth: '260px' }}
                      aria-label={`Field worker for ${ticket.ticket_number}`}
                      value={ticket.assigned_field_employee || ''}
                      onChange={(e) => handleSendWorker(ticket.id, e.target.value)}>
                      <option value="">Send field worker...</option>
                      {workers.map((w) => (
                        <option key={w.id} value={w.id}>{`${w.first_name} ${w.last_name}`.trim() || w.username}</option>
                      ))}
                    </select>
                  )}

                  <Link className="btn btn-secondary" to={`/complaints/${ticket.id}`}>View Details</Link>

                  {['IN_PROGRESS', 'ASSIGNED', 'FIELD_WORK'].includes(ticket.status) && (
                    <>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flex: 1, minWidth: '240px' }}>
                        <input
                          type="text"
                          className="form-control"
                          style={{ padding: '0.4rem 0.7rem', fontSize: '0.8rem' }}
                          placeholder="Resolution notes (shown to citizen)"
                          value={resolutionNotes[ticket.id] || ''}
                          onChange={(e) => setResolutionNotes({ ...resolutionNotes, [ticket.id]: e.target.value })}
                        />
                        <label className="btn btn-secondary" style={{ cursor: 'pointer', whiteSpace: 'nowrap' }}>
                          <Upload size={15} /> Proof Photo
                          <input type="file" accept="image/*" style={{ display: 'none' }} onChange={(e) => handleUploadProof(ticket, e.target.files?.[0])} />
                        </label>
                      </div>

                      <button className="btn btn-success" onClick={() => handleResolveSubmit(ticket)}>
                        <CheckSquare size={16} /> Flag as RESOLVED
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Rejection Modal with 15+ Character Validation */}
      {rejectModalOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <h3 style={{ marginBottom: '0.5rem' }}>Rejection Justification</h3>
            <p className="muted text-sm" style={{ marginBottom: '1rem' }}>
              Provide explanatory text justification (minimum 15 characters) for rejecting this complaint.
            </p>

            {actionError && (
              <div className="alert alert-error" style={{ fontSize: '0.8rem' }}>
                {actionError}
              </div>
            )}

            <form onSubmit={handleRejectSubmit}>
              <textarea
                className="form-control"
                rows={4}
                placeholder="Enter justification note (min 15 characters)..."
                value={rejectionReason}
                onChange={(e) => setRejectionReason(e.target.value)}
                required
              />

              <div className="modal-actions">
                <button type="submit" className="btn btn-danger" style={{ flex: 1 }}>
                  Submit Rejection
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => setRejectModalOpen(false)}>
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default OfficerDashboard;
