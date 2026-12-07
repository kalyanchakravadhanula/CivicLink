import React from 'react';

// Compact navy banner used at the top of the separate public pages
// (Services · Track Complaint · City Pulse · About · Help).
export const SubPageBanner = ({ eyebrow, title, sub }) => (
  <section className="public-page-hero">
    <div className="public-page-hero-inner">
      <span className="public-page-eyebrow">{eyebrow}</span>
      <h1 className="public-page-title">{title}</h1>
      {sub && <p className="public-page-sub">{sub}</p>}
    </div>
  </section>
);

export default SubPageBanner;
