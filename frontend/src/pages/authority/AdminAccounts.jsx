import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw, UserPlus, Users, ShieldCheck, Search, AlertCircle, CheckCircle2, Eye, EyeOff } from 'lucide-react';
import apiClient from '../../api/client';
import { createStaffUser, fetchUsersList } from '../../api/auth';

const ROLES = [
  { value: 'FIELD_EMPLOYEE', label: 'Field Worker' },
  { value: 'OFFICER', label: 'Ward Officer' },
  { value: 'DEPT_HEAD', label: 'Department Head' },
  { value: 'AUTHORITY', label: 'Municipal Commissioner' },
  { value: 'DISTRICT_AUTHORITY', label: 'District Authority (IAS / IPS)' },
  { value: 'HIGHER_AUTHORITY', label: 'State Authority (IAS / IPS)' },
  { value: 'REPRESENTATIVE', label: 'MLA' },
  { value: 'MINISTER', label: 'Minister' },
  { value: 'DEPUTY_CM', label: 'Deputy Chief Minister' },
  { value: 'CHIEF_MINISTER', label: 'Chief Minister' },
];
const DEPARTMENT_REQUIRED = ['FIELD_EMPLOYEE', 'OFFICER', 'DEPT_HEAD'];
const AREA_KIND = { FIELD_EMPLOYEE: 'DISTRICT', OFFICER: 'DISTRICT', DEPT_HEAD: 'DISTRICT', AUTHORITY: 'DISTRICT', DISTRICT_AUTHORITY: 'DISTRICT', REPRESENTATIVE: 'CONSTITUENCY' };
const ONE_HOLDER = ['CHIEF_MINISTER', 'DEPUTY_CM'];
const initialForm = { username: '', email: '', first_name: '', last_name: '', password: '', role: 'FIELD_EMPLOYEE', department: '', jurisdiction: '', portfolio: '', phone: '', designation: '', address: '' };
const errorText = (error) => {
  const data = error?.response?.data;
  if (data && typeof data === 'object') return Object.entries(data).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(', ') : typeof value === 'object' ? JSON.stringify(value) : value}`).join(' · ');
  return error?.message || 'Something went wrong. Please try again.';
};

export default function AdminAccounts() {
  const [users, setUsers] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [areas, setAreas] = useState([]);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(initialForm);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showTemporaryPassword, setShowTemporaryPassword] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const [userRows, deptResponse, areaResponse] = await Promise.all([
        fetchUsersList(), apiClient.get('/departments/'), apiClient.get('/locations/jurisdictions/'),
      ]);
      setAreas(areaResponse.data);
      setUsers(Array.isArray(userRows) ? userRows : (userRows?.results || userRows?.users || []));
      const deptData = deptResponse.data;
      setDepartments(Array.isArray(deptData) ? deptData : (deptData?.results || []));
    } catch (e) { setError(errorText(e)); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { loadData(); }, [loadData]);
  const update = (event) => {
    const { name, value, type, checked } = event.target;
    setForm((current) => ({ ...current, [name]: type === 'checkbox' ? checked : value }));
  };
  const submit = async (event) => {
    event.preventDefault(); setSaving(true); setError(''); setNotice('');
    const { portfolio, ...payload } = form;
    if (!DEPARTMENT_REQUIRED.includes(form.role)) delete payload.department;
    if (!AREA_KIND[form.role]) delete payload.jurisdiction;
    if (form.role === 'MINISTER') payload.portfolio_departments = [portfolio];
    try {
      await createStaffUser(payload);
      setNotice(`Account for ${form.username} created successfully. Share the password with the user securely.`);
      setForm(initialForm);
      await loadData();
    } catch (e) { setError(errorText(e)); }
    finally { setSaving(false); }
  };
  const manage = async (account, action) => {
    setError(''); setNotice('');
    const body = { action };
    if (action === 'reset_password') {
      const value = window.prompt(`New password for ${account.username} (8+ characters)`);
      if (!value) return;
      body.new_password = value;
    }
    try {
      await apiClient.post(`/accounts/users/${account.id}/action/`, body);
      setNotice(`${account.username}: ${action.replace('_', ' ')} done.`);
      await loadData();
    } catch (e) { setError(errorText(e)); }
  };
  const saveEdit = async (event) => {
    event.preventDefault(); setError(''); setNotice('');
    const { id, username, first_name, last_name, designation, phone } = editing;
    try {
      await apiClient.patch(`/accounts/users/${id}/`, { first_name, last_name, designation, phone: phone || '' });
      setNotice(`${username} updated.`); setEditing(null); await loadData();
    } catch (e) { setError(errorText(e)); }
  };
  const filtered = users.filter((u) => `${u.username || ''} ${u.email || ''} ${u.first_name || ''} ${u.last_name || ''} ${u.role_display || u.role || ''} ${u.designation || ''} ${u.department_name || ''} ${u.jurisdiction_name || ''}`.toLowerCase().includes(search.toLowerCase()));

  return <div className="page admin-accounts-page">
    <div className="page-header">
      <div><div className="eyebrow"><ShieldCheck size={15} /> TECHNICAL ADMINISTRATION</div><h1 className="page-title">Account management</h1><p className="page-sub">Create and review staff and leadership accounts. Public registration remains restricted to citizens.</p></div>
      <button className="btn btn-secondary" type="button" onClick={loadData} disabled={loading}><RefreshCw size={16} /> Refresh list</button>
    </div>

    {error && <div className="alert alert-error" role="alert"><AlertCircle size={18}/><span>{error}</span></div>}
    {notice && <div className="alert alert-success" role="status"><CheckCircle2 size={18}/><span>{notice}</span></div>}

    <div className="admin-accounts-grid">
      <section className="card admin-create-card">
        <div className="admin-card-heading"><span className="admin-card-icon"><UserPlus size={20}/></span><div><h2>Create staff account</h2><p>Fields marked required must be completed.</p></div></div>
        <form onSubmit={submit} className="admin-account-form">
          <label>Role <span>*</span><select name="role" value={form.role} onChange={update} required>{ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}</select></label>
          <div className="admin-form-two">
            <label>Username <span>*</span><input name="username" value={form.username} onChange={update} autoComplete="off" required minLength={3}/></label>
            <label>Email <span>*</span><input name="email" type="email" value={form.email} onChange={update} required/></label>
          </div>
          <div className="admin-form-two">
            <label>First name<input name="first_name" value={form.first_name} onChange={update}/></label>
            <label>Last name<input name="last_name" value={form.last_name} onChange={update}/></label>
          </div>
          <label>Temporary password <span>*</span><div className="cl-password-field"><input name="password" type={showTemporaryPassword ? 'text' : 'password'} value={form.password} onChange={update} minLength={8} autoComplete="new-password" required/><button className="cl-password-toggle" type="button" onClick={() => setShowTemporaryPassword((visible) => !visible)} aria-label={showTemporaryPassword ? 'Hide temporary password' : 'Show temporary password'} aria-pressed={showTemporaryPassword}>{showTemporaryPassword ? <EyeOff size={18}/> : <Eye size={18}/>}</button></div><small>At least 8 characters. Do not reuse your own admin password.</small></label>
          {DEPARTMENT_REQUIRED.includes(form.role) && <label>Department <span>*</span><select name="department" value={form.department} onChange={update} required><option value="">Select department</option>{departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select>{departments.length === 0 && <small>No departments loaded. Check the backend and department records.</small>}</label>}
          {AREA_KIND[form.role] && <label>{AREA_KIND[form.role] === 'DISTRICT' ? 'District' : 'Constituency'} <span>*</span><select name="jurisdiction" value={form.jurisdiction} onChange={update} required><option value="">Select</option>{areas.filter((a) => a.kind === AREA_KIND[form.role]).map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}</select></label>}
          {form.role === 'MINISTER' && <label>Portfolio department <span>*</span><select name="portfolio" value={form.portfolio} onChange={update} required><option value="">Select</option>{departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></label>}
          {ONE_HOLDER.includes(form.role) && users.some((u) => u.role === form.role && u.account_status === 'ACTIVE') && <small role="alert">This office already has an active holder. Disable that account first.</small>}
          <div className="admin-form-two">
            <label>Designation<input name="designation" value={form.designation} onChange={update} placeholder="e.g. Sanitation Supervisor"/></label>
            <label>Phone<input name="phone" value={form.phone} onChange={update} /></label>
          </div>
          <label>Address (optional)<textarea name="address" rows="2" value={form.address} onChange={update}/></label>
          <button className="btn btn-primary admin-submit" type="submit" disabled={saving || (ONE_HOLDER.includes(form.role) && users.some((u) => u.role === form.role && u.account_status === 'ACTIVE'))}>{saving ? 'Creating account…' : <><UserPlus size={17}/> Create account</>}</button>
        </form>
      </section>

      <section className="card admin-user-list-card">
        <div className="admin-card-heading"><span className="admin-card-icon"><Users size={20}/></span><div><h2>Existing accounts</h2><p>{users.length} account{users.length === 1 ? '' : 's'} returned by the server</p></div></div>
        {editing && <form className="admin-account-form" onSubmit={saveEdit} style={{ marginBottom: '1rem' }}>
          <strong>Editing @{editing.username}</strong>
          {[['first_name', 'First name'], ['last_name', 'Last name'], ['designation', 'Designation'], ['phone', 'Phone']].map(([key, label]) => <label key={key}>{label}<input value={editing[key] || ''} onChange={(e) => setEditing({ ...editing, [key]: e.target.value })}/></label>)}
          <div className="action-row"><button className="btn btn-primary btn-sm">Save</button><button type="button" className="btn btn-secondary btn-sm" onClick={() => setEditing(null)}>Cancel</button></div>
        </form>}
        <label className="admin-search"><Search size={17}/><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search name, role, department or district" aria-label="Search accounts"/></label>
        {loading ? <div className="loading-state"><span className="spinner"/> Loading accounts…</div> : filtered.length === 0 ? <div className="empty-state"><Users size={25}/><p>No accounts match this search.</p></div> : <div className="admin-user-list">{filtered.map((u) => <article className="admin-user-row" key={u.id}><div className="admin-user-avatar">{(u.first_name || u.username || '?').slice(0,1).toUpperCase()}</div><div className="admin-user-meta"><strong>{[u.first_name, u.last_name].filter(Boolean).join(' ') || u.username}</strong><span>{u.email || 'No email'} · @{u.username}</span><small>{u.designation || u.role_display || u.role}{u.jurisdiction_name ? ` · ${u.jurisdiction_name}` : ''}</small>{!['CITIZEN', 'ADMIN'].includes(u.role) && <span style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap', marginTop: '0.3rem' }}><button type="button" className="btn btn-secondary btn-sm" onClick={() => setEditing(u)}>Edit</button><button type="button" className="btn btn-secondary btn-sm" onClick={() => manage(u, 'reset_password')}>Reset password</button><button type="button" className="btn btn-secondary btn-sm" onClick={() => manage(u, u.account_status === 'ACTIVE' ? 'disable' : 'activate')}>{u.account_status === 'ACTIVE' ? 'Disable' : 'Activate'}</button></span>}</div><span className={`admin-status ${(u.account_status || 'ACTIVE').toLowerCase()}`}>{u.account_status_display || u.account_status || 'Active'}</span></article>)}</div>}
      </section>
    </div>
    <style>{`.cl-password-field{position:relative;display:flex;align-items:center}.cl-password-field input{width:100%;padding-right:2.8rem}.cl-password-toggle{position:absolute;right:8px;top:50%;transform:translateY(-50%);display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;border:1px solid transparent;border-radius:7px;background:transparent;color:#64736b;cursor:pointer}.cl-password-toggle:hover{background:#f2f6f3;color:#158a4c}.cl-password-toggle:focus-visible{outline:2px solid #158a4c;outline-offset:2px}`}</style>
  </div>;
}
