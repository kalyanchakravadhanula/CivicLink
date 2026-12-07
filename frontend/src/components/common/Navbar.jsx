import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Bell,
  ShieldAlert,
  LogOut,
  CheckCheck,
  Globe,
  ChevronDown,
} from 'lucide-react';

import { useAuth } from '../../context/AuthContext';
import { useNotifications } from '../../context/NotificationContext';
import { CivicLinkLogo } from './CivicLinkLogo';
import './Navbar.css';

export const Navbar = () => {
  const { user, logout } = useAuth();
  const {
    notifications,
    unreadCount,
    markOneRead,
    markAllRead,
  } = useNotifications();

  const [showNotifications, setShowNotifications] = useState(false);
  const [showProfileMenu, setShowProfileMenu] = useState(false);

  const notificationsRef = useRef(null);
  const profileRef = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    const handleOutsideClick = (event) => {
      if (
        notificationsRef.current &&
        !notificationsRef.current.contains(event.target)
      ) {
        setShowNotifications(false);
      }

      if (
        profileRef.current &&
        !profileRef.current.contains(event.target)
      ) {
        setShowProfileMenu(false);
      }
    };

    const handleEscape = (event) => {
      if (event.key === 'Escape') {
        setShowNotifications(false);
        setShowProfileMenu(false);
      }
    };

    document.addEventListener('mousedown', handleOutsideClick);
    document.addEventListener('keydown', handleEscape);

    return () => {
      document.removeEventListener('mousedown', handleOutsideClick);
      document.removeEventListener('keydown', handleEscape);
    };
  }, []);

  const handleLogout = async () => {
    setShowProfileMenu(false);
    setShowNotifications(false);

    try {
      await logout();
      navigate('/login');
    } catch (error) {
      console.error('Unable to sign out:', error);
    }
  };

  const getRoleLabel = (role) => {
    switch (role) {
      case 'CITIZEN':
        return 'Citizen';
      case 'OFFICER':
        return 'Ward Officer';
      case 'FIELD_EMPLOYEE':
        return 'Field Worker';
      case 'DEPT_HEAD':
        return 'Department Head';
      case 'AUTHORITY':
      case 'DISTRICT_AUTHORITY':
      case 'HIGHER_AUTHORITY':
      case 'REPRESENTATIVE':
      case 'MINISTER':
      case 'DEPUTY_CM':
      case 'CHIEF_MINISTER':
        return 'Senior Authority';
      case 'ADMIN':
        return 'Technical Admin';
      default:
        return 'User';
    }
  };

  const closeMenus = () => {
    setShowNotifications(false);
    setShowProfileMenu(false);
  };

  return (
    <header className="civic-header" data-role={user?.role || 'CITIZEN'}>
      <div className="header-logo">
        <Link
          to="/"
          className="civic-header__brand"
          aria-label="CivicLink home"
          onClick={closeMenus}
        >
          <CivicLinkLogo size={34} variant="full" />
        </Link>
      </div>

      <nav className="header-right" aria-label="Main navigation">
        <Link
          to="/"
          className="civic-header__public-link"
          onClick={closeMenus}
        >
          <Globe size={16} aria-hidden="true" />
          <span>Home</span>
        </Link>
        <Link to="/services" className="civic-header__public-link" onClick={closeMenus}>Services</Link>
        <Link to="/track" className="civic-header__public-link" onClick={closeMenus}>Track</Link>
        <Link to="/city-pulse" className="civic-header__public-link" onClick={closeMenus}>City Pulse</Link>
        <Link to="/about" className="civic-header__public-link" onClick={closeMenus}>About</Link>
        <Link to="/help" className="civic-header__public-link" onClick={closeMenus}>Help</Link>

        {user && (
          <div className="role-chip" title="Your current role">
            <ShieldAlert size={14} aria-hidden="true" />
            <span>{getRoleLabel(user.role)}</span>
          </div>
        )}

        {user && (
          <div className="civic-header__menu-wrap" ref={notificationsRef}>
            <button
              type="button"
              className={`icon-btn civic-header__icon-btn ${
                showNotifications ? 'is-open' : ''
              }`}
              onClick={() => {
                setShowNotifications((current) => !current);
                setShowProfileMenu(false);
              }}
              aria-label={`Notifications${
                unreadCount > 0 ? `, ${unreadCount} unread` : ''
              }`}
              aria-expanded={showNotifications}
              aria-haspopup="true"
            >
              <Bell size={19} aria-hidden="true" />

              {unreadCount > 0 && (
                <span className="badge-count">
                  {unreadCount > 99 ? '99+' : unreadCount}
                </span>
              )}
            </button>

            {showNotifications && (
              <div
                className="dropdown-menu civic-header__notifications"
                role="dialog"
                aria-label="Notifications"
              >
                <div className="dropdown-head">
                  <div>
                    <h4>Notifications</h4>
                    <span className="civic-header__dropdown-subtitle">
                      {unreadCount > 0
                        ? `${unreadCount} unread`
                        : 'You are all caught up'}
                    </span>
                  </div>

                  {unreadCount > 0 && (
                    <button
                      type="button"
                      onClick={markAllRead}
                      className="btn btn-ghost btn-sm civic-header__mark-read"
                    >
                      <CheckCheck size={14} aria-hidden="true" />
                      <span>Mark all read</span>
                    </button>
                  )}
                </div>

                {notifications.length === 0 ? (
                  <div className="civic-header__empty">
                    <span className="civic-header__empty-icon">
                      <Bell size={20} aria-hidden="true" />
                    </span>
                    <p>No notifications yet</p>
                    <span>Updates will appear here.</span>
                  </div>
                ) : (
                  <div className="notif-list">
                    {notifications.map((notification) => (
                      <button
                        type="button"
                        key={notification.id}
                        className={`notif-item civic-header__notif-item ${
                          notification.is_read ? '' : 'unread'
                        }`}
                        onClick={() => markOneRead(notification.id)}
                      >
                        <span className="civic-header__notif-indicator" />
                        <span className="civic-header__notif-content">
                          <span className="notif-title">
                            {notification.title}
                          </span>
                          <span className="notif-msg">
                            {notification.message}
                          </span>
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {user ? (
          <div className="civic-header__menu-wrap" ref={profileRef}>
            <button
              type="button"
              className={`user-profile-btn civic-header__profile-btn ${
                showProfileMenu ? 'is-open' : ''
              }`}
              onClick={() => {
                setShowProfileMenu((current) => !current);
                setShowNotifications(false);
              }}
              aria-expanded={showProfileMenu}
              aria-haspopup="true"
            >
              <span className="avatar-circle civic-header__avatar">
                {user.username
                  ? user.username.charAt(0).toUpperCase()
                  : 'U'}
              </span>

              <span className="civic-header__username">
                {user.first_name || user.username || 'User'}
              </span>

              <ChevronDown
                size={15}
                className={`civic-header__chevron ${
                  showProfileMenu ? 'is-open' : ''
                }`}
                aria-hidden="true"
              />
            </button>

            {showProfileMenu && (
              <div className="dropdown-menu menu-sm civic-header__profile-menu">
                <div className="dropdown-section civic-header__profile-info">
                  <span className="civic-header__profile-name">
                    {user.username}
                  </span>
                  <span className="civic-header__profile-email">
                    {user.email}
                  </span>
                  <span className="civic-header__profile-role">
                    {getRoleLabel(user.role)}
                  </span>
                </div>

                <Link
                  to="/"
                  className="dropdown-item civic-header__dropdown-item"
                  onClick={closeMenus}
                >
                  <Globe size={16} aria-hidden="true" />
                  Home
                </Link>

                <button
                  type="button"
                  className="dropdown-item danger civic-header__dropdown-item civic-header__signout"
                  onClick={handleLogout}
                >
                  <LogOut size={16} aria-hidden="true" />
                  Sign out
                </button>
              </div>
            )}
          </div>
        ) : (
          <div className="civic-header__auth-actions">
            <Link
              to="/login"
              className="btn btn-secondary btn-sm civic-header__login"
            >
              Login
            </Link>

            <Link
              to="/register"
              className="btn btn-primary btn-sm civic-header__register"
            >
              Register
            </Link>
          </div>
        )}
      </nav>
    </header>
  );
};

export default Navbar;