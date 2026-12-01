import { Link } from 'react-router-dom';
import { useEffect, useRef } from 'react';

const SHADER_VS = `attribute vec2 a_position;
varying vec2 v_texCoord;
void main() {
  v_texCoord = a_position * 0.5 + 0.5;
  gl_Position = vec4(a_position, 0.0, 1.0);
}`;

const SHADER_FS = `precision highp float;
uniform float u_time;
uniform vec2 u_resolution;
uniform vec2 u_mouse;
varying vec2 v_texCoord;
void main() {
    vec2 uv = v_texCoord;
    vec2 p = uv * 2.0 - 1.0;
    p.x *= u_resolution.x / u_resolution.y;
    float t = u_time * 0.15;
    float noise = 0.0;
    for(float i = 1.0; i < 4.0; i++){
        p += vec2(sin(t * i + p.y * 1.5), cos(t * i * 0.8 + p.x * 1.2)) * 0.3;
        noise += (1.0 / i) * abs(sin(length(p) * 2.0 - t * 2.0));
    }
    vec3 color1 = vec3(0.04, 0.04, 0.05);
    vec3 color2 = vec3(0.48, 0.35, 0.97);
    vec3 color3 = vec3(0.0, 0.9, 0.95);
    vec3 color4 = vec3(0.1, 0.2, 0.8);
    vec3 finalColor = mix(color1, color4, clamp(noise * 0.4, 0.0, 1.0));
    finalColor = mix(finalColor, color2, clamp(pow(noise, 2.5) * 0.6, 0.0, 1.0));
    vec2 m = u_mouse / u_resolution;
    float dist = length(v_texCoord - m);
    finalColor += color3 * (0.15 / (dist + 0.4)) * 0.5;
    float vignette = 1.0 - length(uv - 0.5) * 0.8;
    gl_FragColor = vec4(finalColor * vignette, 1.0);
}`;

function HeroShader() {
  const canvasRef = useRef(null);
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const syncSize = () => { const w = canvas.clientWidth || 1280; const h = canvas.clientHeight || 720; if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } };
    const ro = new ResizeObserver(syncSize); ro.observe(canvas); syncSize();
    const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
    if (!gl) return;
    const cs = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; };
    const prog = gl.createProgram();
    gl.attachShader(prog, cs(gl.VERTEX_SHADER, SHADER_VS)); gl.attachShader(prog, cs(gl.FRAGMENT_SHADER, SHADER_FS)); gl.linkProgram(prog); gl.useProgram(prog);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1,1,-1,-1,1,1,1]), gl.STATIC_DRAW);
    const pos = gl.getAttribLocation(prog, 'a_position'); gl.enableVertexAttribArray(pos); gl.vertexAttribPointer(pos, 2, gl.FLOAT, false, 0, 0);
    const uTime = gl.getUniformLocation(prog, 'u_time'); const uRes = gl.getUniformLocation(prog, 'u_resolution'); const uMouse = gl.getUniformLocation(prog, 'u_mouse');
    let mouse = { x: canvas.width / 2, y: canvas.height / 2 };
    const handleMouse = (e) => { const rect = canvas.getBoundingClientRect(); if (rect.width && rect.height) { mouse.x = ((e.clientX - rect.left) / rect.width) * canvas.width; mouse.y = (1.0 - (e.clientY - rect.top) / rect.height) * canvas.height; } };
    window.addEventListener('mousemove', handleMouse);
    let rafId;
    function render(t) { syncSize(); gl.viewport(0, 0, canvas.width, canvas.height); if (uTime) gl.uniform1f(uTime, t * 0.001); if (uRes) gl.uniform2f(uRes, canvas.width, canvas.height); if (uMouse) gl.uniform2f(uMouse, mouse.x, mouse.y); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); rafId = requestAnimationFrame(render); }
    render(0);
    return () => { cancelAnimationFrame(rafId); window.removeEventListener('mousemove', handleMouse); ro.disconnect(); };
  }, []);
  return <canvas ref={canvasRef} className="absolute inset-0 w-full h-full opacity-60" style={{ display: 'block' }} />;
}

