import React from 'react';
import { Link } from 'react-router-dom';
import { SubPageBanner } from '../../components/common/SubPageBanner';
import {
  Users, Camera, ShieldCheck, ClipboardList, HeartHandshake, Landmark, ArrowRight
} from 'lucide-react';

const STEPS = [
  { icon: Users,         title: 'Register or sign in', desc: 'Create a citizen account in a minute, or sign in to your role-based portal.' },
  { icon: Camera,        title: 'Report with evidence', desc: 'Describe the issue, drop a GPS location and attach photos of the problem.' },
  { icon: ShieldCheck,   title: 'AI triage & assignment', desc: 'The complaint is auto-classified for priority and routed to the right department.' },
  { icon: ClipboardList, title: 'Track to resolution', desc: 'Follow the live status timeline, then confirm and rate the resolution.' }
];

const ROLES = ['Citizens', 'Field Employees', 'Officers', 'Department Heads', 'Executive Authorities'];

// About page: what CivicLink is, who it serves and how a ticket flows.
export const About = () => (
  <div>
    <SubPageBanner
      eyebrow="About"
      title="About CivicLink"
      sub="An AI-assisted municipal management platform connecting citizens, field staff, department heads and executive authorities on one transparent workflow."
    />

    <section className="section">
      <div className="section-inner">
        <div className="section-head">
          <p className="section-sub" style={{ marginTop: 0 }}>
            CivicLink takes a civic issue from the first report all the way to a
            verified, citizen-confirmed resolution. Every ticket is visible,
            tracked against an SLA and auditable end to end.
          </p>
          <p className="section-sub" style={{ marginTop: '0.6rem' }}>
            Built on Django, DRF and React, it demonstrates production-grade
            civic-technology practice: role-based access control, real-time
            notifications, SLA tracking, executive analytics and explainable AI
            triage.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
          {ROLES.map((r) => (
            <span key={r} className="badge badge-plain" style={{ fontSize: '0.74rem', padding: '0.35rem 0.8rem' }}>
              <HeartHandshake size={13} /> {r}
            </span>
          ))}
        </div>

        <div style={{ marginTop: '1.6rem' }}>
          <Link to="/register" className="btn btn-primary">
            <Landmark size={16} /> Get started today <ArrowRight size={16} />
          </Link>
        </div>
      </div>
    </section>

    <section className="section section-alt">
      <div className="section-inner">
        <div className="section-head">
          <h2 className="section-title">How CivicLink works</h2>
          <p className="section-sub">
            A transparent, tracked workflow from the moment you report an issue
            until the ticket is confirmed closed.
          </p>
        </div>
        <div className="steps-grid">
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

export default About;
