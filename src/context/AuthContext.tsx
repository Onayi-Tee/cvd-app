import { createContext, useContext, useState, useEffect } from 'react';
import type { ReactNode } from 'react';
import {
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signOut,
  onAuthStateChanged,
  setPersistence,
  browserLocalPersistence,
} from 'firebase/auth';
import { auth } from '../config/firebase';
import { predictionAPI } from '../utils/api';

export type UserRole = 'doctor' | 'nurse' | 'admin';

export interface AuthUser {
  id: string;
  username: string;
  email: string;
  role: UserRole;
  name: string;
}

interface AuthContextType {
  user: AuthUser | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (name: string, email: string, username: string, password: string, role: UserRole) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Initialize persistence and auth state listener
  useEffect(() => {
    let settled = false;
    const loadingTimeout = window.setTimeout(() => {
      if (!settled) {
        setIsLoading(false);
      }
    }, 5000);

    // Subscribe immediately so Firebase cannot block the whole application from rendering.
    const unsubscribe = onAuthStateChanged(auth, (firebaseUser) => {
          if (firebaseUser) {
            // Extract username and role from email or custom claims
            const username = firebaseUser.email?.split('@')[0] || 'user';
            const emailText = firebaseUser.email?.toLowerCase() || '';
            const role: UserRole = emailText.includes('admin')
              ? 'admin'
              : emailText.includes('doctor')
              ? 'doctor'
              : 'nurse';
            
            const authUser: AuthUser = {
              id: firebaseUser.uid,
              username,
              email: firebaseUser.email || '',
              role,
              name: firebaseUser.displayName ||
                (role === 'doctor'
                  ? `Dr. ${username}`
                  : role === 'admin'
                  ? `Admin ${username}`
                  : `Nurse ${username}`),
            };
            setUser(authUser);
          } else {
            setUser(null);
          }
          settled = true;
          setIsLoading(false);
        });

    // Persistence is best effort; auth state can still be used if storage is unavailable.
    void setPersistence(auth, browserLocalPersistence).catch(() => undefined);

    return () => {
      window.clearTimeout(loadingTimeout);
      unsubscribe();
    };
  }, []);

  const login = async (email: string, password: string) => {
    try {
      const userCredential = await signInWithEmailAndPassword(auth, email, password);
      const firebaseUser = userCredential.user;

      // Extract username and role from email
      const username = email.split('@')[0];
      const emailText = email.toLowerCase();
      const role: UserRole = emailText.includes('admin')
        ? 'admin'
        : emailText.includes('doctor')
        ? 'doctor'
        : 'nurse';

      const authUser: AuthUser = {
        id: firebaseUser.uid,
        username,
        email: firebaseUser.email || email,
        role,
        name: firebaseUser.displayName ||
          (role === 'doctor'
            ? `Dr. ${username}`
            : role === 'admin'
            ? `Admin ${username}`
            : `Nurse ${username}`),
      };

      setUser(authUser);
    } catch (error: unknown) {
      if (error instanceof Error) {
        throw new Error(error.message);
      }
      throw error;
    }
  };

  const signup = async (name: string, email: string, username: string, password: string, role: UserRole) => {
    try {
      const userCredential = await createUserWithEmailAndPassword(auth, email, password);
      const firebaseUser = userCredential.user;

      const authUser: AuthUser = {
        id: firebaseUser.uid,
        username,
        email,
        role,
        name,
      };

      setUser(authUser);
    } catch (error: unknown) {
      if (error instanceof Error) {
        throw new Error(error.message);
      }
      throw error;
    }
  };

  const logout = async () => {
    try {
      // Run a demo prediction on logout to drive the panel presentation.
      try {
        const idx = Number(localStorage.getItem('demoScenarioIndex') || '1');
        // cycle 1..4
        const scenario = idx >= 1 && idx <= 4 ? idx : 1;
        await predictionAPI.predictDemo(scenario);
        localStorage.setItem('demoScenarioIndex', ((scenario % 4) + 1).toString());
      } catch (e) {
        // ignore demo errors
        // console.warn('Demo prediction failed on logout', e);
      }

      await signOut(auth);
      setUser(null);
    } catch (error: unknown) {
      if (error instanceof Error) {
        throw new Error(error.message);
      }
      throw error;
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        login,
        signup,
        logout,
      }}
    >
      {!isLoading ? children : <div className="flex items-center justify-center min-h-screen"><div className="text-lg text-gray-600">Loading...</div></div>}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};
