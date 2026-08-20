import { useState } from 'react';
import { useAuth, type UserRole } from '../context/AuthContext';
import { toast } from 'react-hot-toast';

interface LoginSignupPageProps {
  onLoginSuccess: () => void;
}

const LoginSignupPage: React.FC<LoginSignupPageProps> = ({ onLoginSuccess }) => {
  const [isSignup, setIsSignup] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  // Login form state
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');

  // Signup form state
  const [signupName, setSignupName] = useState('');
  const [signupEmail, setSignupEmail] = useState('');
  const [signupUsername, setSignupUsername] = useState('');
  const [signupPassword, setSignupPassword] = useState('');
  const [signupRole, setSignupRole] = useState<UserRole>('doctor');

  const { login, signup } = useAuth();

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!loginEmail || !loginPassword) {
      toast.error('Please fill in all fields');
      return;
    }

    setIsLoading(true);
    try {
      await login(loginEmail, loginPassword);
      // Reset form
      setLoginEmail('');
      setLoginPassword('');
      onLoginSuccess();
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : 'Login failed. Please try again.';
      // Handle Firebase specific errors
      if (message.includes('user-not-found')) {
        toast.error('No account found with this email');
      } else if (message.includes('wrong-password')) {
        toast.error('Incorrect password');
      } else if (message.includes('invalid-email')) {
        toast.error('Invalid email address');
      } else {
        toast.error(message);
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleSignup = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!signupName || !signupEmail || !signupUsername || !signupPassword) {
      toast.error('Please fill in all fields');
      return;
    }

    if (signupPassword.length < 6) {
      toast.error('Password must be at least 6 characters');
      return;
    }

    setIsLoading(true);
    try {
      await signup(signupName, signupEmail, signupUsername, signupPassword, signupRole);
      // Reset form
      setSignupName('');
      setSignupEmail('');
      setSignupUsername('');
      setSignupPassword('');
      setSignupRole('doctor');
      onLoginSuccess();
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : 'Signup failed. Please try again.';
      // Handle Firebase specific errors
      if (message.includes('email-already-in-use')) {
        toast.error('Email already registered. Please login or use a different email.');
      } else if (message.includes('weak-password')) {
        toast.error('Password is too weak. Use at least 6 characters.');
      } else if (message.includes('invalid-email')) {
        toast.error('Invalid email address');
      } else {
        toast.error(message);
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-blue-50 to-emerald-50 flex items-center justify-center px-4 py-8">
      <div className="max-w-md w-full">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="text-5xl mb-4">🏥</div>
          <h1 className="text-3xl font-bold text-blue-900 mb-2">CardiRisk Assist</h1>
          <p className="text-gray-600">Clinical-grade cardiovascular risk prediction and explainability</p>
        </div>

        {/* Auth Card */}
        <div className="bg-white rounded-lg shadow-2xl p-8 border-t-4 border-emerald-500">
          {!isSignup ? (
            <>
              {/* Login Form */}
              <h2 className="text-2xl font-bold text-blue-900 mb-6 text-center">Sign In</h2>

              <form onSubmit={handleLogin} className="space-y-4">
                <div>
                  <label htmlFor="email" className="form-label">
                    Email Address
                  </label>
                  <input
                    id="email"
                    type="email"
                    placeholder="you@example.com"
                    className="form-input"
                    value={loginEmail}
                    onChange={(e) => setLoginEmail(e.target.value)}
                    disabled={isLoading}
                  />
                </div>

                <div>
                  <label htmlFor="password" className="form-label">
                    Password
                  </label>
                  <input
                    id="password"
                    type="password"
                    placeholder="••••••••"
                    className="form-input"
                    value={loginPassword}
                    onChange={(e) => setLoginPassword(e.target.value)}
                    disabled={isLoading}
                  />
                </div>

                <button
                  type="submit"
                  disabled={isLoading}
                  className="w-full btn-medical-primary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isLoading ? 'Signing in...' : 'Sign In'}
                </button>
              </form>

              {/* Demo Credentials */}
              <div className="mt-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
                <p className="text-sm font-semibold text-blue-900 mb-2">Demo Credentials:</p>
                <div className="text-xs text-gray-700 space-y-1">
                  <p>
                    <strong>Doctor:</strong> doctor@example.com / password123
                  </p>
                  <p>
                    <strong>Nurse:</strong> nurse@example.com / password123
                  </p>
                </div>
              </div>

              <div className="mt-6 text-center">
                <p className="text-gray-600 text-sm">
                  Don't have an account?{' '}
                  <button
                    type="button"
                    onClick={() => setIsSignup(true)}
                    className="text-emerald-600 hover:text-emerald-700 font-semibold"
                  >
                    Sign Up
                  </button>
                </p>
              </div>
            </>
          ) : (
            <>
              {/* Signup Form */}
              <h2 className="text-2xl font-bold text-blue-900 mb-6 text-center">Create Account</h2>

              <form onSubmit={handleSignup} className="space-y-4">
                <div>
                  <label htmlFor="name" className="form-label">
                    Full Name
                  </label>
                  <input
                    id="name"
                    type="text"
                    placeholder="Dr. John Doe"
                    className="form-input"
                    value={signupName}
                    onChange={(e) => setSignupName(e.target.value)}
                    disabled={isLoading}
                  />
                </div>

                <div>
                  <label htmlFor="signup-email" className="form-label">
                    Email Address
                  </label>
                  <input
                    id="signup-email"
                    type="email"
                    placeholder="you@example.com"
                    className="form-input"
                    value={signupEmail}
                    onChange={(e) => setSignupEmail(e.target.value)}
                    disabled={isLoading}
                  />
                </div>

                <div>
                  <label htmlFor="username" className="form-label">
                    Username
                  </label>
                  <input
                    id="username"
                    type="text"
                    placeholder="johndoe"
                    className="form-input"
                    value={signupUsername}
                    onChange={(e) => setSignupUsername(e.target.value)}
                    disabled={isLoading}
                  />
                </div>

                <div>
                  <label htmlFor="role" className="form-label">
                    Role
                  </label>
                  <select
                    id="role"
                    className="form-input"
                    value={signupRole}
                    onChange={(e) => setSignupRole(e.target.value as UserRole)}
                    disabled={isLoading}
                  >
                    <option value="doctor">👨‍⚕️ Doctor</option>
                    <option value="nurse">👩‍⚕️ Nurse</option>
                    <option value="admin">🛠️ Admin</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="signup-password" className="form-label">
                    Password
                  </label>
                  <input
                    id="signup-password"
                    type="password"
                    placeholder="••••••••"
                    className="form-input"
                    value={signupPassword}
                    onChange={(e) => setSignupPassword(e.target.value)}
                    disabled={isLoading}
                  />
                  <p className="text-xs text-gray-500 mt-1">At least 6 characters</p>
                </div>

                <button
                  type="submit"
                  disabled={isLoading}
                  className="w-full btn-medical-primary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isLoading ? 'Creating account...' : 'Create Account'}
                </button>
              </form>

              <div className="mt-6 text-center">
                <p className="text-gray-600 text-sm">
                  Already have an account?{' '}
                  <button
                    type="button"
                    onClick={() => setIsSignup(false)}
                    className="text-emerald-600 hover:text-emerald-700 font-semibold"
                  >
                    Sign In
                  </button>
                </p>
              </div>
            </>
          )}

          {/* Footer */}
          <div className="mt-8 pt-6 border-t border-gray-200 text-center text-xs text-gray-500">
            <p>For research and educational use only</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginSignupPage;
