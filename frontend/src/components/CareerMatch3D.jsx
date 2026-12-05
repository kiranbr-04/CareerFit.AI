import React, { Component, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Environment, Float, Line, RoundedBox } from "@react-three/drei";
import { motion, useReducedMotion } from "framer-motion";
import { Briefcase, CheckCircle2, FileText, GitCompare } from "lucide-react";
import * as THREE from "three";

const FLOATING_SKILLS = [
  {
    label: "Python",
    tone: "border-blue-200/90 bg-white/95 text-blue-700",
    dot: "bg-blue-500",
    posClass: "left-3 top-3 sm:left-5 sm:top-5",
  },
  {
    label: "SQL",
    tone: "border-indigo-200/90 bg-white/95 text-indigo-700",
    dot: "bg-indigo-500",
    posClass: "right-3 top-3 sm:right-5 sm:top-5",
  },
  {
    label: "JavaScript",
    tone: "border-cyan-200/90 bg-white/95 text-cyan-800",
    dot: "bg-cyan-500",
    posClass: "left-3 top-14 sm:bottom-20 sm:left-5 sm:top-auto",
  },
  {
    label: "Communication",
    tone: "border-violet-200/90 bg-white/95 text-violet-700",
    dot: "bg-violet-500",
    posClass: "right-3 top-14 sm:bottom-20 sm:right-5 sm:top-auto",
  },
];

class WebGLErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

function ConnectionArc({ start, mid, end, speed, phaseOffset, color, reducedMotion }) {
  const pulseRef = useRef(null);

  const { curve, points } = useMemo(() => {
    const qCurve = new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(...start),
      new THREE.Vector3(...mid),
      new THREE.Vector3(...end)
    );
    return {
      curve: qCurve,
      points: qCurve.getPoints(28),
    };
  }, [start, mid, end]);

  useFrame((state) => {
    if (!pulseRef.current) return;
    const t = reducedMotion
      ? 0.5
      : (state.clock.elapsedTime * speed + phaseOffset) % 1;
    const pos = curve.getPoint(t);
    pulseRef.current.position.copy(pos);
  });

  return (
    <group>
      <Line points={points} color={color} lineWidth={1.6} transparent opacity={0.55} />
      <mesh ref={pulseRef}>
        <sphereGeometry args={[0.055, 12, 12]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={1.1}
          roughness={0.2}
        />
      </mesh>
    </group>
  );
}

function FloatingParticles({ count }) {
  const pointsRef = useRef(null);

  const positions = useMemo(() => {
    const arr = new Float32Array(count * 3);
    for (let i = 0; i < count; i += 1) {
      arr[i * 3] = ((i * 73) % 100) / 14 - 3.5;
      arr[i * 3 + 1] = ((i * 41) % 100) / 22 - 2.2;
      arr[i * 3 + 2] = ((i * 29) % 100) / 35 - 2.2;
    }
    return arr;
  }, [count]);

  useFrame((state) => {
    if (!pointsRef.current) return;
    pointsRef.current.rotation.y = state.clock.elapsedTime * 0.04;
  });

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial color="#60a5fa" size={0.055} transparent opacity={0.55} sizeAttenuation />
    </points>
  );
}

