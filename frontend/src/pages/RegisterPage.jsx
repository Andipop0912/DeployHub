import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';

export default function RegisterPage() {
  const [form, setForm] = useState({ username: '', email: '', full_name: '', password: '', confirm: '' });
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const { register, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (isAuthenticated) navigate('/dashboard', { replace: true });
  }, [isAuthenticated, navigate]);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.username || !form.email || !form.password) {
      toast.error('Please fill in all required fields');
      return;
    }
    const usernameTrimmed = form.username.trim();
    if (usernameTrimmed.length < 3 || usernameTrimmed.length > 50) {
      toast.error('Username must be between 3 and 50 characters');
      return;
    }
    if (!/^[a-zA-Z0-9_-]+$/.test(usernameTrimmed)) {
      toast.error('Username can only contain alphanumeric characters, underscores, and hyphens');
      return;
    }
    const emailTrimmed = form.email.trim();
    if (!/^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$/.test(emailTrimmed)) {
      toast.error('Invalid email format');
      return;
    }
    if (form.password.length < 6 || form.password.length > 128) {
      toast.error('Password must be between 6 and 128 characters long');
      return;
    }
    if (form.password !== form.confirm) {
      toast.error('Passwords do not match');
      return;
    }
    setLoading(true);
    try {
      await register(usernameTrimmed, emailTrimmed, form.password, form.full_name);
      toast.success('Registration successful! Please login.');
      navigate('/login');
    } catch (err) {
      if (err.data?.error) {
        const errorDetails = Object.values(err.data.error).join('. ');
        toast.error(errorDetails || err.data.message || 'Registration failed');
      } else {
        toast.error(err.data?.message || err.message || 'Registration failed');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex h-screen w-full bg-background text-on-surface font-body-md overflow-hidden items-center justify-center p-6">
      <div className="bg-glow-effect top-1/4 left-1/4" />
      <div className="w-full max-w-md relative z-10">
        <div className="flex justify-center mb-stack-lg">
          <Link to="/" className="text-primary font-section-header text-section-header tracking-tighter hover:text-secondary-fixed transition-colors">DeployHub</Link>
        </div>

        <div className="glass-card rounded-xl p-8 sm:p-10 shadow-2xl">
          <div className="mb-8 text-center">
            <h2 className="font-section-header text-section-header text-on-surface">Create account</h2>
            <p className="text-on-surface-variant font-body-md mt-2">Join the next-gen deployment platform.</p>
          </div>

          <form className="space-y-5" onSubmit={handleSubmit}>
            <div className="space-y-2">
              <label className="font-label-caps text-label-caps text-outline block">FULL NAME</label>
              <div className="relative">
                <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-sm">person</span>
                <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 pl-10 pr-4 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50" name="full_name" placeholder="John Doe" value={form.full_name} onChange={handleChange} />
              </div>
            </div>
            <div className="space-y-2">
              <label className="font-label-caps text-label-caps text-outline block">USERNAME</label>
              <div className="relative">
                <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-sm">alternate_email</span>
                <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 pl-10 pr-4 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50" name="username" placeholder="johndoe" required value={form.username} onChange={handleChange} />
              </div>
            </div>
            <div className="space-y-2">
              <label className="font-label-caps text-label-caps text-outline block">EMAIL ADDRESS</label>
              <div className="relative">
                <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-sm">mail</span>
                <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 pl-10 pr-4 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50" name="email" placeholder="name@company.com" type="email" required value={form.email} onChange={handleChange} />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <label className="font-label-caps text-label-caps text-outline block">PASSWORD</label>
                <div className="relative">
                  <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 pl-4 pr-10 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50" name="password" placeholder="••••••••" type={showPassword ? 'text' : 'password'} required value={form.password} onChange={handleChange} />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-outline hover:text-on-surface transition-colors focus:outline-none flex items-center justify-center"
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    <span className="material-symbols-outlined text-sm">
                      {showPassword ? 'visibility_off' : 'visibility'}
                    </span>
                  </button>
                </div>
              </div>
              <div className="space-y-2">
                <label className="font-label-caps text-label-caps text-outline block">CONFIRM</label>
                <div className="relative">
                  <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 pl-4 pr-10 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50" name="confirm" placeholder="••••••••" type={showConfirmPassword ? 'text' : 'password'} required value={form.confirm} onChange={handleChange} />
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-outline hover:text-on-surface transition-colors focus:outline-none flex items-center justify-center"
                    aria-label={showConfirmPassword ? "Hide confirm password" : "Show confirm password"}
                  >
                    <span className="material-symbols-outlined text-sm">
                      {showConfirmPassword ? 'visibility_off' : 'visibility'}
                    </span>
                  </button>
                </div>
              </div>
            </div>
            <button className="w-full glowing-button text-white font-section-header py-4 rounded-lg flex items-center justify-center space-x-2 mt-2 disabled:opacity-50" type="submit" disabled={loading}>
              <span>{loading ? 'Creating...' : 'Create Account'}</span>
              {!loading && <span className="material-symbols-outlined text-sm">arrow_forward</span>}
            </button>
          </form>

          <div className="mt-8 pt-6 border-t border-border-glass text-center">
            <p className="text-on-surface-variant font-body-md">
              Already have an account? <Link to="/login" className="text-accent-cyan font-medium hover:text-secondary-fixed transition-colors">Sign in</Link>
            </p>
          </div>
        </div>
      </div>
    </main>
  );
}
