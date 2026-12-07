import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  FilePlus,
  ListFilter,
  LayoutGrid,
  UserPlus,
  Building2,
  FileText,
  CheckCircle,
  Clock,
  AlertCircle,
  MapPin,
  ArrowRight,
  BarChart3,
  RefreshCw,
  Sparkles,
  ShieldCheck,
  Users,
  ChevronRight,
  Gauge,
} from 'lucide-react';

import { complaintService } from '../../services/complaintService';
import { useAuth } from '../../context/AuthContext';
import hussainSagarStatue from '../../assets/images/hussain-sagar-statue.png';
import { CivicMark } from '../../components/common/CivicLinkLogo';
import { HeroSlideshow } from '../../components/common/HeroSlideshow';

/* ------------------------------------------------------------------
 * CivicLink — Public Homepage
 * Existing services and routes are retained.
 * ------------------------------------------------------------------ */

const FEATURES = [
  {
    icon: FileText,
    title: 'Report Issues',
    desc: 'Share civic problems in your area',
  },
  {
    icon: MapPin,
    title: 'Track Progress',
    desc: 'Follow complaint status updates',
  },
  {
    icon: Sparkles,
    title: 'Build Cleaner',
    desc: 'Better sanitation, cleaner surroundings',
  },
  {
    icon: ShieldCheck,
    title: 'Safer Communities',
    desc: 'Stronger, safer neighbourhoods',
  },
  {
    icon: Users,
    title: 'Stronger Cities',
    desc: 'Powered by people, for people',
  },
];

const PULSE_TILES = [
  {
    icon: FileText,
    color: 'green',
    valueKey: 'total_complaints',
    label: 'Total Complaints',
    getSub: () => 'All time',
  },
  {
    icon: CheckCircle,
    color: 'blue',
    valueKey: 'resolved_complaints',
    label: 'Resolved',
    getSub: (pulse) =>
      pulse?.resolution_rate != null
        ? `${pulse.resolution_rate}% resolution rate`
        : '',
  },
  {
    icon: Clock,
    color: 'amber',
    valueKey: 'active_complaints',
    label: 'In Progress',
    getSub: (pulse) => {
      const total = Number(pulse?.total_complaints ?? 0);
      const active = Number(pulse?.active_complaints ?? 0);

      return total > 0
        ? `${((active / total) * 100).toFixed(1)}% of all complaints`
        : '';
    },
  },
  {
    icon: AlertCircle,
    color: 'red',
    valueKey: 'sla_breached_count',
    label: 'Overdue',
    getSub: () => 'SLA breached',
  },
];

