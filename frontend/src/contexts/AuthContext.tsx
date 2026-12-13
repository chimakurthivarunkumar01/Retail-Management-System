import React, { createContext, useContext, useEffect, useState } from 'react';
import type { LoginPayload, RegisterOwnerPayload, UserProfile } from '../types/auth';
import {
  ACCESS_TOKEN_KEY,
  REFRESH_TOKEN_KEY,
  clearTokens,
  fetchCurrentUserApi,
  loginApi,
  logoutApi,
  persistTokens,
  registerOwnerApi,
} from '../services/authService';

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  login: (payload: LoginPayload) => Promise<void>;
  registerOwner: (payload: RegisterOwnerPayload) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  hasPermission: (permission: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = sessionStorage.getItem(ACCESS_TOKEN_KEY);
    if (!token) {
      setLoading(false);
      return;
    }
    fetchCurrentUserApi()
      .then((profile) => setUser(profile))
      .catch(() => {
        clearTokens();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (payload: LoginPayload) => {
    const res = await loginApi(payload);
    persistTokens(res.access_token, res.refresh_token);
    setUser(res.user);
  };

  const registerOwner = async (payload: RegisterOwnerPayload) => {
    const res = await registerOwnerApi(payload);
    persistTokens(res.access_token, res.refresh_token);
    setUser(res.user);
  };

  const logout = async () => {
    const refresh = sessionStorage.getItem(REFRESH_TOKEN_KEY);
    try {
      if (refresh) {
        await logoutApi(refresh);
      }
    } finally {
      clearTokens();
      setUser(null);
    }
  };

  const refreshProfile = async () => {
    const profile = await fetchCurrentUserApi();
    setUser(profile);
  };

  const hasPermission = (permission: string) => {
    return Boolean(user?.permissions.includes(permission));
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, registerOwner, logout, refreshProfile, hasPermission }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return ctx;
}
