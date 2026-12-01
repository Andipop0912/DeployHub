import { useState, useEffect, useRef } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';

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

function ShaderBackground() {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    function syncSize() {
      const w = canvas.clientWidth || 1280;
      const h = canvas.clientHeight || 720;
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }
    }

    const ro = new ResizeObserver(syncSize);
    ro.observe(canvas);
    syncSize();

    const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
    if (!gl) return;

    function cs(type, src) {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return s;
    }

    const prog = gl.createProgram();
    gl.attachShader(prog, cs(gl.VERTEX_SHADER, SHADER_VS));
    gl.attachShader(prog, cs(gl.FRAGMENT_SHADER, SHADER_FS));
    gl.linkProgram(prog);
    gl.useProgram(prog);

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, 1,1]), gl.STATIC_DRAW);

    const pos = gl.getAttribLocation(prog, 'a_position');
    gl.enableVertexAttribArray(pos);
    gl.vertexAttribPointer(pos, 2, gl.FLOAT, false, 0, 0);

    const uTime = gl.getUniformLocation(prog, 'u_time');
    const uRes = gl.getUniformLocation(prog, 'u_resolution');
    const uMouse = gl.getUniformLocation(prog, 'u_mouse');

    let mouse = { x: canvas.width / 2, y: canvas.height / 2 };
    const handleMouse = (e) => {
      const rect = canvas.getBoundingClientRect();
      if (rect.width && rect.height) {
        mouse.x = ((e.clientX - rect.left) / rect.width) * canvas.width;
        mouse.y = (1.0 - (e.clientY - rect.top) / rect.height) * canvas.height;
      }
    };
    window.addEventListener('mousemove', handleMouse);

    let rafId;
    function render(t) {
      syncSize();
      gl.viewport(0, 0, canvas.width, canvas.height);
      if (uTime) gl.uniform1f(uTime, t * 0.001);
      if (uRes) gl.uniform2f(uRes, canvas.width, canvas.height);
      if (uMouse) gl.uniform2f(uMouse, mouse.x, mouse.y);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      rafId = requestAnimationFrame(render);
    }
    render(0);

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('mousemove', handleMouse);
      ro.disconnect();
    };
  }, []);

  return <canvas ref={canvasRef} className="absolute inset-0 w-full h-full" style={{ display: 'block' }} />;
}

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const glowRef = useRef(null);

  useEffect(() => {
    if (isAuthenticated) navigate('/dashboard', { replace: true });
  }, [isAuthenticated, navigate]);

  useEffect(() => {
    const handleMove = (e) => {
      if (glowRef.current) {
        const moveX = (e.clientX - window.innerWidth / 2) / 25;
        const moveY = (e.clientY - window.innerHeight / 2) / 25;
        glowRef.current.style.transform = `translate(${moveX}px, ${moveY}px)`;
      }
    };
    document.addEventListener('mousemove', handleMove);
    return () => document.removeEventListener('mousemove', handleMove);
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      toast.error('Please fill in all fields');
      return;
    }
    setLoading(true);
    try {
      await login(email, password);
      toast.success('Login successful');
      navigate('/dashboard');
    } catch (err) {
      if (err.data?.error) {
        const errorDetails = Object.values(err.data.error).join('. ');
        toast.error(errorDetails || err.data.message || 'Login failed');
      } else {
        toast.error(err.data?.message || err.message || 'Login failed');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex h-screen w-full bg-background text-on-surface font-body-md overflow-hidden">
      {/* Left Side: Visual Experience */}
      <section className="hidden lg:flex lg:w-3/5 relative bg-surface-container-lowest items-center justify-center p-grid-margin overflow-hidden">
        {/* Shader Background */}
        <div className="absolute inset-0 z-0 opacity-60 shader-container">
          <ShaderBackground />
        </div>

        {/* Branding Overlay */}
        <div className="relative z-10 flex flex-col items-center text-center space-y-stack-md">
          <div className="mb-stack-lg">
            <span className="text-primary font-section-header text-section-header tracking-tighter">DeployHub</span>
          </div>
          <h1 className="font-section-header text-6xl font-bold text-on-surface max-w-lg leading-tight">
            Simplify the <span className="text-transparent bg-clip-text bg-gradient-to-r from-accent-purple to-accent-cyan">complex.</span>
          </h1>
          <p className="text-on-surface-variant font-body-md max-w-sm">
            The enterprise orchestration engine for modern cloud-native architecture.
          </p>
        </div>

        {/* Dot Grid */}
        <div
          className="absolute inset-0 pointer-events-none opacity-10"
          style={{ backgroundImage: 'radial-gradient(#ffffff 1px, transparent 1px)', backgroundSize: '40px 40px' }}
        />
      </section>

      {/* Right Side: Auth Form */}
      <section className="w-full lg:w-2/5 flex items-center justify-center p-6 sm:p-12 relative">
        <div ref={glowRef} className="bg-glow-effect top-1/4 right-1/4" />

        <div className="w-full max-w-md">
          {/* Mobile Logo */}
          <div className="lg:hidden flex justify-center mb-stack-lg">
            <span className="text-primary font-section-header text-section-header tracking-tighter">DeployHub</span>
          </div>

          <div className="glass-card rounded-xl p-8 sm:p-10 shadow-2xl">
            <div className="mb-10 text-center lg:text-left">
              <h2 className="font-section-header text-section-header text-on-surface">Welcome back</h2>
              <p className="text-on-surface-variant font-body-md mt-2">Enter your credentials to access your dashboard.</p>
            </div>

             <form className="space-y-6" onSubmit={handleSubmit}>
              <div className="space-y-2">
                <label className="font-label-caps text-label-caps text-outline block" htmlFor="email">USERNAME OR EMAIL ADDRESS</label>
                <div className="relative">
                  <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-sm">mail</span>
                  <input
                    className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 pl-10 pr-4 text-on-surface font-body-md input-focus-cyan transition-all placeholder:text-outline/50"
                    id="email"
                    placeholder="username or name@company.com"
                    type="text"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex justify-between items-center">
                  <label className="font-label-caps text-label-caps text-outline block" htmlFor="password">PASSWORD</label>
                  <Link to="/forgot-password" className="text-accent-cyan font-label-caps text-[10px] hover:underline transition-all">
                    FORGOT PASSWORD?
                  </Link>
                </div>
                <div className="relative">
                  <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-sm">lock</span>
                  <input
                    className="w-full bg-surface-container-low border border-border-glass rounded-lg py-3 pl-10 pr-10 text-on-surface font-body-md input-focus-cyan transition-all placeholder:text-outline/50"
                    id="password"
                    placeholder="••••••••"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                  />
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

              <div className="flex items-center space-x-2">
                <input
                  className="w-4 h-4 rounded border-border-glass bg-surface-container-low text-accent-purple focus:ring-accent-purple focus:ring-offset-background"
                  id="remember"
                  type="checkbox"
                />
                <label className="font-body-md text-sm text-on-surface-variant" htmlFor="remember">Remember this device</label>
              </div>

              <button
                className="w-full glowing-button text-white font-section-header py-4 rounded-lg flex items-center justify-center space-x-2 mt-4 disabled:opacity-50 disabled:cursor-not-allowed"
                type="submit"
                disabled={loading}
              >
                <span>{loading ? 'Signing in...' : 'Login'}</span>
                {!loading && <span className="material-symbols-outlined text-sm">arrow_forward</span>}
              </button>
            </form>

            <div className="mt-10 pt-8 border-t border-border-glass text-center">
              <p className="text-on-surface-variant font-body-md">
                Don&apos;t have an account?{' '}
                <Link to="/register" className="text-accent-cyan font-medium hover:text-secondary-fixed transition-colors">Sign up</Link>
              </p>
            </div>
          </div>

          {/* Footer Links */}
          <footer className="mt-8 flex justify-center space-x-6 text-outline font-label-caps text-[10px]">
            <a className="hover:text-on-surface transition-colors" href="#">SYSTEM STATUS</a>
            <a className="hover:text-on-surface transition-colors" href="#">PRIVACY POLICY</a>
            <a className="hover:text-on-surface transition-colors" href="#">SUPPORT</a>
          </footer>
        </div>
      </section>
    </main>
  );
}
