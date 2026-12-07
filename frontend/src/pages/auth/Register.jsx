import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { UserPlus, AlertCircle, Eye, EyeOff } from 'lucide-react';
import { CivicMark } from '../../components/common/CivicLinkLogo';

// Public self-registration always creates a CITIZEN account (enforced by the
// backend). Staff/admin accounts are provisioned by administrators only.
export const Register = () => {
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    confirm_password: '',
    first_name: '',
    last_name: '',
    phone: '',
    address: ''
  });
  const [error, setError] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (formData.password !== formData.confirm_password) {
      setError('Passwords do not match.');
      return;
    }
    if (formData.password.length < 6) {
      setError('Password must be at least 6 characters.');
      return;
    }

    setSubmitting(true);
    try {
      const payload = { ...formData };
      Object.keys(payload).forEach((k) => {
        if (payload[k] === '') delete payload[k];
      });
      await register(payload);
      navigate('/login');
    } catch (err) {
      const data = err.response?.data;
      if (data) {
        const msg = typeof data === 'object' ? JSON.stringify(data) : data;
        setError(msg);
      } else {
        setError('Registration failed. Please check inputs.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card wide">
        <div className="auth-head">
          <div className="auth-icon"><CivicMark size={30} /></div>
          <h2 className="auth-title" style={{ fontSize: '1.25rem' }}>Create Citizen Account</h2>
          <p className="auth-sub">Register to report and track civic complaints</p>
        </div>

        {error && (
          <div className="alert alert-error">
            <AlertCircle size={17} /> <span style={{ wordBreak: 'break-word' }}>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-row-2">
            <div className="form-group">
              <label className="form-label">First Name</label>
              <input type="text" className="form-control" name="first_name" value={formData.first_name} onChange={handleChange} autoComplete="given-name" />
            </div>
            <div className="form-group">
              <label className="form-label">Last Name</label>
              <input type="text" className="form-control" name="last_name" value={formData.last_name} onChange={handleChange} autoComplete="family-name" />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Username *</label>
            <input type="text" className="form-control" name="username" value={formData.username} onChange={handleChange} autoComplete="username" required />
          </div>

          <div className="form-group">
            <label className="form-label">Email</label>
            <input type="email" className="form-control" name="email" value={formData.email} onChange={handleChange} autoComplete="email" />
          </div>

          <div className="form-row-2">
            <div className="form-group">
              <label className="form-label">Phone</label>
              <input type="tel" className="form-control" name="phone" value={formData.phone} onChange={handleChange} autoComplete="tel" />
            </div>
            <div className="form-group">
              <label className="form-label">Address / Landmark</label>
              <input type="text" className="form-control" name="address" value={formData.address} onChange={handleChange} />
            </div>
          </div>

          <div className="form-row-2">
            <div className="form-group">
              <label className="form-label">Password * (min 6)</label>
              <div className="cl-password-field">
                <input type={showPassword ? 'text' : 'password'} className="form-control" name="password" value={formData.password} onChange={handleChange} required minLength={6} autoComplete="new-password" />
                <button className="cl-password-toggle" type="button" onClick={() => setShowPassword((visible) => !visible)} aria-label={showPassword ? 'Hide password' : 'Show password'} aria-pressed={showPassword}>{showPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button>
              </div>
            </div>
            <div className="form-group">
              <label className="form-label">Confirm Password *</label>
              <div className="cl-password-field">
                <input type={showConfirmPassword ? 'text' : 'password'} className="form-control" name="confirm_password" value={formData.confirm_password} onChange={handleChange} required autoComplete="new-password" />
                <button className="cl-password-toggle" type="button" onClick={() => setShowConfirmPassword((visible) => !visible)} aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'} aria-pressed={showConfirmPassword}>{showConfirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button>
              </div>
            </div>
          </div>

          <div className="modal-actions" style={{ marginTop: '0.5rem' }}>
            <button type="submit" className="btn btn-primary" style={{ flex: 1 }} disabled={submitting}>
              {submitting ? (
                <><span className="spinner spinner-sm" /> Creating Account&hellip;</>
              ) : (
                <><UserPlus size={16} /> Register as Citizen</>
              )}
            </button>
            <Link to="/login" className="btn btn-secondary">Back to Login</Link>
          </div>
        </form>

        <p className="auth-foot">
          Staff and admin accounts are provisioned by administrators only.
        </p>
      </div>
            <style>{`.cl-password-field{position:relative;display:flex;align-items:center}.cl-password-field .form-control{padding-right:2.8rem}.cl-password-toggle{position:absolute;right:8px;top:50%;transform:translateY(-50%);display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;border:1px solid transparent;border-radius:7px;background:transparent;color:var(--cl-muted,#64736b);cursor:pointer}.cl-password-toggle:hover{background:var(--cl-surface-muted,#f2f6f3);color:var(--cl-primary,#158a4c)}.cl-password-toggle:focus-visible{outline:2px solid var(--cl-primary,#158a4c);outline-offset:2px}`}</style>
    </div>
  );
};

export default Register;
