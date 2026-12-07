import React from 'react';

/* ------------------------------------------------------------------ *
 * CivicLink brand identity
 *   mark  -> the "CL" monogram (green crescent C + navy L + civic
 *            bar-chart rising from the L baseline).
 *   full  -> mark + the "CivicLink" wordmark ("Civic" navy, "Link" green).
 * The mark accepts explicit colors so it can be rendered in a single
 * flat tone (e.g. solid white) for the hero corner watermark.
 * ------------------------------------------------------------------ */

export const CivicMark = ({ size = 34, cColor = '#1a9a56', lColor = '#168348', mono = null }) => {
  const c = mono || cColor;
  const l = mono || lColor;
  // Ascending civic bar-chart that sits on the L baseline (drawn between
  // the C mouth and the L stem). Colours alternate for depth.
  const bars = [
    { x: 19.4, y: 27.4, h: 5.4, fill: c },
    { x: 24.2, y: 24.2, h: 8.6, fill: c },
  ];
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      role="img"
      aria-label="CivicLink"
      xmlns="http://www.w3.org/2000/svg"
    >
      {/* Green crescent C — opens to the right */}
      <path
        d="M30.6 12.6 A 13.6 13.6 0 1 0 30.6 35.4"
        stroke={c}
        strokeWidth="6.2"
        strokeLinecap="round"
      />
      {/* Navy L — stem + baseline */}
      <path
        d="M31.6 12.4 V 33.4 H 41"
        stroke={l}
        strokeWidth="5.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Civic bar-chart rising from the L baseline */}
      {bars.map((b, i) => (
        <rect
          key={i}
          x={b.x}
          y={b.y}
          width="3.4"
          height={b.h}
          rx="1.3"
          fill={b.fill}
        />
      ))}
      <rect x="29" y="30.6" width="3.4" height="2.8" rx="1.1" fill={c} />
    </svg>
  );
};

export const CivicLinkLogo = ({
  size = 34,
  variant = 'full',
  tone = 'color',
  showTagline = false,
  tagline = 'City Civic Services',
}) => {
  // tone: 'color' (navy+green on light), 'light' (white text for dark bg)
  const cColor = tone === 'light' ? '#5fd39a' : '#1a9a56';
  const lColor = tone === 'light' ? '#ffffff' : '#168348';
  const wordCivic = tone === 'light' ? '#ffffff' : 'var(--cl-navy)';
  const wordLink = '#1a9a56';

  if (variant === 'mark') {
    return <CivicMark size={size} cColor={cColor} lColor={lColor} />;
  }

  return (
    <span className="cl-logo" style={{ ['--cl-size']: `${size}px` }}>
      <CivicMark size={size} cColor={cColor} lColor={lColor} />
      <span className="cl-word" style={{ color: wordCivic }}>
        Civic<span style={{ color: wordLink }}>Link</span>
        {showTagline && <span className="cl-tagline">{tagline}</span>}
      </span>
    </span>
  );
};

export default CivicLinkLogo;
