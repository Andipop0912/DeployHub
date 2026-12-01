import { Link } from 'react-router-dom';

export default function ForgotPasswordPage() {
  return (
    <main className="flex h-screen w-full bg-background text-on-surface font-body-md overflow-hidden items-center justify-center p-6">
      <div className="bg-glow-effect top-1/4 left-1/4" />
      <div className="w-full max-w-md relative z-10">
        <div className="flex justify-center mb-stack-lg">
          <Link to="/" className="text-primary font-section-header text-section-header tracking-tighter">DeployHub</Link>
        </div>
        <div className="glass-card rounded-xl p-8 sm:p-10 shadow-2xl">
          <div className="mb-8 text-center">
            <div className="w-16 h-16 rounded-2xl bg-accent-cyan/10 flex items-center justify-center mx-auto mb-4">
              <span className="material-symbols-outlined text-[32px] text-accent-cyan">lock_reset</span>
            </div>
            <h2 className="font-section-header text-section-header text-on-surface">Reset Password</h2>
            <p className="text-on-surface-variant font-body-md mt-2">Enter your email and we&apos;ll send you reset instructions.</p>
          </div>
          <form className="space-y-6">
            <div className="space-y-2">
              <label className="font-label-caps text-label-caps text-outline block">EMAIL ADDRESS</label>
              <div className="relative">
                <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-sm">mail</span>
                <input className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 pl-10 pr-4 text-on-surface input-focus-cyan transition-all placeholder:text-outline/50" placeholder="name@company.com" type="email" />
              </div>
            </div>
            <button className="w-full glowing-button text-white font-section-header py-4 rounded-lg flex items-center justify-center space-x-2" type="button">
              <span>Send Reset Link</span>
              <span className="material-symbols-outlined text-sm">arrow_forward</span>
            </button>
          </form>
          <div className="mt-8 pt-6 border-t border-border-glass text-center">
            <Link to="/login" className="text-accent-cyan font-medium hover:text-secondary-fixed transition-colors text-sm">← Back to Login</Link>
          </div>
        </div>
      </div>
    </main>
  );
}
