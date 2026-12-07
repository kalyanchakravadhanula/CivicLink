import React from 'react';
import { SubPageBanner } from '../../components/common/SubPageBanner';
import { Bot, Phone } from 'lucide-react';

const FAQS = [
  {
    q: 'How do I file a complaint?',
    a: 'Sign in with a citizen account, open File New Complaint, pick a category, add a description, drop your GPS location and attach photos. On submission the server runs AI priority classification and department routing before the ticket enters the workflow.'
  },
  {
    q: 'How do I track my complaint?',
    a: 'Enter your complaint ID in the Track Complaint page, or open My Complaints from your portal. Every status change appears on the ticket’s activity timeline in real time.'
  },
  {
    q: 'What does the AI priority mean?',
    a: 'The classifier labels each ticket LOW, MEDIUM, HIGH or CRITICAL together with a confidence score. It is advisory — department staff can still re-route or re-prioritise a ticket.'
  },
  {
    q: 'Who resolves my complaint?',
    a: 'A department head triages the ticket and assigns an officer. Officers and field employees complete the work and upload resolution proof, after which the ticket moves to RESOLVED for your confirmation.'
  },
  {
    q: 'What if I am not satisfied with a resolution?',
    a: 'After you confirm and the ticket is closed, you can submit a reopen appeal with a written justification (minimum 15 characters) for review.'
  }
];

// Help page: frequently asked questions plus emergency helplines.
export const Help = () => (
  <div>
    <SubPageBanner
      eyebrow="Help & Support"
      title="How can we help?"
      sub="Answers to the most common questions — or ask CivicAssistant, the helper available at the bottom-right of every page."
    />

    <section className="section">
      <div className="section-inner">
        <div className="help-grid">
          <div>
            {FAQS.map((item, i) => (
              <details key={i} className="faq-item" open={i === 0}>
                <summary>{item.q}</summary>
                <div className="faq-body">{item.a}</div>
              </details>
            ))}
          </div>

          <div className="card">
            <h3 className="card-title" style={{ fontSize: '1rem', marginBottom: '0.6rem' }}>
              <Phone size={16} style={{ verticalAlign: 'middle', marginRight: '0.4rem' }} />
              Emergency Helplines
            </h3>
            <div className="helpline-row"><span className="helpline-name">Police</span><span className="helpline-num">100</span></div>
            <div className="helpline-row"><span className="helpline-name">Fire</span><span className="helpline-num">101</span></div>
            <div className="helpline-row"><span className="helpline-name">Ambulance</span><span className="helpline-num">108</span></div>
            <div className="helpline-row">
              <span className="helpline-name">Municipal guidance</span>
              <span className="helpline-num"><Bot size={12} style={{ verticalAlign: 'middle' }} /> CivicAssistant</span>
            </div>
            <p className="form-hint" style={{ marginTop: '0.75rem' }}>
              Open the assistant button at the bottom-right for SLA, process
              and service questions around the clock.
            </p>
          </div>
        </div>
      </div>
    </section>
  </div>
);

export default Help;
