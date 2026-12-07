import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { complaintService } from '../../services/complaintService';
import { useAuth } from '../../context/AuthContext';
import { useAutoRefresh } from '../../hooks/useAutoRefresh';
import { DirectiveBox } from '../../components/common/DirectiveBox';
import {
  MapPin, Clock, ShieldCheck, CheckCircle2, AlertTriangle,
  ArrowLeft, ThumbsUp, FileText, Image as ImageIcon, CheckSquare,
  Star, Edit3, RotateCcw
} from 'lucide-react';

const formatDate = (dateStr) => {
  if (!dateStr) return 'N/A';
  return new Date(dateStr).toLocaleString('en-US', {
    year: 'numeric', month: 'short', day: 'numeric',
    hour: '2-digit', minute: '2-digit'
  });
};

export const ComplaintDetail = () => {
  const { id } = useParams();
  const { user } = useAuth();
  const [complaint, setComplaint] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Feedback (confirm & close) modal
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const [rating, setRating] = useState(5);
  const [comments, setComments] = useState('');
  const [feedbackBusy, setFeedbackBusy] = useState(false);

  // Reopen appeal
  const [reopenReason, setReopenReason] = useState('');
  const [reopenBusy, setReopenBusy] = useState(false);

  // Citizen edit (only before assignment)
  const [editOpen, setEditOpen] = useState(false);
  const [editForm, setEditForm] = useState({ title: '', description: '' });

  const [actionError, setActionError] = useState('');
  const [actionOk, setActionOk] = useState('');

  const fetchDetail = async (quiet = false) => {
    if (!quiet) setLoading(true);
    setError('');
    try {
      const data = await complaintService.getComplaintById(id);
      setComplaint(data);
    } catch (err) {
      setError(err.response?.status === 404
        ? 'Complaint not found (it may be private, or the ticket number is wrong).'
        : 'Failed to load complaint details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDetail();
  }, [id]);

  useAutoRefresh(() => fetchDetail(true));

  const isOwner = complaint && user && complaint.citizen?.id === user.id;
  const canEdit = isOwner && ['SUBMITTED', 'AI_ANALYZED'].includes(complaint?.status);
  const canClose = isOwner && ['RESOLVED', 'CITIZEN_FEEDBACK'].includes(complaint?.status);
  const canReopen = isOwner && ['RESOLVED', 'CLOSED', 'REJECTED'].includes(complaint?.status);

  const handleUpvote = async () => {
    setActionError('');
    try {
      await complaintService.toggleUpvote(complaint.id);
      fetchDetail();
    } catch (err) {
      setActionError(err.response?.data?.error || 'Failed to record your upvote.');
    }
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    setActionError('');
    try {
      await complaintService.editComplaint(complaint.id, editForm);
      setEditOpen(false);
      setActionOk('Complaint updated.');
      fetchDetail();
    } catch (err) {
      const data = err.response?.data;
      setActionError(typeof data === 'object' && data ? JSON.stringify(data) : (data || 'Edit failed.'));
    }
  };

  const handleFeedbackSubmit = async (e) => {
    e.preventDefault();
    setActionError('');
    setFeedbackBusy(true);
    try {
      await complaintService.submitFeedback(complaint.id, Number(rating), comments, Number(rating) >= 3);
      setFeedbackOpen(false);
      setActionOk('Thank you! Your confirmation has been recorded and the ticket is now closed.');
      fetchDetail();
    } catch (err) {
      const data = err.response?.data;
      setActionError(typeof data === 'object' && data ? JSON.stringify(data) : (data || 'Failed to submit feedback.'));
    } finally {
      setFeedbackBusy(false);
    }
  };

  const handleReopenSubmit = async (e) => {
    e.preventDefault();
    setActionError('');
    if (reopenReason.trim().length < 15) {
      setActionError('Appeal justification must be at least 15 characters.');
      return;
    }
    setReopenBusy(true);
    try {
      await complaintService.reopenComplaint(complaint.id, reopenReason.trim());
      setReopenReason('');
      setActionOk('Appeal submitted — the ticket has been reopened.');
      fetchDetail();
    } catch (err) {
      setActionError(err.response?.data?.error || 'Reopen failed. It may not be allowed from the current status.');
    } finally {
      setReopenBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="loading-state" role="status">
        <span className="spinner" />
        <span>Loading complaint details&hellip;</span>
      </div>
    );
  }

  if (error || !complaint) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '2.5rem', margin: '2rem auto', maxWidth: '600px' }}>
        <span className="empty-icon" style={{ background: 'var(--cl-danger-soft)', color: 'var(--cl-danger)', margin: '0 auto 0.75rem' }}>
          <AlertTriangle size={24} />
        </span>
        <p className="text-danger">{error || 'Complaint not found.'}</p>
        <Link to="/dashboard" className="btn btn-secondary mt-1">
          <ArrowLeft size={16} /> Back to Dashboard
        </Link>
      </div>
    );
  }

  const citizenName = complaint.citizen
    ? (complaint.citizen.first_name
      ? `${complaint.citizen.first_name} ${complaint.citizen.last_name || ''}`.trim()
      : complaint.citizen.username)
    : '—';
  const assignedName = complaint.assigned_officer
    ? (complaint.assigned_officer.first_name
      ? `${complaint.assigned_officer.first_name} ${complaint.assigned_officer.last_name || ''}`.trim()
      : complaint.assigned_officer.username)
    : null;

  const fieldName = complaint.assigned_field_employee
    ? `${complaint.assigned_field_employee.first_name} ${complaint.assigned_field_employee.last_name}`.trim()
      || complaint.assigned_field_employee.username
    : null;
  const canDirect = ['AUTHORITY', 'DISTRICT_AUTHORITY', 'HIGHER_AUTHORITY', 'REPRESENTATIVE',
    'MINISTER', 'DEPUTY_CM', 'CHIEF_MINISTER'].includes(user?.role)
    && !['CLOSED', 'REJECTED'].includes(complaint.status);

  const canUpvote = complaint.is_public && !isOwner && user;

  return (
    <div className="page">
      <Link to="/dashboard" className="back-link">
        <ArrowLeft size={15} /> Back to Dashboard
      </Link>

      {actionOk && (
        <div className="alert alert-success" style={{ marginBottom: 0 }}>
          <CheckCircle2 size={17} /> {actionOk}
        </div>
      )}
      {actionError && (
        <div className="alert alert-error" style={{ marginBottom: 0 }}>
          <AlertTriangle size={17} /> {actionError}
        </div>
      )}

      {/* Header */}
      <div className="card">
        <div className="card-title-row">
          <div style={{ minWidth: 0 }}>
            <span className="ticket-id">{complaint.ticket_number}</span>
            <h2 className="page-title" style={{ fontSize: '1.35rem', marginTop: '0.2rem' }}>{complaint.title}</h2>
            <p className="muted text-sm" style={{ marginTop: '0.3rem' }}>
              Filed by <strong style={{ color: 'var(--cl-text)' }}>{citizenName}</strong> on {formatDate(complaint.created_at)}
              {complaint.is_public ? ' · Public' : ' · Private'}
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
            <span className={`badge badge-priority-${complaint.priority}`}>{complaint.priority}</span>
            <span className={`badge badge-status-${complaint.status}`}>{(complaint.status_display || complaint.status).replaceAll('_', ' ')}</span>
            {complaint.is_sla_breached && (
              <span className="badge badge-breach">SLA BREACHED</span>
            )}
          </div>
        </div>

        <p style={{ color: 'var(--cl-text)', fontSize: '0.93rem', lineHeight: '1.6', marginTop: '0.4rem' }}>
          {complaint.description}
        </p>

        {/* Action row */}
        <div className="action-row">
          <button
            className={`btn ${complaint.has_user_voted ? 'btn-primary' : 'btn-secondary'}`}
            onClick={handleUpvote}
            disabled={!canUpvote}
            title={!canUpvote ? (isOwner ? 'You cannot upvote your own complaint' : 'Public complaints only') : ''}
          >
            <ThumbsUp size={16} /> {complaint.upvotes_count || 0} Upvotes
          </button>

          {canEdit && !editOpen && (
            <button className="btn btn-secondary" onClick={() => {
              setEditForm({ title: complaint.title, description: complaint.description });
              setEditOpen(true);
            }}>
              <Edit3 size={16} /> Edit My Complaint
            </button>
          )}

          {canClose && (
            <button className="btn btn-success" onClick={() => { setActionError(''); setFeedbackOpen(true); }}>
              <CheckSquare size={16} /> Confirm Resolution &amp; Close
            </button>
          )}

          {canReopen && (
            <button className="btn btn-danger" onClick={() => { setActionError(''); document.getElementById('reopen-appeal')?.scrollIntoView({ behavior: 'smooth' }); }}>
              <RotateCcw size={16} /> Appeal (Reopen)
            </button>
          )}
        </div>

        {/* Citizen edit form */}
        {editOpen && canEdit && (
          <form onSubmit={handleEditSubmit} style={{ marginTop: '1rem', borderTop: '1px solid var(--cl-border)', paddingTop: '1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">Title</label>
              <input className="form-control" value={editForm.title} onChange={(e) => setEditForm({ ...editForm, title: e.target.value })} required />
            </div>
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">Description</label>
              <textarea className="form-control" rows={4} value={editForm.description} onChange={(e) => setEditForm({ ...editForm, description: e.target.value })} required />
            </div>
            <div style={{ display: 'flex', gap: '0.75rem' }}>
              <button type="submit" className="btn btn-primary">Save Changes</button>
              <button type="button" className="btn btn-secondary" onClick={() => setEditOpen(false)}>Cancel</button>
            </div>
          </form>
        )}

        {/* Reopen appeal form */}
        {canReopen && (
          <form id="reopen-appeal" onSubmit={handleReopenSubmit} style={{ marginTop: '1rem', borderTop: '1px solid var(--cl-border)', paddingTop: '1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <label className="form-label">Appeal justification (min 15 characters — why should this be reopened?)</label>
            <textarea
              className="form-control"
              rows={3}
              value={reopenReason}
              onChange={(e) => setReopenReason(e.target.value)}
              placeholder="e.g. The pothole was filled but collapsed again after rain..."
            />
            <div>
              <button type="submit" className="btn btn-danger" disabled={reopenBusy}>
                {reopenBusy ? 'Submitting...' : 'Submit Appeal'}
              </button>
            </div>
          </form>
        )}
      </div>

      {canDirect && <DirectiveBox complaintId={complaint.id} onSent={() => fetchDetail(true)} />}

      {/* Details grid */}
      <div className="card-grid-3">
        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>
            <FileText size={17} /> Details
          </h3>
          <div className="detail-list">
            <div className="detail-row">
              <span className="detail-label">Category</span>
              <span className="detail-value">{complaint.category_display || complaint.category}</span>
            </div>
            <div className="detail-row">
              <span className="detail-label">Department</span>
              <span className="detail-value">{complaint.department?.name || complaint.ai_suggested_department?.name || 'Unassigned'}</span>
            </div>
            <div className="detail-row">
              <span className="detail-label">Assigned To</span>
              <span className="detail-value">{assignedName || 'Not yet assigned'}</span>
            </div>
            <div className="detail-row">
              <span className="detail-label">Field Worker</span>
              <span className="detail-value">{fieldName || 'Not yet assigned'}</span>
            </div>
            <div className="detail-row">
              <span className="detail-label">SLA Deadline</span>
              <span className={`detail-value ${complaint.is_sla_breached ? 'danger' : ''}`}>
                <Clock size={13} style={{ verticalAlign: 'middle' }} /> {formatDate(complaint.sla_deadline)}
              </span>
            </div>
            <div className="detail-row">
              <span className="detail-label">Location</span>
              <span className="detail-value">
                <MapPin size={13} style={{ verticalAlign: 'middle' }} />{' '}
                {[complaint.address_details, complaint.location
                  && `${complaint.location.area}, ${complaint.location.city}`]
                  .filter(Boolean).join(' - ') || 'Location not given'}
              </span>
            </div>
            {complaint.resolution_summary && (
              <div className="detail-row">
                <span className="detail-label">Resolution</span>
                <span className="detail-value success" style={{ textAlign: 'right' }}>{complaint.resolution_summary}</span>
              </div>
            )}
            {typeof complaint.ai_confidence_score === 'number' && (
              <div className="detail-row">
                <span className="detail-label">AI Triage Confidence</span>
                <span className="detail-value">{Math.round(complaint.ai_confidence_score * 100)}%</span>
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <h3 className="card-title" style={{ marginBottom: '1rem' }}>
            <ImageIcon size={17} /> Evidence Photos
          </h3>
          {(complaint.evidence_files || []).length === 0 ? (
            <div className="empty-state" style={{ padding: '1.5rem 0.5rem' }}>
              <p>No evidence images uploaded yet.</p>
            </div>
          ) : (
            <div className="evidence-grid">
              {complaint.evidence_files.map((file) => (
                <a key={file.id} href={file.image_url || file.image} target="_blank" rel="noreferrer">
                  <img
                    className="evidence-thumb"
                    src={file.image_url || file.image}
                    alt={file.caption || file.evidence_type}
                  />
                  <div className="evidence-type">{file.evidence_type}</div>
                </a>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Activity timeline */}
      <div className="card">
        <h3 className="card-title" style={{ marginBottom: '1rem' }}>
          <ShieldCheck size={17} /> Activity Timeline
        </h3>
        {(complaint.timeline || []).length === 0 ? (
          <div className="empty-state" style={{ padding: '1.5rem 0.5rem' }}>
            <p>No status changes recorded yet.</p>
          </div>
        ) : (
          <div className="timeline">
            {[...complaint.timeline].reverse().map((entry) => (
              <div key={entry.id} className="timeline-item">
                <CheckCircle2 size={16} className="timeline-icon" />
                <div>
                  <span className="timeline-actor">
                    <strong>{entry.actor_name || 'System'}</strong>{' '}
                    {entry.status_from === entry.status_to ? (
                      'added an update'
                    ) : (
                      <>
                        moved it {entry.status_from ? `from ${entry.status_from.replaceAll('_', ' ')}` : ''} to{' '}
                        <span className="timeline-state">{(entry.status_to || '').replaceAll('_', ' ')}</span>
                      </>
                    )}
                  </span>
                  <div className="timeline-meta">
                    {formatDate(entry.created_at)}{entry.remarks ? ` — ${entry.remarks}` : ''}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Feedback modal */}
      {feedbackOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <h3 style={{ marginBottom: '0.4rem' }}>Confirm Resolution</h3>
            <p className="muted text-sm" style={{ marginBottom: '1rem' }}>
              Your confirmation closes this ticket. Please rate the service.
            </p>

            {actionError && (
              <div className="alert alert-error" style={{ fontSize: '0.8rem' }}>
                {actionError}
              </div>
            )}

            <form onSubmit={handleFeedbackSubmit}>
              <div style={{ display: 'flex', gap: '0.4rem', marginBottom: '1rem', justifyContent: 'center' }}>
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    type="button"
                    className="star-btn"
                    onClick={() => setRating(n)}
                    aria-label={`Rate ${n}`}
                  >
                    <Star size={28} color="#e8a317" fill={n <= rating ? '#e8a317' : 'transparent'} />
                  </button>
                ))}
              </div>
              <div className="form-group">
                <label className="form-label">Comments (optional)</label>
                <textarea className="form-control" rows={3} value={comments} onChange={(e) => setComments(e.target.value)} placeholder="How was the resolution?" />
              </div>
              <div className="modal-actions" style={{ marginTop: '0.5rem' }}>
                <button type="submit" className="btn btn-success" style={{ flex: 1 }} disabled={feedbackBusy}>
                  {feedbackBusy ? (
                    <><span className="spinner spinner-sm" /> Submitting...</>
                  ) : (
                    'Confirm & Close Ticket'
                  )}
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => setFeedbackOpen(false)}>Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default ComplaintDetail;
