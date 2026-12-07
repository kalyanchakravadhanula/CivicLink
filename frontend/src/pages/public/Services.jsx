import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { complaintService, COMPLAINT_CATEGORIES } from '../../services/complaintService';
import { SubPageBanner } from '../../components/common/SubPageBanner';
import {
  Construction, Trash2, Waves, Lightbulb, Droplet, HeartPulse, Trees, LayoutGrid,
  Building2, ArrowRight, AlertCircle, RefreshCw
} from 'lucide-react';

const SERVICE_CARDS = {
  POTHOLE:        { icon: Construction, desc: 'Road damage, potholes and broken pavement on public roads.' },
  GARBAGE:        { icon: Trash2,       desc: 'Uncollected waste, dumping spots and sanitation hazards.' },
  DRAINAGE:       { icon: Waves,        desc: 'Sewage overflow, clogged drains and waterlogging issues.' },
  STREETLIGHT:    { icon: Lightbulb,    desc: 'Failed streetlights and public electrical faults.' },
  WATER_SUPPLY:   { icon: Droplet,      desc: 'Leaks, shortages and contamination in water supply.' },
  PUBLIC_HEALTH:  { icon: HeartPulse,   desc: 'Public health and sanitation concerns in your ward.' },
  PARK_MAINTENANCE:{ icon: Trees,       desc: 'Damaged parks, benches and public landscaping.' },
  OTHER:          { icon: LayoutGrid,   desc: 'Any other municipal issue that needs attention.' }
};

// Services page: the reportable categories plus the live department registry.
export const Services = () => {
  const [departments, setDepartments] = useState([]);
  const [deptLoading, setDeptLoading] = useState(true);
  const [deptError, setDeptError] = useState('');

  const fetchDepartments = async () => {
    setDeptLoading(true);
    setDeptError('');
    try {
      const list = await complaintService.getDepartments();
      setDepartments(list || []);
    } catch (err) {
      setDeptError('The department registry could not be loaded.');
    } finally {
      setDeptLoading(false);
    }
  };

  useEffect(() => { fetchDepartments(); }, []);

  return (
    <div>
      <SubPageBanner
        eyebrow="City Services"
        title="Services you can report"
        sub="Every report is routed to the responsible municipal department. Choose the category that best matches the issue."
      />

      <section className="section">
        <div className="section-inner">
          <div className="service-grid">
            {COMPLAINT_CATEGORIES.map((cat) => {
              const meta = SERVICE_CARDS[cat.id] || { icon: LayoutGrid, desc: 'Municipal issue reporting.' };
              const Icon = meta.icon;
              return (
                <div key={cat.id} className="service-card">
                  <span className="service-icon"><Icon size={19} /></span>
                  <div>
                    <div className="service-name">{cat.name}</div>
                    <div className="service-desc">{meta.desc}</div>
                  </div>
                </div>
              );
            })}
          </div>

          <div style={{ marginTop: '1.5rem' }}>
            <Link to="/register" className="btn btn-primary">
              Report an issue <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </section>

      <section className="section section-alt" id="departments">
        <div className="section-inner">
          <div className="section-head">
            <h2 className="section-title">
              <Building2 size={20} style={{ verticalAlign: 'middle', marginRight: '0.4rem' }} />
              Find Your Department
            </h2>
            <p className="section-sub">
              Live from the CivicLink department registry — contacts, response
              targets and staffing for every municipal department.
            </p>
          </div>

          {deptError ? (
            <div className="card">
              <div className="empty-state">
                <span className="empty-icon"><AlertCircle size={22} /></span>
                <p>{deptError}</p>
                <button className="btn btn-secondary btn-sm" onClick={fetchDepartments}>
                  <RefreshCw size={14} /> Retry
                </button>
              </div>
            </div>
          ) : deptLoading ? (
            <div className="loading-state" role="status">
              <span className="spinner" />
              <span>Loading department registry&hellip;</span>
            </div>
          ) : departments.length === 0 ? (
            <div className="card">
              <div className="empty-state">
                <span className="empty-icon"><Building2 size={22} /></span>
                <p>No departments are published yet.</p>
              </div>
            </div>
          ) : (
            <div className="dept-grid">
              {departments.map((d) => (
                <div key={d.id} className="card dept-card">
                  <span className="dept-code">{d.code}</span>
                  <div className="dept-name">{d.name}</div>
                  <p className="dept-desc">{d.description || 'Municipal department serving the city.'}</p>
                  <div className="dept-meta">
                    {d.head_officer_name && (
                      <span><strong>Head:</strong> {d.head_officer_name}</span>
                    )}
                    <span><strong>Response target:</strong> {d.default_sla_hours}h SLA</span>
                    <span><strong>Staff:</strong> {d.staff_count} member{d.staff_count === 1 ? '' : 's'}</span>
                    {(d.contact_phone || d.contact_email) && (
                      <span><strong>Contact:</strong> {d.contact_phone || d.contact_email}</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
};

export default Services;
