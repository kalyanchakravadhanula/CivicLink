import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  FilePlus,
  ListFilter,
  CheckCircle2,
  Users,
  BarChart3,
  MapPin,
  FileText,
  Wrench,
  Globe
} from 'lucide-react';

export const Sidebar = () => {
  const { user } = useAuth();
  if (!user) return null;

  const role = user.role;

  return (
    <aside className="civic-sidebar">
      <div className="sidebar-label">Navigation</div>

      <NavLink to="/dashboard" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
        <LayoutDashboard size={17} /> Overview
      </NavLink>

      {role === 'CITIZEN' && (
        <>
          <NavLink to="/create-complaint" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
            <FilePlus size={17} /> File Complaint
          </NavLink>
          <NavLink to="/my-complaints" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
            <ListFilter size={17} /> My Complaints
          </NavLink>
        </>
      )}

      {role === 'OFFICER' && (
        <NavLink to="/officer-queue" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
          <CheckCircle2 size={17} /> Action Queue
        </NavLink>
      )}

      {role === 'FIELD_EMPLOYEE' && (
        <NavLink to="/field-queue" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
          <Wrench size={17} /> Field Tasks
        </NavLink>
      )}

      {role === 'DEPT_HEAD' && (
        <NavLink to="/triage-queue" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
          <Users size={17} /> Staff &amp; Triage
        </NavLink>
      )}

      {role === 'ADMIN' && (
        <NavLink to="/admin/accounts" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
          <Users size={17} /> Account Management
        </NavLink>
      )}

      {['AUTHORITY', 'DISTRICT_AUTHORITY', 'HIGHER_AUTHORITY', 'REPRESENTATIVE', 'MINISTER', 'DEPUTY_CM', 'CHIEF_MINISTER', 'ADMIN'].includes(role) && (
        <>
          <NavLink to="/executive-analytics" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
            <BarChart3 size={17} /> Analytics &amp; SLA
          </NavLink>
          <NavLink to="/city-heatmap" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
            <MapPin size={17} /> Spatial Heatmap
          </NavLink>
          <NavLink to="/reports" className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}>
            <FileText size={17} /> Reports Export
          </NavLink>
        </>
      )}

      <div className="sidebar-divider" />

      <NavLink to="/" className="sidebar-link" style={{ color: 'var(--cl-faint)' }}>
        <Globe size={17} /> Home
      </NavLink>
    </aside>
  );
};

export default Sidebar;
