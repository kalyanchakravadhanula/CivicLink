import React from 'react';
import { Link } from 'react-router-dom';
import { MapPin, Clock, ThumbsUp, AlertTriangle, ArrowRight, ShieldCheck } from 'lucide-react';

export const ComplaintCard = ({ complaint, onUpvote, showActions = true }) => {
  const isBreached = complaint.is_sla_breached;

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A';
    return new Date(dateStr).toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
      {/* Card Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.5rem' }}>
        <div style={{ minWidth: 0 }}>
          <span className="ticket-id">
            {complaint.ticket_number || complaint.tracking_id}
          </span>
          <h3 className="complaint-card-title">{complaint.title}</h3>
        </div>

        <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <span className={`badge badge-priority-${complaint.priority}`}>
            {complaint.priority} AI
          </span>
          <span className={`badge badge-status-${complaint.status}`}>
            {(complaint.status_display || complaint.status).replace('_', ' ')}
          </span>
        </div>
      </div>

      {/* Description (list payloads may omit it — fall back to category metadata) */}
      <p className="complaint-card-desc">
        {complaint.description || `${complaint.category_display || complaint.category || ''} — reported by ${complaint.citizen_name || 'citizen'}`}
      </p>

      {/* Metadata Row */}
      <div className="meta-row">
        <span className="meta-item">
          <MapPin size={14} color="#1565c0" />
          {complaint.location_ward ? `${complaint.location_area || ''} (${complaint.location_ward})` : (complaint.address_details || 'Location not given')}
        </span>

        <span className="meta-item">
          <ShieldCheck size={14} color="#1e7b45" />
          {complaint.department_name}
        </span>

        <span className={`meta-item ${isBreached ? 'danger' : ''}`}>
          <Clock size={14} />
          SLA: {formatDate(complaint.sla_deadline)}
          {isBreached && <AlertTriangle size={14} color="#c0392b" title="SLA Breached!" />}
        </span>
      </div>

      {/* Footer & Actions */}
      <div className="card-footer-row">
        <button
          className={`btn btn-sm ${complaint.has_user_voted ? 'btn-primary' : 'btn-secondary'}`}
          onClick={() => onUpvote && onUpvote(complaint.id)}
        >
          <ThumbsUp size={14} />
          <span>{complaint.upvotes_count || 0} Upvotes</span>
        </button>

        {showActions && (
          <Link to={`/complaints/${complaint.id}`} className="btn btn-secondary btn-sm">
            View Details <ArrowRight size={14} />
          </Link>
        )}
      </div>
    </div>
  );
};

export default ComplaintCard;