const features = [
  { icon: 'rocket_launch', title: 'One-Click Deployments', description: 'Deploy to AWS, Docker, and more with a single click. Auto-detect your framework and build configuration.' },
  { icon: 'cloud_sync', title: 'Multi-Cloud Support', description: 'Connect AWS, GCP, or Azure accounts. Manage all your cloud infrastructure from one unified dashboard.' },
  { icon: 'monitor_heart', title: 'Real-Time Monitoring', description: 'Track deployment health, server status, and application metrics with live dashboards and alerts.' },
  { icon: 'integration_instructions', title: 'CI/CD Pipelines', description: 'Integrate with Jenkins, GitHub Actions, and Docker for automated build and deployment pipelines.' },
  { icon: 'lock', title: 'Enterprise Security', description: 'JWT authentication, role-based access, encrypted secrets, and audit logging built-in.' },
  { icon: 'terminal', title: 'CLI & API Access', description: 'Full REST API and CLI tools for programmatic control of your entire deployment infrastructure.' },
];

export default function LandingPage() {
  return (
    <div className="bg-background text-on-surface font-body-md">
      {/* Navbar */}
      <nav className="fixed top-0 w-full z-50 bg-background/80 backdrop-blur-md border-b border-border-glass">
        <div className="max-w-container-max mx-auto px-grid-margin flex items-center justify-between h-16">
          <Link to="/" className="text-primary font-section-header text-2xl font-bold tracking-tighter">DeployHub</Link>
          <div className="hidden md:flex items-center gap-8">
            <a href="#features" className="text-on-surface-variant text-sm hover:text-on-surface transition-colors">Features</a>
            <a href="#how-it-works" className="text-on-surface-variant text-sm hover:text-on-surface transition-colors">How it Works</a>
            <a href="#pricing" className="text-on-surface-variant text-sm hover:text-on-surface transition-colors">Pricing</a>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/login" className="px-4 py-2 text-sm text-on-surface-variant hover:text-on-surface transition-colors font-semibold">Sign In</Link>
            <Link to="/register" className="glow-button-primary px-5 py-2 rounded-lg text-on-primary-container text-sm font-semibold">Get Started</Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="relative min-h-screen flex items-center justify-center overflow-hidden">
        <div className="absolute inset-0 z-0 shader-container"><HeroShader /></div>
        <div className="absolute inset-0 pointer-events-none opacity-10" style={{ backgroundImage: 'radial-gradient(#ffffff 1px, transparent 1px)', backgroundSize: '40px 40px' }} />
        <div className="relative z-10 text-center max-w-4xl mx-auto px-6 pt-16">
          <div className="inline-block px-4 py-1.5 bg-primary/10 border border-primary/30 rounded-full mb-8">
            <span className="font-label-caps text-label-caps text-primary uppercase">Cloud-Native PaaS Platform</span>
          </div>
          <h1 className="font-hero-lg text-hero-lg text-on-surface mb-6">
            Automate Your{' '}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-accent-purple to-accent-cyan">DevOps</span>
          </h1>
          <p className="text-on-surface-variant font-body-lg text-body-lg max-w-2xl mx-auto mb-12">
            The enterprise orchestration engine for modern cloud-native architecture. Deploy, monitor, and scale your applications with confidence.
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link to="/register" className="glowing-button text-white px-8 py-4 rounded-lg font-semibold text-lg flex items-center gap-2">
              Start Deploying <span className="material-symbols-outlined">arrow_forward</span>
            </Link>
            <a href="#features" className="px-8 py-4 rounded-lg bg-surface-elevated border border-border-glass text-on-surface font-semibold text-lg hover:bg-surface-variant transition-all">
              Explore Features
            </a>
          </div>
        </div>
        <div className="absolute -bottom-32 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-accent-purple/20 blur-[120px] rounded-full" />
      </section>

      {/* Features */}
      <section id="features" className="py-32 px-grid-margin max-w-container-max mx-auto">
        <div className="text-center mb-16">
          <h2 className="font-section-header text-4xl font-bold text-on-surface mb-4">Everything You Need</h2>
          <p className="text-on-surface-variant text-lg max-w-xl mx-auto">A complete platform for deploying, managing, and monitoring your applications.</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter">
          {features.map((f, i) => (
            <div key={i} className="glass-card glass-card-hover rounded-2xl p-8 relative overflow-hidden group">
              <div className={`w-12 h-12 rounded-xl ${i % 3 === 0 ? 'bg-primary/10 text-primary' : i % 3 === 1 ? 'bg-accent-cyan/10 text-accent-cyan' : 'bg-tertiary/10 text-tertiary'} flex items-center justify-center mb-6`}>
                <span className="material-symbols-outlined">{f.icon}</span>
              </div>
              <h3 className="text-lg font-semibold text-on-surface mb-3">{f.title}</h3>
              <p className="text-on-surface-variant text-sm leading-relaxed">{f.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it Works */}
      <section id="how-it-works" className="py-32 bg-surface-container-lowest">
        <div className="max-w-container-max mx-auto px-grid-margin">
          <div className="text-center mb-16">
            <h2 className="font-section-header text-4xl font-bold text-on-surface mb-4">How It Works</h2>
            <p className="text-on-surface-variant text-lg">Three simple steps to deploy your application.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              { step: '01', title: 'Connect', desc: 'Link your GitHub repository and cloud accounts.' },
              { step: '02', title: 'Configure', desc: 'Auto-detect your framework or customize build settings.' },
              { step: '03', title: 'Deploy', desc: 'One click to build, test, and deploy to production.' },
            ].map((s, i) => (
              <div key={i} className="text-center">
                <div className="w-16 h-16 rounded-2xl bg-primary-container flex items-center justify-center mx-auto mb-6">
                  <span className="font-section-header text-2xl font-bold text-on-primary-container">{s.step}</span>
                </div>
                <h3 className="text-xl font-semibold text-on-surface mb-3">{s.title}</h3>
                <p className="text-on-surface-variant text-sm">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-32 px-grid-margin">
        <div className="max-w-container-max mx-auto text-center relative">
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[300px] bg-accent-purple/15 blur-[100px] rounded-full" />
          <div className="relative z-10">
            <h2 className="font-section-header text-4xl font-bold text-on-surface mb-6">Ready to Deploy?</h2>
            <p className="text-on-surface-variant text-lg max-w-xl mx-auto mb-10">
              Join thousands of teams using DeployHub to ship faster and more reliably.
            </p>
            <Link to="/register" className="glowing-button text-white px-10 py-4 rounded-lg font-semibold text-lg inline-flex items-center gap-2">
              Get Started Free <span className="material-symbols-outlined">arrow_forward</span>
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border-glass bg-background py-stack-lg">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-gutter px-grid-margin max-w-container-max mx-auto">
          <div className="md:col-span-1">
            <p className="font-label-caps text-label-caps text-primary uppercase mb-4">DeployHub</p>
            <p className="text-sm text-outline leading-relaxed max-w-xs">High-performance cloud infrastructure management for modern engineering teams.</p>
          </div>
          <div>
            <p className="text-xs font-bold text-on-surface mb-4 uppercase tracking-widest">Platform</p>
            <ul className="space-y-2 text-sm text-outline">
              <li><a className="hover:text-accent-cyan transition-colors" href="#features">Features</a></li>
              <li><a className="hover:text-accent-cyan transition-colors" href="#how-it-works">How it Works</a></li>
              <li><a className="hover:text-accent-cyan transition-colors" href="#">Documentation</a></li>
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
          </div>
        </div>
      </footer>
    </div>
  );
}
