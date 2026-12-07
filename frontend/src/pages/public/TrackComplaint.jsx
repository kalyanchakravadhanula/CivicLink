import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { complaintService } from '../../services/complaintService';
import { SubPageBanner } from '../../components/common/SubPageBanner';
import { MapPin, ArrowRight, Search, Camera, ShieldCheck, ClipboardList, Users } from 'lucide-react';

const STEPS = [
  { icon: Users,         title: 'Register or sign in', desc: 'Create a citizen account in a minute, or sign in to your role-based portal.' },
  { icon: Camera,        title: 'Report with evidence', desc: 'Describe the issue, drop a GPS location and attach photos of the problem.' },
  { icon: ShieldCheck,   title: 'AI triage & assignment', desc: 'The complaint is auto-classified for priority and routed to the right department.' },
  { icon: ClipboardList, title: 'Track to resolution', desc: 'Follow the live status timeline, then confirm and rate the resolution.' }
];

// Track Complaint page: a dedicated tracking bar plus how-it-works steps.
export const TrackComplaint = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [trackQuery, setTrackQuery] = useState('');
  const [trackHint, setTrackHint] = useState('');
  const trackInputRef = useRef(null);

  const handleTrack = async (e) => {
    e.preventDefault();
    const q = trackQuery.trim();
    if (!q) {
      setTrackHint('Enter your complaint ID (shown on your ticket, e.g. CLK-1A2B3C4D).');
      trackInputRef.current?.focus();
      return;
    }
    if (!user) { navigate('/login'); return; }
    if (/^\d+$/.test(q)) { navigate(`/complaints/${q}`); return; }
    try {
      // The server only returns complaints this account is allowed to see.
      const data = await complaintService.getComplaints({ search: q });
      const match = (data.results || data).find(
        (c) => c.ticket_number.toLowerCase() === q.toLowerCase()
      );
      if (match) navigate(`/complaints/${match.id}`);
      else setTrackHint('No complaint with that ID is visible to your account.');
    } catch {
      setTrackHint('Could not search right now. Please try again.');
    }
  };

  return (
    <div>
      <SubPageBanner
        eyebrow="Track Complaint"
        title="Track your complaint"
        sub="Enter your complaint ID to jump straight to its live status timeline. Every status change appears on the ticket in real time."
      />

      <section className="section">
        <div className="section-inner">
          <form className="hero-track" style={{ marginTop: 0 }} onSubmit={handleTrack} role="search">
            <span className="hero-track-icon"><MapPin size={19} /></span>
            <input
              ref={trackInputRef}
              type="text"
              value={trackQuery}
              onChange={(e) => { setTrackQuery(e.target.value); setTrackHint(''); }}
              placeholder="Enter a complaint ID to track its status..."
              aria-label="Track a complaint by ID"
            />
            <button type="submit" className="btn btn-primary">
              <Search size={16} /> Track
            </button>
          </form>
          <p className={`track-hint ${trackHint ? 'error' : ''}`}>
            {trackHint || (user
              ? 'Try a complaint ID from your dashboard.'
              : 'Sign in is required to view complaint details.')}
          </p>

          <div className="steps-grid" style={{ marginTop: '2rem' }}>
            {STEPS.map((step, idx) => {
              const Icon = step.icon;
              return (
                <div key={step.title} className="step-card">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <span className="service-icon" style={{ background: 'var(--cl-primary-soft)', color: 'var(--cl-primary)' }}>
                      <Icon size={19} />
                    </span>
                    <span className="step-num">{idx + 1}</span>
                  </div>
                  <div className="step-title mt-05">{step.title}</div>
                  <div className="step-desc">{step.desc}</div>
                </div>
              );
            })}
          </div>
        </div>
      </section>
    </div>
  );
};

export default TrackComplaint;