function CareerMatchingAssembly({ isMobile, reducedMotion }) {
  const rootRef = useRef(null);
  const resumeRef = useRef(null);
  const jdRef = useRef(null);
  const matchRingRef = useRef(null);

  useFrame((state, delta) => {
    const t = state.clock.elapsedTime;
    const targetX = isMobile || reducedMotion ? 0.05 : -state.pointer.y * 0.14;
    const targetY = isMobile || reducedMotion ? 0 : state.pointer.x * 0.24;

    if (rootRef.current) {
      rootRef.current.rotation.x += (targetX - rootRef.current.rotation.x) * Math.min(1, delta * 3.5);
      rootRef.current.rotation.y += (targetY - rootRef.current.rotation.y) * Math.min(1, delta * 3.5);
    }

    if (!reducedMotion && resumeRef.current) {
      resumeRef.current.position.y = Math.sin(t * 1.15) * 0.11;
      resumeRef.current.rotation.z = 0.06 + Math.sin(t * 0.8) * 0.02;
    }

    if (!reducedMotion && jdRef.current) {
      jdRef.current.position.y = Math.cos(t * 1.05 + 1.1) * 0.12;
      jdRef.current.rotation.z = -0.06 + Math.cos(t * 0.85) * 0.02;
    }

    if (!reducedMotion && matchRingRef.current) {
      matchRingRef.current.rotation.z += delta * 0.45;
    }
  });

  const sceneScale = isMobile ? 0.72 : 0.96;

  return (
    <group ref={rootRef} scale={sceneScale} position={[0, 0.12, 0]}>
      {/* Left 3D Resume Document Panel */}
      <group ref={resumeRef} position={[-1.78, 0, 0.18]} rotation={[0.04, 0.28, 0.06]}>
        <RoundedBox args={[1.55, 2.05, 0.1]} radius={0.1} smoothness={4}>
          <meshPhysicalMaterial
            color="#ffffff"
            roughness={0.18}
            metalness={0.05}
            clearcoat={0.85}
            clearcoatRoughness={0.15}
          />
        </RoundedBox>
        {/* Document Accent Header */}
        <mesh position={[0, 0.72, 0.06]}>
          <boxGeometry args={[1.25, 0.26, 0.02]} />
          <meshStandardMaterial color="#2563eb" roughness={0.25} />
        </mesh>
        {/* Resume Profile Avatar */}
        <mesh position={[-0.45, 0.36, 0.06]}>
          <circleGeometry args={[0.14, 24]} />
          <meshStandardMaterial color="#06b6d4" roughness={0.3} />
        </mesh>
        {/* Resume Content Bars */}
        {[
          { y: 0.39, x: 0.16, w: 0.78, color: "#94a3b8" },
          { y: 0.27, x: 0.12, w: 0.7, color: "#cbd5e1" },
          { y: -0.02, x: 0, w: 1.18, color: "#e2e8f0" },
          { y: -0.22, x: -0.08, w: 1.02, color: "#dbeafe" },
          { y: -0.44, x: 0, w: 1.18, color: "#e2e8f0" },
          { y: -0.66, x: -0.14, w: 0.9, color: "#bfdbfe" },
        ].map((bar, idx) => (
          <mesh key={idx} position={[bar.x, bar.y, 0.06]}>
            <boxGeometry args={[bar.w, 0.09, 0.02]} />
            <meshStandardMaterial color={bar.color} roughness={0.35} />
          </mesh>
        ))}
      </group>

      {/* Right 3D Job Description Panel */}
      <group ref={jdRef} position={[1.78, 0, -0.05]} rotation={[0.04, -0.28, -0.06]}>
        <RoundedBox args={[1.55, 2.05, 0.1]} radius={0.1} smoothness={4}>
          <meshPhysicalMaterial
            color="#f8fafc"
            roughness={0.16}
            metalness={0.08}
            clearcoat={0.85}
          />
        </RoundedBox>
        {/* JD Header Pill */}
        <mesh position={[0, 0.72, 0.06]}>
          <boxGeometry args={[1.25, 0.26, 0.02]} />
          <meshStandardMaterial color="#7c3aed" roughness={0.25} />
        </mesh>
        {/* JD Requirement Rows with check dots */}
        {[0.32, 0.04, -0.24, -0.52].map((yPos, idx) => (
          <group key={idx} position={[0, yPos, 0.06]}>
            <mesh position={[-0.48, 0, 0]}>
              <circleGeometry args={[0.065, 16]} />
              <meshStandardMaterial
                color={idx < 3 ? "#10b981" : "#6366f1"}
                emissive={idx < 3 ? "#10b981" : "#6366f1"}
                emissiveIntensity={0.35}
              />
            </mesh>
            <mesh position={[0.1, 0, 0]}>
              <boxGeometry args={[0.92, 0.1, 0.02]} />
              <meshStandardMaterial color={idx % 2 === 0 ? "#cbd5e1" : "#e0e7ff"} />
            </mesh>
          </group>
        ))}
      </group>

      {/* Central Animated Match Node */}
      <Float
        speed={reducedMotion ? 0 : 2.1}
        rotationIntensity={reducedMotion ? 0 : 0.2}
        floatIntensity={reducedMotion ? 0 : 0.28}
      >
        <group position={[0, 0, 0.35]}>
          <mesh ref={matchRingRef}>
            <torusGeometry args={[0.56, 0.045, 16, 48]} />
            <meshStandardMaterial
              color="#06b6d4"
              emissive="#2563eb"
              emissiveIntensity={0.5}
              metalness={0.65}
              roughness={0.2}
            />
          </mesh>
          <mesh rotation={[Math.PI / 4, Math.PI / 4, 0]}>
            <octahedronGeometry args={[0.31, 0]} />
            <meshPhysicalMaterial
              color="#4f46e5"
              emissive="#2563eb"
              emissiveIntensity={0.45}
              roughness={0.12}
              metalness={0.25}
              clearcoat={1}
            />
          </mesh>
        </group>
      </Float>

      {/* Animated Bezier Skill-to-JD Connections */}
      <ConnectionArc
        start={[-1.05, 0.45, 0.2]}
        mid={[0, 0.72, 0.55]}
        end={[1.05, 0.35, 0.05]}
        speed={0.42}
        phaseOffset={0}
        color="#2563eb"
        reducedMotion={reducedMotion}
      />
      <ConnectionArc
        start={[-1.05, 0.0, 0.2]}
        mid={[0, 0.0, 0.42]}
        end={[1.05, 0.05, 0.05]}
        speed={0.38}
        phaseOffset={0.35}
        color="#06b6d4"
        reducedMotion={reducedMotion}
      />
      <ConnectionArc
        start={[-1.05, -0.45, 0.2]}
        mid={[0, -0.7, 0.52]}
        end={[1.05, -0.35, 0.05]}
        speed={0.46}
        phaseOffset={0.68}
        color="#7c3aed"
        reducedMotion={reducedMotion}
      />

      {!isMobile && <FloatingParticles count={28} />}
    </group>
  );
}

