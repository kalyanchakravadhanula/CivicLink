import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Lock, User as UserIcon, AlertCircle, ShieldCheck, Eye, EyeOff } from 'lucide-react';
import { CivicMark } from '../../components/common/CivicLinkLogo';

const categories = [
  { value: 'CITIZEN', label: 'Citizen', hint: 'Public account', roles: ['CITIZEN'] },
  { value: 'AUTHORITY', label: 'Senior Authority', hint: 'Leadership & oversight', roles: ['AUTHORITY','DISTRICT_AUTHORITY','HIGHER_AUTHORITY','REPRESENTATIVE','MINISTER','DEPUTY_CM','CHIEF_MINISTER'] },
  { value: 'DEPT_HEAD', label: 'Department Head', hint: 'Department operations', roles: ['DEPT_HEAD','AUTHORITY'] },
  { value: 'OFFICER', label: 'Officer / Field', hint: 'Assigned operational work', roles: ['OFFICER','FIELD_EMPLOYEE'] },
  { value: 'ADMIN', label: 'Technical Admin', hint: 'Application operations', roles: ['ADMIN'] },
];

export const Login = () => {
  const [category, setCategory] = useState('CITIZEN');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const { login, logout, loading } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const user = await login(username.trim(), password);
      const selected = categories.find((item) => item.value === category);
      if (!selected?.roles.includes(user?.role)) {
        logout();
        setError('This account does not match the selected account category. Choose the correct category and try again.');
        return;
      }
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.non_field_errors?.[0] || 'Unable to sign in. Check your credentials and account status.');
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card" style={{ maxWidth: 560 }}>
        <div className="auth-head">
          <div className="auth-icon"><CivicMark size={34} /></div>
          <h2 className="auth-title">Sign in to CivicLink</h2>
          <p className="auth-sub">One civic platform, with access tailored to your responsibilities.</p>
        </div>
        <div role="group" aria-label="Account category" className="cl-login-roles">
          {categories.map((item) => (
            <button key={item.value} type="button" aria-pressed={category === item.value}
              className={`cl-login-role ${category === item.value ? 'is-selected' : ''}`}
              onClick={() => { setCategory(item.value); setError(''); }}>
              <strong>{item.label}</strong><span>{item.hint}</span>
            </button>
          ))}
        </div>
        {category !== 'CITIZEN' && <p className="cl-login-notice"><ShieldCheck size={16} /> Staff access is provisioned by an authorized administrator. Selecting a category does not grant permissions.</p>}
        {error && <div className="alert alert-error" role="alert"><AlertCircle size={17} /> {error}</div>}
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="login-username"><UserIcon size={13} style={{ verticalAlign: 'middle', marginRight: '0.3rem' }} />Username</label>
            <input id="login-username" type="text" className="form-control" value={username}
              onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="login-password"><Lock size={13} style={{ verticalAlign: 'middle', marginRight: '0.3rem' }} />Password</label>
            <div className="cl-password-field">
              <input id="login-password" type={showPassword ? 'text' : 'password'} className="form-control" value={password}
                onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
              <button className="cl-password-toggle" type="button" onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? 'Hide password' : 'Show password'} aria-pressed={showPassword}>
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>
          <button type="submit" className="btn btn-primary btn-block" style={{ marginTop: '0.5rem' }} disabled={loading}>
            {loading ? <><span className="spinner spinner-sm" /> Signing in…</> : 'Sign In'}
          </button>
        </form>
        <p className="auth-foot">New to CivicLink? <Link to="/register">Create a citizen account</Link></p>
      </div>
      <style>{`
        .cl-password-field{position:relative;display:flex;align-items:center}
        .cl-password-field .form-control{padding-right:2.8rem}
        .cl-password-toggle{position:absolute;right:8px;top:50%;transform:translateY(-50%);display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;border:1px solid transparent;border-radius:7px;background:transparent;color:var(--cl-muted,#64736b);cursor:pointer}
        .cl-password-toggle:hover{background:var(--cl-surface-muted,#f2f6f3);color:var(--cl-primary,#158a4c)}
        .cl-password-toggle:focus-visible{outline:2px solid var(--cl-primary,#158a4c);outline-offset:2px}
        .cl-login-roles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:1rem 0 1.2rem}
        .cl-login-role{display:flex;flex-direction:column;align-items:flex-start;gap:3px;text-align:left;padding:11px 12px;border:1px solid var(--cl-border,#d8e2dc);border-radius:10px;background:var(--cl-surface,#fff);color:var(--cl-text,#172b24);cursor:pointer}
        .cl-login-role strong{font-size:.88rem}.cl-login-role span{font-size:.73rem;opacity:.78}
        .cl-login-role.is-selected{border-color:#158a4c;box-shadow:0 0 0 2px #158a4c22;background:#158a4c0b}
        .cl-login-notice{display:flex;gap:8px;align-items:flex-start;font-size:.82rem;color:var(--cl-muted,#64736b);margin:.25rem 0 1rem}
        @media(max-width:440px){.cl-login-roles{grid-template-columns:1fr}.cl-login-role{padding:10px}}
      `}</style>
    </div>
  );
};

export default Login;