export const PublicHome = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [pulse, setPulse] = useState(null);
  const [pulseLoading, setPulseLoading] = useState(true);
  const [pulseError, setPulseError] = useState('');

  const [trackQuery, setTrackQuery] = useState('');
  const [trackHint, setTrackHint] = useState('');

  const trackInputRef = useRef(null);

  const fetchPulse = useCallback(async () => {
    setPulseLoading(true);
    setPulseError('');

    try {
      const data = await complaintService.getCityPulse();
      setPulse(data);
    } catch {
      setPulseError(
        'City statistics are temporarily unavailable. Please try again.'
      );
    } finally {
      setPulseLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchPulse();
  }, [fetchPulse]);

  const handleTrack = (event) => {
    event.preventDefault();

    const query = trackQuery.trim();

    if (!query) {
      setTrackHint('Enter your complaint ID to continue.');
      trackInputRef.current?.focus();
      return;
    }

    if (!user) {
      navigate('/login');
      return;
    }

    if (/^\d+$/.test(query)) {
      navigate(`/complaints/${encodeURIComponent(query)}`);
    } else {
      navigate('/my-complaints');
    }
  };

  const quickActions = user
    ? [
        {
          icon: FilePlus,
          title: 'File New Complaint',
          desc: 'Report a civic issue',
          to: '/create-complaint',
        },
        {
          icon: ListFilter,
          title: 'View My Complaints',
          desc: 'Review your complaint history',
          to: '/dashboard',
        },
        {
          icon: Building2,
          title: 'Find Your Department',
          desc: 'Find the relevant department',
          to: '/services',
        },
        {
          icon: LayoutGrid,
          title: 'City Services',
          desc: 'Explore available services',
          to: '/services',
        },
      ]
    : [
        {
          icon: UserPlus,
          title: 'Register as a Citizen',
          desc: 'Create an account to report issues',
          to: '/register',
        },
        {
          icon: ListFilter,
          title: 'View My Complaints',
          desc: 'Sign in to see your complaints',
          to: '/login',
        },
        {
          icon: Building2,
          title: 'Find Your Department',
          desc: 'Find the relevant department',
          to: '/services',
        },
        {
          icon: LayoutGrid,
          title: 'City Services',
          desc: 'Explore available services',
          to: '/services',
        },
      ];

  return (
    <main className="public-home">
      {/* ============================================================
          HERO
          ============================================================ */}
      <section className="hero">
        <HeroSlideshow />

        <div className="hero-scrim" aria-hidden="true" />

        {/* Decorative brand mark */}
        <div className="hero-watermark" aria-hidden="true">
          <CivicMark size={48} mono="#ffffff" />
        </div>

        <div className="hero-inner">
          <h1 className="hero-title">
            A Smarter Way to Build a
            <span className="accent">
              Cleaner, Safer, and Stronger Cities
            </span>
          </h1>

          <p className="hero-sub">
            Report civic issues, track progress, and help make your
            city a better place — together.
          </p>

          <form
            className="hero-track"
            onSubmit={handleTrack}
            role="search"
          >
            <MapPin
              className="hero-track-icon"
              size={20}
              aria-hidden="true"
            />

            <input
              ref={trackInputRef}
              type="search"
              value={trackQuery}
              onChange={(event) => {
                setTrackQuery(event.target.value);
                setTrackHint('');
              }}
              placeholder="Enter a complaint ID or search civic services"
              aria-label="Complaint ID or civic service"
              aria-describedby="hero-track-hint"
            />

            <button type="submit" className="btn btn-primary">
              Track Complaint
              <ArrowRight size={17} aria-hidden="true" />
            </button>
          </form>

          <p
            id="hero-track-hint"
            className={`track-hint${trackHint ? ' error' : ''}`}
            role={trackHint ? 'alert' : undefined}
          >
            {trackHint ||
              (user
                ? 'Enter a complaint ID to view its status.'
                : 'Sign in to access your complaint details.')}
          </p>
        </div>

        {/* Five civic pillars */}
        <div className="feature-strip">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="feature-item">
              <span className="feature-icon">
                <Icon size={20} aria-hidden="true" />
              </span>

              <div className="feature-copy">
                <div className="feature-title">{title}</div>
                <div className="feature-desc">{desc}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ============================================================
          CITY PULSE, PROMOTION, QUICK ACTIONS
          ============================================================ */}
      <section className="pulse-row">
        {/* City statistics */}
        <section className="card city-pulse-card">
          <h2 className="card-title">
            <span className="service-icon">
              <BarChart3 size={18} aria-hidden="true" />
            </span>
            City Pulse
          </h2>

          <p className="pulse-sub">
            Insights into your city's civic services
          </p>

          {pulseError ? (
            <div className="alert alert-error">
              <AlertCircle size={17} aria-hidden="true" />

              <div className="pulse-error-content">
                <p>{pulseError}</p>

                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={fetchPulse}
                  disabled={pulseLoading}
                >
                  <RefreshCw
                    size={14}
                    aria-hidden="true"
                  />
                  {pulseLoading ? 'Loading…' : 'Retry'}
                </button>
              </div>
            </div>
          ) : (
            <div className="pulse-stats">
              {PULSE_TILES.map(
                ({ icon: Icon, color, valueKey, label, getSub }) => {
                  const value = pulse?.[valueKey];
                  const sub = getSub(pulse);

                  return (
                    <div key={label} className="pulse-tile">
                      <span
                        className={`pulse-tile-icon pulse-tile-icon--${color}`}
                      >
                        <Icon size={18} aria-hidden="true" />
                      </span>

                      <div className="pulse-tile-content">
                        <div className="pulse-value">
                          {pulseLoading
                            ? '—'
                            : value ?? '—'}
                        </div>

                        <div className="pulse-label">
                          {label}
                        </div>

                        {sub && (
                          <div className="pulse-tile-sub">
                            {pulseLoading ? 'Loading…' : sub}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                }
              )}
            </div>
          )}
        </section>

        {/* Promotional banner */}
        <section className="promo-banner">
          <img
            className="promo-img"
            src={hussainSagarStatue}
            alt="Buddha statue at Hussain Sagar Lake in Hyderabad at dusk"
            onError={(event) => {
              event.currentTarget.style.display = 'none';
            }}
          />

          <div className="promo-overlay" aria-hidden="true" />

          <div className="promo-copy">
            <span className="promo-eyebrow">
              CIVIC ACTION, MADE VISIBLE
            </span>

            <h2 className="promo-title">
              Together for a Cleaner, Greener City
            </h2>

            <p className="promo-sub">
              Small actions. Big change.
            </p>

            <Link to="/about" className="btn btn-primary btn-sm">
              Learn More
              <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </div>
        </section>

        {/* Quick actions */}
        <section className="card quick-actions-card">
          <h2 className="card-title">
            <span className="service-icon">
              <Gauge size={18} aria-hidden="true" />
            </span>
            Quick Actions
          </h2>

          <div className="qa-list">
            {quickActions.map(({ icon: Icon, title, desc, to }) => (
              <Link
                key={title}
                to={to}
                className="qa-item"
              >
                <span className="qa-icon">
                  <Icon size={17} aria-hidden="true" />
                </span>

                <span className="qa-copy">
                  <span className="qa-title">{title}</span>
                  <span className="qa-desc">{desc}</span>
                </span>

                <ChevronRight
                  size={17}
                  className="qa-chevron"
                  aria-hidden="true"
                />
              </Link>
            ))}
          </div>
        </section>
      </section>

      {/* ============================================================
          ADDITIONAL HOMEPAGE CONTENT — existing sections above remain intact
          ============================================================ */}
      <section className="home-extra-section home-how-section" aria-labelledby="home-how-title">
        <div className="home-extra-inner">
          <div className="home-section-heading">
            <span className="home-section-eyebrow">A SIMPLE, TRANSPARENT PROCESS</span>
            <h2 id="home-how-title">From reporting to resolution</h2>
            <p>Make a civic concern visible, follow its progress, and stay informed at every step.</p>
          </div>

          <div className="home-steps-grid">
            <article className="home-step-card">
              <span className="home-step-number">01</span>
              <span className="home-step-icon"><FilePlus size={23} aria-hidden="true" /></span>
              <h3>Report an issue</h3>
              <p>Describe the problem, add its location, and include photos when useful.</p>
            </article>
            <article className="home-step-card">
              <span className="home-step-number">02</span>
              <span className="home-step-icon"><ListFilter size={23} aria-hidden="true" /></span>
              <h3>Follow progress</h3>
              <p>Use your complaint details to check updates and see the current status.</p>
            </article>
            <article className="home-step-card">
              <span className="home-step-number">03</span>
              <span className="home-step-icon"><CheckCircle size={23} aria-hidden="true" /></span>
              <h3>Stay informed</h3>
              <p>Review progress and resolution information as it becomes available.</p>
            </article>
          </div>
        </div>
      </section>

      <section className="home-extra-section home-services-section" aria-labelledby="home-services-title">
        <div className="home-extra-inner">
          <div className="home-section-heading home-section-heading--split">
            <div>
              <span className="home-section-eyebrow">CIVIC SERVICES</span>
              <h2 id="home-services-title">What would you like to improve?</h2>
            </div>
            <p>Explore common civic concerns and use CivicLink to report an issue or find the right service.</p>
          </div>

          <div className="home-service-grid">
            <Link to="/services" className="home-service-card">
              <span className="home-service-icon"><Building2 size={22} aria-hidden="true" /></span>
              <span><strong>Roads & infrastructure</strong><small>Road damage and public infrastructure concerns</small></span>
              <ChevronRight size={19} aria-hidden="true" />
            </Link>
            <Link to="/services" className="home-service-card">
              <span className="home-service-icon"><Sparkles size={22} aria-hidden="true" /></span>
              <span><strong>Sanitation & waste</strong><small>Cleanliness and waste-management concerns</small></span>
              <ChevronRight size={19} aria-hidden="true" />
            </Link>
            <Link to="/services" className="home-service-card">
              <span className="home-service-icon"><MapPin size={22} aria-hidden="true" /></span>
              <span><strong>Public spaces</strong><small>Issues affecting shared neighbourhood spaces</small></span>
              <ChevronRight size={19} aria-hidden="true" />
            </Link>
            <Link to="/services" className="home-service-card">
              <span className="home-service-icon"><ShieldCheck size={22} aria-hidden="true" /></span>
              <span><strong>Community safety</strong><small>Help bring local civic concerns to attention</small></span>
              <ChevronRight size={19} aria-hidden="true" />
            </Link>
          </div>
          <div className="home-services-action">
            <Link to="/services" className="btn btn-secondary">Explore City Services <ArrowRight size={17} aria-hidden="true" /></Link>
          </div>
        </div>
      </section>

      <section className="home-community-cta" aria-labelledby="home-cta-title">
        <div className="home-community-cta__content">
          <span className="home-section-eyebrow">YOUR VOICE MATTERS</span>
          <h2 id="home-cta-title">A better city starts with being heard.</h2>
          <p>Raise a civic concern, follow the updates, and help make local services more responsive.</p>
          <div className="home-community-cta__actions">
            <Link to={user ? '/create-complaint' : '/register'} className="btn btn-primary">
              {user ? 'Report a Civic Issue' : 'Get Started'} <ArrowRight size={17} aria-hidden="true" />
            </Link>
            <Link to="/about" className="btn btn-secondary home-learn-button">Learn about CivicLink <ChevronRight size={17} aria-hidden="true" /></Link>
          </div>
        </div>
        <div className="home-community-cta__mark" aria-hidden="true"><CivicMark size={104} mono="#ffffff" /></div>
      </section>
    </main>
  );
};

export default PublicHome;