function CareerMatchFallback() {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-4 rounded-3xl bg-gradient-to-br from-blue-50 via-white to-violet-50 p-6 text-center">
      <div className="flex items-center gap-4">
        <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-blue-200 bg-white text-blue-600 shadow-sm">
          <FileText size={26} strokeWidth={2} />
        </div>
        <div className="flex h-11 w-11 items-center justify-center rounded-full bg-gradient-to-br from-blue-600 to-violet-600 text-white shadow-glass">
          <GitCompare size={20} strokeWidth={2} />
        </div>
        <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-violet-200 bg-white text-violet-600 shadow-sm">
          <Briefcase size={26} strokeWidth={2} />
        </div>
      </div>
      <div className="text-sm font-semibold text-slate-800">
        Resume &amp; Job Description Alignment Preview
      </div>
    </div>
  );
}

export default function CareerMatch3D() {
  const prefersReducedMotion = useReducedMotion();
  const [isMobile, setIsMobile] = useState(() =>
    typeof window !== "undefined" ? window.innerWidth < 640 : false
  );
  const [displayPercent, setDisplayPercent] = useState(prefersReducedMotion ? 86 : 42);

  useEffect(() => {
    const mq = window.matchMedia("(max-width: 639px)");
    const onChange = (e) => setIsMobile(e.matches);
    setIsMobile(mq.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    if (prefersReducedMotion) {
      setDisplayPercent(86);
      return undefined;
    }
    let frame = 0;
    const target = 86;
    const start = 48;
    const duration = 1100;
    const startTime = performance.now();

    const step = (now) => {
      const progress = Math.min(1, (now - startTime) / duration);
      const eased = 1 - (1 - progress) ** 3;
      setDisplayPercent(Math.round(start + (target - start) * eased));
      if (progress < 1) {
        frame = requestAnimationFrame(step);
      }
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [prefersReducedMotion]);

  const radius = 17;
  const circumference = 2 * Math.PI * radius;
  const strokeOffset = circumference * (1 - displayPercent / 100);

  return (
    <div
      className="relative h-[320px] w-full overflow-hidden rounded-3xl border border-blue-100/90 bg-gradient-to-br from-blue-50/85 via-white to-violet-50/85 shadow-glass sm:h-[390px] lg:h-[450px]"
      aria-label="Interactive 3D career matching visualization between resume and job description"
    >
      {/* Subtle Ambient Glows */}
      <div
        className="pointer-events-none absolute -top-16 right-4 h-44 w-44 rounded-full bg-violet-400/20 blur-3xl"
        aria-hidden="true"
      />
      <div
        className="pointer-events-none absolute -bottom-16 left-4 h-44 w-44 rounded-full bg-blue-400/20 blur-3xl"
        aria-hidden="true"
      />

      {/* Interactive 3D Three.js Canvas */}
      <WebGLErrorBoundary fallback={<CareerMatchFallback />}>
        <Canvas
          dpr={isMobile ? [1, 1.25] : [1, 1.6]}
          camera={{ position: [0, 0, isMobile ? 5.6 : 4.85], fov: 42 }}
          gl={{ antialias: !isMobile, alpha: true, powerPreference: "high-performance" }}
        >
          <ambientLight intensity={0.9} />
          <directionalLight position={[4, 6, 5]} intensity={1.35} color="#ffffff" />
          <pointLight position={[-4, -2, 3]} intensity={0.75} color="#2563eb" />
          <pointLight position={[4, 2, -2]} intensity={0.75} color="#7c3aed" />
          <Suspense fallback={null}>
            <CareerMatchingAssembly
              isMobile={isMobile}
              reducedMotion={Boolean(prefersReducedMotion)}
            />
            <Environment preset="city" />
          </Suspense>
        </Canvas>
      </WebGLErrorBoundary>

      {/* Staggered Floating Skill Tags (Compact & Non-overlapping) */}
      {FLOATING_SKILLS.map((skill, index) => (
        <motion.div
          key={skill.label}
          initial={prefersReducedMotion ? { opacity: 1 } : { opacity: 0, y: 10, scale: 0.94 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.4, delay: 0.12 + index * 0.09 }}
          className={`pointer-events-none absolute z-10 inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold shadow-sm backdrop-blur-sm sm:px-3 sm:py-1.5 sm:text-xs ${skill.tone} ${skill.posClass}`}
        >
          <span className={`h-1.5 w-1.5 rounded-full ${skill.dot}`} />
          <span>{skill.label}</span>
        </motion.div>
      ))}

      {/* Bottom Match Percentage HUD Bar */}
      <div className="glass-panel pointer-events-none absolute bottom-3 left-3 right-3 z-10 flex items-center justify-between gap-2.5 rounded-2xl px-3 py-2 shadow-sm sm:bottom-4 sm:left-4 sm:right-4 sm:px-4 sm:py-2.5">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="relative flex h-10 w-10 shrink-0 items-center justify-center">
            <svg className="h-10 w-10 -rotate-90" viewBox="0 0 42 42" aria-hidden="true">
              <circle
                cx="21"
                cy="21"
                r={radius}
                fill="none"
                stroke="#e2e8f0"
                strokeWidth="3.5"
              />
              <circle
                cx="21"
                cy="21"
                r={radius}
                fill="none"
                stroke="url(#careerGaugeGradient)"
                strokeWidth="3.5"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={strokeOffset}
              />
              <defs>
                <linearGradient id="careerGaugeGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#2563eb" />
                  <stop offset="100%" stopColor="#7c3aed" />
                </linearGradient>
              </defs>
            </svg>
            <span className="absolute text-[10px] font-bold text-slate-900">
              {displayPercent}%
            </span>
          </div>

          <div className="min-w-0">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-900 sm:text-sm">
              <CheckCircle2 size={14} strokeWidth={2} className="shrink-0 text-emerald-600" />
              <span className="truncate">Sample Career Match Preview</span>
            </div>
            <p className="truncate text-[11px] text-slate-500">
              Illustrative preview · Resume to Role alignment
            </p>
          </div>
        </div>

        <span className="hidden shrink-0 rounded-lg border border-blue-100 bg-blue-50/90 px-2.5 py-1 text-[11px] font-semibold text-blue-700 sm:inline">
          Move cursor
        </span>
      </div>
    </div>
  );
}
