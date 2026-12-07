import React, { createContext, useContext, useState, useEffect } from 'react';
import { loginUser as loginApi, registerUser as registerApi, getMe } from '../api/auth';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => {
    const savedUser = sessionStorage.getItem('user');
    return savedUser ? JSON.parse(savedUser) : null;
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initAuth = async () => {
      const token = sessionStorage.getItem('access_token');
      if (token) {
        try {
          const userData = await getMe();
          setUser(userData);
          sessionStorage.setItem('user', JSON.stringify(userData));
        } catch (err) {
          sessionStorage.removeItem('access_token');
          sessionStorage.removeItem('refresh_token');
          sessionStorage.removeItem('user');
          setUser(null);
        }
      }
      setLoading(false);
    };
    initAuth();
  }, []);

  const login = async (username, password) => {
    const data = await loginApi(username, password);
    sessionStorage.setItem('access_token', data.access);
    sessionStorage.setItem('refresh_token', data.refresh);
    sessionStorage.setItem('user', JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  };

  // Public self-registration; the backend always creates a CITIZEN account.
  const register = async (userData) => {
    const data = await registerApi(userData);
    return data;
  };

  const logout = () => {
    sessionStorage.removeItem('access_token');
    sessionStorage.removeItem('refresh_token');
    sessionStorage.removeItem('user');
    setUser(null);
  };

  const isCitizen = user?.role === 'CITIZEN';
  const isOfficer = user?.role === 'OFFICER' || user?.is_superuser;
  const isFieldEmployee = user?.role === 'FIELD_EMPLOYEE';
  const isAuthority = user?.role === 'AUTHORITY' || user?.is_superuser;
  const isAdmin = user?.role === 'ADMIN' || user?.is_superuser;

  return (
    <AuthContext.Provider value={{
      user,
      loading,
      login,
      register,
      logout,
      isCitizen,
      isOfficer,
      isFieldEmployee,
      isAuthority,
      isAdmin
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
