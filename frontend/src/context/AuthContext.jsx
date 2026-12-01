import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import api from '../utils/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const stored = localStorage.getItem('deployhub_user');
      return stored ? JSON.parse(stored) : null;
    } catch { return null; }
  });
  const [token, setToken] = useState(() => localStorage.getItem('deployhub_token'));
  const [isLoading, setIsLoading] = useState(true);

  const isAuthenticated = !!token && !!user;

  const refreshUser = useCallback(async () => {
    if (!token) {
      setIsLoading(false);
      return;
    }
    try {
      const res = await api.get('/auth/me');
      setUser(res.data);
      localStorage.setItem('deployhub_user', JSON.stringify(res.data));
    } catch {
      setToken(null);
      setUser(null);
      localStorage.removeItem('deployhub_token');
      localStorage.removeItem('deployhub_user');
    } finally {
      setIsLoading(false);
    }
  }, [token]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (usernameOrEmail, password) => {
    const res = await api.post('/auth/login', {
      username_or_email: usernameOrEmail,
      password,
    });
    const { access_token, user: userData } = res.data;
    setToken(access_token);
    setUser(userData);
    localStorage.setItem('deployhub_token', access_token);
    localStorage.setItem('deployhub_user', JSON.stringify(userData));
    return res;
  };

  const register = async (username, email, password, fullName) => {
    const res = await api.post('/auth/register', {
      username,
      email,
      password,
      full_name: fullName,
    });
    return res;
  };

  const logout = async () => {
    try {
      await api.post('/auth/logout');
    } catch {
      // Ignore — stateless JWT
    }
    setToken(null);
    setUser(null);
    localStorage.removeItem('deployhub_token');
    localStorage.removeItem('deployhub_user');
  };

  return (
    <AuthContext.Provider value={{ user, token, isAuthenticated, isLoading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
