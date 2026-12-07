import { useEffect, useRef } from 'react';

// Re-runs `refresh` quietly every few seconds (and when the tab regains focus)
// so work done by another role appears without reloading the page.
export const useAutoRefresh = (refresh, ms = 8000) => {
  const latest = useRef(refresh);
  latest.current = refresh;
  useEffect(() => {
    const run = () => { if (!document.hidden) latest.current(true); };
    const timer = setInterval(run, ms);
    window.addEventListener('focus', run);
    return () => { clearInterval(timer); window.removeEventListener('focus', run); };
  }, [ms]);
};
