'use client';
import React, { createContext, useContext, useEffect, useState } from 'react';
import {
  signOut,
  getSession,
  clearSession,
  seedDefaultUsers,
  type SessionUser,
} from '@/services/auth';

export type User = SessionUser;

interface AuthContextType {
  user: User | null;
  loading: boolean;
  logout: () => Promise<void>;
  syncUser: () => void;
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  loading: true,
  logout: async () => {},
  syncUser: () => {},
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser]       = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const syncUser = () => {
    const session = getSession();
    setUser(session);
    setLoading(false);
  };

  useEffect(() => {
    // Seed default test users then load session
    seedDefaultUsers().then(() => {
      syncUser();
    });
  }, []);

  const logout = async () => {
    await signOut();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, logout, syncUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
