import React, { useState, useEffect } from 'react';
import { useAutoRefresh } from '../../hooks/useAutoRefresh';
import { Link } from 'react-router-dom';
import { complaintService } from '../../services/complaintService';
import { MetricCard } from '../../components/cards/MetricCard';
import { ComplaintCard } from '../../components/cards/ComplaintCard';
import { HeatmapView } from '../../components/charts/HeatmapView';
import { FilePlus, ListFilter, CheckCircle, ThumbsUp, MapPin, Inbox } from 'lucide-react';

export const CitizenDashboard = () => {
  const [complaints, setComplaints] = useState([]);
  const [activeTab, setActiveTab] = useState('active'); // active, history, nearby
  const [loading, setLoading] = useState(true);

  const fetchComplaints = async (quiet = false) => {
    if (!quiet) setLoading(true);
    try {
      let data = [];
      if (activeTab === 'nearby') {
        // "Nearby" is served by the public feed (view_type=public) — the
        // backend has no geo-radius filter, so we show city-wide public issues.
        data = await complaintService.getComplaints({ view_type: 'public' });
      } else {
        data = await complaintService.getComplaints();
      }
      setComplaints(data.results || data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useAutoRefresh(fetchComplaints);

  useEffect(() => {
    fetchComplaints();
  }, [activeTab]);

  const handleUpvote = async (id) => {
    try {
      await complaintService.toggleUpvote(id);
      fetchComplaints();
    } catch (err) {
      console.error(err);
    }
  };

  const ACTIVE_STATUSES = ['SUBMITTED', 'AI_ANALYZED', 'ASSIGNED', 'IN_PROGRESS', 'FIELD_WORK', 'REOPENED'];
  const DONE_STATUSES = ['RESOLVED', 'CITIZEN_FEEDBACK', 'CLOSED', 'REJECTED'];

  const activeCount = complaints.filter(c => ACTIVE_STATUSES.includes(c.status)).length;
  const resolvedCount = complaints.filter(c => DONE_STATUSES.includes(c.status)).length;
  const totalUpvoted = complaints.reduce((sum, c) => sum + (c.upvotes_count || 0), 0);

  const filteredComplaints = complaints.filter(c => {
    if (activeTab === 'active') return ACTIVE_STATUSES.includes(c.status);
    if (activeTab === 'history') return DONE_STATUSES.includes(c.status);
    return true; // public feed
  });

  return (
    <div className="page">
      {/* Header Bar Actions */}
      <div className="page-header">
        <div>
          <h2 className="page-title">Citizen Dashboard &amp; Issue Tracking</h2>
          <p className="page-sub">Report civic grievances and monitor real-time SLA resolution timelines</p>
        </div>
        <Link to="/create-complaint" className="btn btn-primary">
          <FilePlus size={17} /> File New Complaint
        </Link>
      </div>

      {/* Section 8.1 Metric Cards */}
      <div className="kpi-grid">
        <MetricCard title="Active Tracking Count" value={activeCount} subtitle="Complaints currently under resolution" icon={ListFilter} color="#1565c0" />
        <MetricCard title="Resolved Complaints Count" value={resolvedCount} subtitle="Successfully resolved by municipal teams" icon={CheckCircle} color="#1e7b45" />
        <MetricCard title="Total Upvoted Issues" value={totalUpvoted} subtitle="Community upvotes cast" icon={ThumbsUp} color="#0f6b62" />
      </div>

      {/* Main Data View - Interactive Leaflet Map */}
      <div className="card">
        <div className="card-title-row">
          <h3 className="card-title"><MapPin size={17} /> Local Complaint Geo-Markers</h3>
        </div>
        <HeatmapView hotspots={complaints} />
      </div>

      {/* Tabbed Lists */}
      <div>
        <div className="tabs">
          <button
            className={`tab-btn ${activeTab === 'active' ? 'active' : ''}`}
            onClick={() => setActiveTab('active')}
          >
            Active Complaints ({activeCount})
          </button>
          <button
            className={`tab-btn ${activeTab === 'history' ? 'active' : ''}`}
            onClick={() => setActiveTab('history')}
          >
            Past History ({resolvedCount})
          </button>
          <button
            className={`tab-btn ${activeTab === 'nearby' ? 'active' : ''}`}
            onClick={() => setActiveTab('nearby')}
          >
            Public Feed (city-wide)
          </button>
        </div>

        {loading ? (
          <div className="loading-state" role="status">
            <span className="spinner" />
            <span>Loading complaints&hellip;</span>
          </div>
        ) : filteredComplaints.length === 0 ? (
          <div className="card">
            <div className="empty-state">
              <span className="empty-icon"><Inbox size={24} /></span>
              <p>No complaints found in this category.</p>
              <Link to="/create-complaint" className="btn btn-primary btn-sm">
                <FilePlus size={14} /> File a Complaint Now
              </Link>
            </div>
          </div>
        ) : (
          <div className="card-grid">
            {filteredComplaints.map((item) => (
              <ComplaintCard key={item.id} complaint={item} onUpvote={handleUpvote} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default CitizenDashboard;
