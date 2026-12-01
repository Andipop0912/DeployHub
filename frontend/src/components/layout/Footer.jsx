export default function Footer() {
  return (
    <footer className="mt-stack-lg border-t border-border-glass bg-background py-stack-lg">
      <div className="grid grid-cols-1 md:grid-cols-4 gap-gutter px-grid-margin max-w-container-max mx-auto">
        <div className="md:col-span-1">
          <p className="font-label-caps text-label-caps text-primary uppercase mb-4">DeployHub</p>
          <p className="text-sm text-outline leading-relaxed max-w-xs">
            High-performance cloud infrastructure management for modern engineering teams.
          </p>
        </div>
        <div>
          <p className="text-xs font-bold text-on-surface mb-4 uppercase tracking-widest">Platform</p>
          <ul className="space-y-2 text-sm text-outline">
            <li><a className="hover:text-accent-cyan transition-colors" href="#">Architecture</a></li>
            <li><a className="hover:text-accent-cyan transition-colors" href="#">Infrastructure</a></li>
            <li><a className="hover:text-accent-cyan transition-colors" href="#">Pipelines</a></li>
          </ul>
        </div>
        <div>
          <p className="text-xs font-bold text-on-surface mb-4 uppercase tracking-widest">Company</p>
          <ul className="space-y-2 text-sm text-outline">
            <li><a className="hover:text-accent-cyan transition-colors" href="#">Privacy Policy</a></li>
            <li><a className="hover:text-accent-cyan transition-colors" href="#">Security</a></li>
            <li><a className="hover:text-accent-cyan transition-colors" href="#">System Status</a></li>
          </ul>
        </div>
        <div>
          <p className="text-xs font-bold text-on-surface mb-4 uppercase tracking-widest">Connect</p>
          <ul className="space-y-2 text-sm text-outline">
            <li><a className="hover:text-accent-cyan transition-colors" href="#">GitHub</a></li>
            <li><a className="hover:text-accent-cyan transition-colors" href="#">Discord</a></li>
            <li><a className="hover:text-accent-cyan transition-colors" href="#">Blog</a></li>
          </ul>
        </div>
      </div>
      <div className="max-w-container-max mx-auto px-grid-margin mt-12 pt-8 border-t border-border-glass flex flex-col sm:flex-row justify-between items-center gap-4">
        <p className="text-xs text-outline">© 2026 DeployHub. All rights reserved.</p>
        <div className="flex gap-6 text-xs text-outline">
          <a className="hover:text-accent-cyan transition-colors" href="#">Terms</a>
          <a className="hover:text-accent-cyan transition-colors" href="#">Privacy</a>
          <a className="hover:text-accent-cyan transition-colors" href="#">Cookies</a>
        </div>
      </div>
    </footer>
  );
}
