import React from 'react';
import { Users, ShieldCheck, Landmark, Leaf, Globe, ChevronDown } from 'lucide-react';
import { CivicLinkLogo } from './CivicLinkLogo';

const VALUES = [
  { icon: Users, title: 'Citizen Empowerment', desc: 'Your voice matters' },
  { icon: ShieldCheck, title: 'Transparent Process', desc: 'Track every step' },
  { icon: Landmark, title: 'Efficient Governance', desc: 'Faster resolution' },
  { icon: Leaf, title: 'Cleaner & Greener', desc: 'A healthier tomorrow' }
];

// Decorative city skyline silhouette (varied bar heights).
const SKYLINE = [10, 16, 22, 14, 26, 18, 30, 20, 15, 24, 12, 28, 17, 22, 13, 19, 25, 11];

// Institutional footer shared by the public site and the application shell.
// Ends at the values + skyline slogan + language pill (no legal/credit bar).
export const Footer = () => {
  return (
    <footer className="site-footer">
      <div className="footer-main">
        <div className="footer-brand-block">
          <CivicLinkLogo size={36} variant="full" tone="light" />
          <span className="footer-tagline">Your Voice &middot; Our City &middot; A Better Tomorrow</span>
        </div>

        <div className="footer-values">
          {VALUES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="footer-value">
              <span className="footer-value-icon"><Icon size={17} /></span>
              <span className="footer-value-title">{title}</span>
              <span className="footer-value-desc">{desc}</span>
            </div>
          ))}
        </div>

        <div className="footer-end">
          <div className="footer-skyline" aria-hidden="true">
            {SKYLINE.map((h, i) => (
              <span key={i} style={{ height: `${h}px` }} />
            ))}
          </div>
          <div className="footer-slogan">Together, We Build Better Communities</div>
          <button type="button" className="lang-pill on-dark" aria-label="Select language">
            <Globe size={15} /> English <ChevronDown size={13} style={{ opacity: 0.7 }} />
          </button>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
