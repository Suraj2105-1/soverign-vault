// @ts-nocheck
import { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard, KeyRound, IdCard, FileSignature,
  ShieldCheck, Activity, Cpu, Layers, Network, Lock,
  ChevronDown, CheckCircle2, CheckCircle, Hexagon, ArrowRight,
  QrCode, ScanLine, Copy, Building, 
  Landmark, Briefcase, Home, Plane, ShieldAlert, Bitcoin, Radio, Gamepad2, Scale, ShoppingBag, Globe
} from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';

/* ─────────────────────────────────────────
   TYPES
───────────────────────────────────────── */
interface Participant {
  id: number; name: string; secret: string;
  commitments: string[]; shares: { [key: number]: string };
  status: 'idle' | 'round1_done' | 'shares_sent' | 'verified' | 'refreshed';
}
interface DIDDoc {
  id: string; controller: string; publicKey: string; ipfsPointer: string; updated: string;
}
interface VC {
  id: string; type: string[]; issuer: string; validFrom: string; expirationDate?: string;
  credentialSubject: { id: string; name?: string; degree?: string; gpa?: string; age?: number; income?: number; portalType?: string; attachmentCID?: string; [key: string]: any };
  credentialStatus: { id: string; type: string; statusListIndex: number };
  proof?: { type: string; proofPurpose: string; verificationMethod: string; groupId: string; r: string; s: string; v: number };
}
interface PresentationRequest {
  proofType: number;
  minAge?: number;
  minIncome?: number;
  minCreditScore?: number;
  timestamp: number;
}
interface CredentialRequest {
  id: string;
  holderDID: string;
  portalType: string;
  institutionName?: string;
  status: 'pending' | 'issued';
  timestamp: string;
}
type Tab = 'dashboard' | 'dkg' | 'did' | 'issuer' | 'prover' | 'verifier';

/* ─────────────────────────────────────────
   CARD TILT HOOK
───────────────────────────────────────── */
function useCardTilt() {
  const ref = useRef<HTMLDivElement>(null);
  const handleMouseMove = useCallback((e: React.MouseEvent<HTMLDivElement>) => {
    const el = ref.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const rx = ((e.clientY - cy) / rect.height) * -7;
    const ry = ((e.clientX - cx) / rect.width) * 7;
    el.style.setProperty('--rx', `${rx}deg`);
    el.style.setProperty('--ry', `${ry}deg`);
    el.style.setProperty('--sx', `${((e.clientX - rect.left) / rect.width) * 100}%`);
    el.style.setProperty('--sy', `${((e.clientY - rect.top) / rect.height) * 100}%`);
  }, []);
  const handleMouseLeave = useCallback(() => {
    const el = ref.current;
    if (!el) return;
    el.style.setProperty('--rx', '0deg');
    el.style.setProperty('--ry', '0deg');
  }, []);
  return { ref, onMouseMove: handleMouseMove, onMouseLeave: handleMouseLeave };
}

/* ─────────────────────────────────────────
   ENERGY TRAIL CANVAS
───────────────────────────────────────── */
function EnergyCanvas() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current; if (!canvas) return;
    const ctx = canvas.getContext('2d'); if (!ctx) return;
    let raf: number;
    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    resize();
    window.addEventListener('resize', resize);

    type P = { x: number; y: number; vx: number; vy: number; trail: { x: number; y: number }[]; r: number; life: number };
    const spawn = (): P => ({
      x: Math.random() * canvas.width,
      y: canvas.height + 10,
      vx: (Math.random() - 0.5) * 0.6,
      vy: -(Math.random() * 0.7 + 0.3),
      trail: [],
      r: Math.random() * 1.5 + 0.5,
      life: 1,
    });
    const particles: P[] = Array.from({ length: 35 }, spawn);

    const draw = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      particles.forEach((p, i) => {
        p.trail.push({ x: p.x, y: p.y });
        if (p.trail.length > 22) p.trail.shift();
        p.x += p.vx;
        p.y += p.vy;
        p.vx += Math.sin(Date.now() / 2000 + i) * 0.01;

        // Draw trail
        for (let t = 0; t < p.trail.length - 1; t++) {
          const alpha = (t / p.trail.length) * 0.55 * p.life;
          ctx.beginPath();
          ctx.moveTo(p.trail[t].x, p.trail[t].y);
          ctx.lineTo(p.trail[t + 1].x, p.trail[t + 1].y);
          ctx.strokeStyle = `rgba(255, 140, 0, ${alpha})`;
          ctx.lineWidth = (t / p.trail.length) * p.r * 2.5;
          ctx.lineCap = 'round';
          ctx.stroke();
        }

        // Draw head
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255, 200, 80, ${p.life * 0.9})`;
        ctx.shadowBlur = 6;
        ctx.shadowColor = 'rgba(255,140,0,0.8)';
        ctx.fill();
        ctx.shadowBlur = 0;

        if (p.y < -20) Object.assign(particles[i], spawn());
      });
      raf = requestAnimationFrame(draw);
    };
    draw();
    return () => { window.removeEventListener('resize', resize); cancelAnimationFrame(raf); };
  }, []);
  return <canvas ref={ref} className="bg-layer bg-canvas" style={{ zIndex: 1 }} />;
}

/* ─────────────────────────────────────────
   GLOBAL NETWORK MAP
───────────────────────────────────────── */
function GlobalNetwork() {
  return (
    <div style={{ position: 'fixed', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', zIndex: 1, pointerEvents: 'none', width: '100vw', height: '100vh', display: 'flex', justifyContent: 'center', alignItems: 'center', overflow: 'hidden' }}>
       <img src="/world-map.svg" alt="World Map" style={{ width: '110vw', height: '110vh', objectFit: 'cover', filter: 'drop-shadow(0 0 8px rgba(99, 102, 241, 0.4)) opacity(0.2)', position: 'absolute' }} />
       <svg style={{ position: 'absolute', width: '110vw', height: '110vh', overflow: 'visible', opacity: 0.6 }} viewBox="0 0 950 620" preserveAspectRatio="xMidYMid slice">
         <style>
           {`
             .network-arc {
               stroke-dasharray: 800;
               stroke-dashoffset: 800;
               animation: dash 5s ease-in-out infinite;
               filter: drop-shadow(0 0 3px rgba(239, 68, 68, 0.5));
             }
             @keyframes dash {
               0% { stroke-dashoffset: 800; opacity: 0; }
               20% { opacity: 1; }
               70% { stroke-dashoffset: 0; opacity: 1; }
               100% { stroke-dashoffset: 0; opacity: 0; }
             }
           `}
         </style>
         {/* NY to London */}
         <path className="network-arc" d="M 270 200 Q 360 140 450 160" stroke="#ef4444" strokeWidth="1.5" fill="none" />
         {/* London to Tokyo */}
         <path className="network-arc" d="M 450 160 Q 620 120 800 210" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '1s' }} />
         {/* London to South Africa */}
         <path className="network-arc" d="M 450 160 Q 450 300 530 420" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '2.5s' }} />
         {/* South Africa to India */}
         <path className="network-arc" d="M 530 420 Q 600 300 680 280" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '1.5s' }} />
         {/* India to Tokyo */}
         <path className="network-arc" d="M 680 280 Q 750 230 800 210" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '0.5s' }} />
         {/* Brazil to NY */}
         <path className="network-arc" d="M 320 380 Q 250 300 270 200" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '2s' }} />
         {/* Tokyo to Sydney */}
         <path className="network-arc" d="M 800 210 Q 880 350 820 480" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '3s' }} />
         {/* SF to NY */}
         <path className="network-arc" d="M 150 210 Q 210 180 270 200" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '0.8s' }} />
         {/* London to Dubai */}
         <path className="network-arc" d="M 450 160 Q 520 180 580 240" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '1.8s' }} />
         {/* Dubai to Singapore */}
         <path className="network-arc" d="M 580 240 Q 650 300 720 320" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '3.2s' }} />
         {/* Singapore to Sydney */}
         <path className="network-arc" d="M 720 320 Q 800 380 820 480" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '1.2s' }} />
         {/* Brazil to South Africa */}
         <path className="network-arc" d="M 320 380 Q 420 450 530 420" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '0.4s' }} />
         {/* India to Dubai */}
         <path className="network-arc" d="M 680 280 Q 630 240 580 240" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '2.2s' }} />
         {/* South Africa to Sydney */}
         <path className="network-arc" d="M 530 420 Q 680 500 820 480" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '3.8s' }} />
         {/* SF to Tokyo (crossing the globe) */}
         <path className="network-arc" d="M 150 210 Q 475 50 800 210" stroke="#ef4444" strokeWidth="1.5" fill="none" style={{ animationDelay: '4.5s' }} />
       </svg>
    </div>
  );
}

/* ─────────────────────────────────────────
   CURSOR GLOW
───────────────────────────────────────── */
function CursorGlow() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const move = (e: MouseEvent) => {
      if (ref.current) {
        ref.current.style.left = `${e.clientX}px`;
        ref.current.style.top = `${e.clientY}px`;
      }
    };
    window.addEventListener('mousemove', move);
    return () => window.removeEventListener('mousemove', move);
  }, []);
  return <div ref={ref} className="cursor-glow" />;
}

/* ─────────────────────────────────────────
   TILT CARD WRAPPER
───────────────────────────────────────── */
function TiltCard({ children, className = '', style = {} }: { children: React.ReactNode; className?: string; style?: React.CSSProperties }) {
  const tilt = useCardTilt();
  return (
    <div ref={tilt.ref} onMouseMove={tilt.onMouseMove} onMouseLeave={tilt.onMouseLeave}
      className={`card ${className}`} style={style}>
      <div className="card-glow-border" />
      {children}
    </div>
  );
}

/* ─────────────────────────────────────────
   MEGA MENU CONTENT DEFINITIONS
───────────────────────────────────────── */
const megaMenus: Record<Tab, { cols: { title: string; items: { icon: React.ReactNode; label: string; desc: string }[] }[] }> = {
  dashboard: {
    cols: [
      { title: 'Network', items: [
        { icon: <Activity size={15} />, label: 'System Overview', desc: 'Gas costs, throughput, and L2 status' },
        { icon: <Layers size={15} />, label: 'L1 vs L2 Costs', desc: 'Live comparison of verification spend' },
      ]},
      { title: 'Monitoring', items: [
        { icon: <Cpu size={15} />, label: 'Verification Logs', desc: 'Real-time on-chain proof events' },
        { icon: <Network size={15} />, label: 'Node Health', desc: 'DKG participant status indicators' },
      ]},
      { title: 'Protocol', items: [
        { icon: <Lock size={15} />, label: 'Security Parameters', desc: 'Threshold config and cipher suite' },
      ]},
    ]
  },
  dkg: {
    cols: [
      { title: 'Ceremony', items: [
        { icon: <KeyRound size={15} />, label: 'Run DKG Ceremony', desc: 'Execute Pedersen (t,n) threshold keygen' },
        { icon: <Activity size={15} />, label: 'Proactive Refresh', desc: 'Randomize shares without changing group key' },
      ]},
      { title: 'Participants', items: [
        { icon: <Network size={15} />, label: 'Node Ring', desc: '5 autonomous issuer nodes on secp256k1' },
        { icon: <Cpu size={15} />, label: 'Share Verification', desc: 'Feldman VSS commitment verification' },
      ]},
      { title: 'Output', items: [
        { icon: <Lock size={15} />, label: 'Group Public Key', desc: 'Joint Ethereum address for threshold signing' },
      ]},
    ]
  },
  did: {
    cols: [
      { title: 'Identity', items: [
        { icon: <IdCard size={15} />, label: 'Register DID', desc: 'Anchor W3C DID document on-chain' },
        { icon: <CheckCircle2 size={15} />, label: 'Resolve DID', desc: 'Fetch and decode JSON-LD documents' },
      ]},
      { title: 'Storage', items: [
        { icon: <Layers size={15} />, label: 'IPFS Metadata', desc: 'Immutable CID anchoring via mock IPFS' },
        { icon: <Network size={15} />, label: 'On-Chain Registry', desc: 'Solidity DID registry at L2 contract' },
      ]},
      { title: 'Standards', items: [
        { icon: <Lock size={15} />, label: 'W3C DID v1.0', desc: 'Ed25519VerificationKey2020 compliance' },
      ]},
    ]
  },
  issuer: {
    cols: [
      { title: 'Credentials', items: [
        { icon: <FileSignature size={15} />, label: 'Issue VC', desc: 'Create threshold-signed W3C VC' },
        { icon: <Activity size={15} />, label: 'Revocation', desc: 'StatusList2021 index management' },
      ]},
      { title: 'Signers', items: [
        { icon: <KeyRound size={15} />, label: 'Threshold Config', desc: 'Select t+1 of n signing nodes' },
        { icon: <Network size={15} />, label: 'Share Aggregation', desc: 'Lagrange interpolation on subgroup' },
      ]},
      { title: 'Output', items: [
        { icon: <Lock size={15} />, label: 'JSON-LD Output', desc: 'W3C verifiable credential with ECDSA proof' },
      ]},
    ]
  },
  prover: {
    cols: [
      { title: 'Proofs', items: [
        { icon: <ShieldCheck size={15} />, label: 'Age Range Proof', desc: 'Groth16 ZK-SNARK age range check' },
        { icon: <ShieldCheck size={15} />, label: 'Income Threshold', desc: 'ZK income proof without revealing amount' },
      ]},
      { title: 'Verification', items: [
        { icon: <CheckCircle2 size={15} />, label: 'On-Chain Verify', desc: 'L2 IVerifier.verifyProof() execution' },
        { icon: <Activity size={15} />, label: 'Replay Protection', desc: 'Nonce-based anti-replay enforcement' },
      ]},
      { title: 'Wallet', items: [
        { icon: <Lock size={15} />, label: 'Credential Store', desc: 'Private attribute holder wallet' },
      ]},
    ]
  },
  verifier: {
    cols: [
      { title: 'Verification', items: [
        { icon: <CheckCircle size={15} />, label: 'Receive Proofs', desc: 'Listen for ZK-SNARK presentation' },
        { icon: <Activity size={15} />, label: 'Live Validation', desc: 'Check mathematical constraints on L2' },
      ]},
    ]
  },
};

/* ─────────────────────────────────────────
   DKG IGNITION RING 2.0
───────────────────────────────────────── */
function DKGRing({ participants, dkgStatus }: { participants: Participant[]; dkgStatus: string }) {
  const cx = 160; const cy = 160; const r = 120;
  const nodePositions = participants.map((_, i) => {
    const angle = (i * 2 * Math.PI) / 5 - Math.PI / 2;
    return { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) };
  });

  const isActive = dkgStatus !== 'idle';
  const isComplete = dkgStatus === 'complete';

  return (
    <div className="dkg-ring-container">
      <svg width="320" height="320" style={{ position: 'absolute', inset: 0, overflow: 'visible' }}>
        <defs>
          {/* Rotating dashed ring gradient */}
          {participants.map((_, i) => (
            <radialGradient key={`rg-${i}`} id={`nodeGrad-${i}`} cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="var(--accent-amber)" stopOpacity="0.15" />
              <stop offset="100%" stopColor="var(--accent-lava)" stopOpacity="0" />
            </radialGradient>
          ))}

          {/* Plasma beam gradients */}
          {isActive && participants.map((_, a) =>
            participants.map((_, b) => {
              if (a >= b) return null;
              return (
                <linearGradient key={`beam-${a}-${b}`} id={`beamGrad-${a}-${b}`}
                  x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="var(--accent-lava)" stopOpacity="0" />
                  <stop offset="40%" stopColor="var(--accent-amber)" stopOpacity={isComplete ? 0.9 : 0.5} />
                  <stop offset="60%" stopColor="var(--accent-gold)" stopOpacity={isComplete ? 1 : 0.6} />
                  <stop offset="100%" stopColor="var(--accent-lava)" stopOpacity="0" />
                </linearGradient>
              );
            })
          )}
        </defs>

        {/* Outer orbit ring */}
        <circle cx={cx} cy={cy} r={r} fill="none"
          stroke="rgba(255,255,255,0.05)" strokeWidth="1" strokeDasharray="4 8">
          <animateTransform attributeName="transform" type="rotate"
            from={`0 ${cx} ${cy}`} to={`360 ${cx} ${cy}`} dur="40s" repeatCount="indefinite" />
        </circle>

        {/* Plasma beams */}
        {isActive && participants.map((_, a) =>
          participants.map((_, b) => {
            if (a >= b) return null;
            const pa = nodePositions[a]; const pb = nodePositions[b];
            const pathId = `beam-${a}-${b}`;
            const dur = `${3 + (a + b) * 0.4}s`;
            return (
              <g key={pathId}>
                <line x1={pa.x} y1={pa.y} x2={pb.x} y2={pb.y}
                  stroke={`url(#beamGrad-${a}-${b})`}
                  strokeWidth={isComplete ? 2 : 1.5}
                  strokeLinecap="round"
                  strokeDasharray="12 6"
                  style={{ filter: isComplete ? 'drop-shadow(0 0 4px var(--accent-amber))' : 'none' }}>
                  <animate attributeName="stroke-dashoffset"
                    from="0" to="-72" dur={dur} repeatCount="indefinite" />
                </line>
              </g>
            );
          })
        )}

        {/* Nodes */}
        {participants.map((p, i) => {
          const pos = nodePositions[i];
          const active = p.status === 'verified' || p.status === 'refreshed';
          return (
            <g key={p.id}>
              {/* Glow halo */}
              {active && (
                <circle cx={pos.x} cy={pos.y} r="36" fill={`url(#nodeGrad-${i})`}>
                  <animate attributeName="r" values="32;40;32" dur="3s" repeatCount="indefinite" />
                  <animate attributeName="opacity" values="0.6;1;0.6" dur="3s" repeatCount="indefinite" />
                </circle>
              )}
              {/* Outer ring */}
              <circle cx={pos.x} cy={pos.y} r="28" fill="rgba(5,5,7,0.97)"
                stroke={active ? 'var(--accent-amber)' : 'rgba(255,255,255,0.1)'}
                strokeWidth={active ? 1.5 : 1}
                style={{ transition: 'stroke 0.8s ease' }} />
              {/* Inner rotating dashes */}
              <circle cx={pos.x} cy={pos.y} r="20" fill="none"
                stroke={active ? 'rgba(255,179,0,0.5)' : 'rgba(255,255,255,0.06)'}
                strokeWidth="1" strokeDasharray={active ? "4 4" : "3 8"}>
                <animateTransform attributeName="transform" type="rotate"
                  from={`0 ${pos.x} ${pos.y}`} to={`${active ? 360 : -360} ${pos.x} ${pos.y}`}
                  dur={active ? "4s" : "12s"} repeatCount="indefinite" />
              </circle>
              {/* Label */}
              <text x={pos.x} y={pos.y + 4} textAnchor="middle" dominantBaseline="middle"
                fontSize="10" fontWeight="700" fontFamily="JetBrains Mono, monospace"
                fill={active ? 'var(--accent-amber)' : 'rgba(255,255,255,0.4)'}>
                P{p.id}
              </text>
            </g>
          );
        })}

        {/* Center hub */}
        <circle cx={cx} cy={cy} r="38" fill="rgba(5,5,7,0.97)"
          stroke={isComplete ? 'var(--accent-amber)' : 'rgba(255,255,255,0.08)'}
          strokeWidth="1.5" />
        <circle cx={cx} cy={cy} r="28" fill="none"
          stroke={isComplete ? 'rgba(255,179,0,0.3)' : 'rgba(255,255,255,0.04)'}
          strokeWidth="1" strokeDasharray="4 4">
          <animateTransform attributeName="transform" type="rotate"
            from={`0 ${cx} ${cy}`} to={`-360 ${cx} ${cy}`} dur="8s" repeatCount="indefinite" />
        </circle>
        {isComplete && (
          <circle cx={cx} cy={cy} r="38" fill="none" stroke="var(--accent-amber)" strokeWidth="1.5" opacity="0.4">
            <animate attributeName="r" values="38;48;38" dur="3s" repeatCount="indefinite" />
            <animate attributeName="opacity" values="0.4;0;0.4" dur="3s" repeatCount="indefinite" />
          </circle>
        )}
        <text x={cx} y={cy - 4} textAnchor="middle" fontSize="9" fontWeight="700"
          fontFamily="JetBrains Mono, monospace"
          fill={isComplete ? 'var(--accent-gold)' : 'rgba(255,255,255,0.25)'}>
          {isComplete ? 'GROUP' : dkgStatus === 'round1' ? 'ROUND 1' : 'IDLE'}
        </text>
        <text x={cx} y={cy + 8} textAnchor="middle" fontSize="9" fontWeight="700"
          fontFamily="JetBrains Mono, monospace"
          fill={isComplete ? 'var(--accent-gold)' : 'rgba(255,255,255,0.25)'}>
          {isComplete ? 'KEY' : dkgStatus === 'round1' ? '...' : ''}
        </text>
      </svg>
    </div>
  );
}

/* ─────────────────────────────────────────
   ZK PROOF FORGE
───────────────────────────────────────── */
function ProofForge({ status, hasVC }: { status: string; hasVC?: boolean }) {
  const hexPoints = Array.from({ length: 6 }, (_, i) => {
    const a = (i * Math.PI) / 3 - Math.PI / 6;
    return `${50 + 44 * Math.cos(a)},${50 + 44 * Math.sin(a)}`;
  }).join(' ');

  return (
    <div className="proof-forge">
      <AnimatePresence mode="wait">
        {status === 'idle' && !hasVC && (
          <motion.div key="idle-empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="forge-stage" style={{ gap: 24 }}>
            <div style={{ width: 60, height: 60, borderRadius: '50%',
              border: '1px solid rgba(255,255,255,0.08)',
              display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <ShieldCheck size={24} color="rgba(255,255,255,0.2)" />
            </div>
            <p style={{ color: 'var(--text-primary)', fontSize: '0.88rem', maxWidth: 240, textAlign: 'center', lineHeight: 1.5 }}>
              Load a credential from the wallet to activate the Proof Forge.
            </p>
          </motion.div>
        )}

        {status === 'idle' && hasVC && (
          <motion.div key="idle-ready" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="forge-stage" style={{ gap: 24 }}>
            <div style={{ width: 60, height: 60, borderRadius: '50%',
              border: '1px solid var(--accent-gold)', background: 'rgba(255, 213, 79, 0.05)',
              display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <ShieldCheck size={24} color="var(--accent-gold)" />
            </div>
            <p style={{ color: 'var(--text-primary)', fontSize: '0.9rem', maxWidth: 240, textAlign: 'center', lineHeight: 1.5, fontWeight: 500 }}>
              Credential Loaded. Select a proof scheme below to generate a zero-knowledge proof.
            </p>
          </motion.div>
        )}

        {status === 'proving' && (
          <motion.div key="proving" initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }} className="forge-stage">
            <p style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: 2,
              textTransform: 'uppercase', color: 'var(--accent-lava)', marginBottom: 8 }}>
              Computing Witness
            </p>
            <div className="forge-dots">
              {Array.from({ length: 8 }).map((_, i) => (
                <motion.div key={i} className="forge-dot"
                  animate={{ scale: [1, 1.6, 1], opacity: [0.3, 1, 0.3] }}
                  transition={{ duration: 0.8, repeat: Infinity, delay: i * 0.12, ease: 'easeInOut' as const }} />
              ))}
            </div>
            <motion.div style={{ width: 48, height: 48, borderRadius: '50%',
              border: '2px solid var(--accent-lava)', marginTop: 12 }}
              animate={{ scale: [1, 1.15, 1], opacity: [0.5, 1, 0.5] }}
              transition={{ duration: 1.2, repeat: Infinity, ease: 'easeInOut' }}>
            </motion.div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 8 }}>
              Generating Groth16 proof...
            </p>
          </motion.div>
        )}

        {status === 'verified' && (
          <motion.div key="verified" initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0 }} className="forge-stage"
            transition={{ type: 'spring', stiffness: 300, damping: 20 }}>
            <motion.div className="forge-hexagon"
              animate={{ filter: ['drop-shadow(0 0 8px var(--accent-amber))', 'drop-shadow(0 0 20px var(--accent-gold))', 'drop-shadow(0 0 8px var(--accent-amber))'] }}
              transition={{ duration: 2.5, repeat: Infinity }}>
              <svg className="forge-hex-svg" viewBox="0 0 100 100">
                <polygon points={hexPoints} fill="rgba(255,213,79,0.06)"
                  stroke="var(--accent-gold)" strokeWidth="1.5" />
              </svg>
              <div className="forge-hex-label">VALID</div>
            </motion.div>
            <motion.p initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
              style={{ fontSize: '0.8rem', color: 'var(--accent-gold)', fontFamily: 'JetBrains Mono, monospace',
                letterSpacing: 1, textTransform: 'uppercase' }}>
              Proof Verified On-Chain
            </motion.p>
          </motion.div>
        )}

        {status === 'failed' && (
          <motion.div key="failed" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="forge-stage">
            <div className="forge-hexagon">
              <svg className="forge-hex-svg" viewBox="0 0 100 100">
                <polygon points={hexPoints} fill="rgba(220,38,38,0.06)"
                  stroke="rgba(220,38,38,0.6)" strokeWidth="1.5" />
              </svg>
              <div className="forge-hex-label" style={{ color: '#ef4444' }}>REJECT</div>
            </div>
            <p style={{ fontSize: '0.8rem', color: '#ef4444', fontFamily: 'JetBrains Mono, monospace',
              letterSpacing: 1, textTransform: 'uppercase' }}>Proof Rejected</p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/* ─────────────────────────────────────────
   MAIN APP
───────────────────────────────────────── */
/* ─────────────────────────────────────────
   ROLE SELECT SCREEN
───────────────────────────────────────── */
type Role = 'admin' | 'holder' | 'verifier' | 'edu' | 'med' | 'finance' | 'gov' | 'hr' | 'realestate' | 'travel' | 'insurance' | 'web3' | 'telecom' | 'gaming' | 'legal' | 'retail';

const roles: { key: Role; title: string; subtitle: string; description: string; tabs: string[]; accent: string; icon: React.ReactNode }[] = [
  { key: 'admin', title: 'System Admin', subtitle: 'Infrastructure', description: 'Manage the DKG threshold ceremony.', tabs: ['Dashboard', 'DKG Ceremony'], accent: '#ff6a00', icon: <Cpu size={28} /> },
  { key: 'holder', title: 'Credential Holder', subtitle: 'Identity Owner', description: 'Access your private credential wallet.', tabs: ['ZK Wallet'], accent: '#ffd54f', icon: <ShieldCheck size={28} /> },
  { key: 'verifier', title: 'Relying Party', subtitle: 'Proof Verifier', description: 'Receive and verify zero-knowledge proofs.', tabs: ['Verifier Portal'], accent: '#10b981', icon: <CheckCircle size={28} /> },
  
  { key: 'edu', title: 'University Portal', subtitle: 'Education', description: 'Issue Verifiable Credentials for degrees.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#fbbf24', icon: <FileSignature size={28} /> },
  { key: 'med', title: 'Hospital Portal', subtitle: 'Healthcare', description: 'Issue HIPAA-compliant zero-knowledge health records.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#ef4444', icon: <Activity size={28} /> },
  { key: 'finance', title: 'Banking Portal', subtitle: 'Finance', description: 'Issue secure financial passports.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#0ea5e9', icon: <IdCard size={28} /> },
  { key: 'gov', title: 'Government Portal', subtitle: 'Identity', description: 'Issue National IDs and clearances.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#6366f1', icon: <Landmark size={28} /> },
  { key: 'hr', title: 'Employment Portal', subtitle: 'Human Resources', description: 'Issue employment and salary records.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#8b5cf6', icon: <Briefcase size={28} /> },
  { key: 'realestate', title: 'Housing Portal', subtitle: 'Real Estate', description: 'Issue property deeds and rental histories.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#f97316', icon: <Home size={28} /> },
  { key: 'travel', title: 'Immigration Portal', subtitle: 'Travel', description: 'Issue secure visa and travel documents.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#14b8a6', icon: <Plane size={28} /> },
  { key: 'insurance', title: 'Provider Portal', subtitle: 'Insurance', description: 'Issue health and property policies.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#f43f5e', icon: <ShieldAlert size={28} /> },
  { key: 'web3', title: 'DeFi Portal', subtitle: 'Web3', description: 'Issue Proof of Humanity and on-chain credit.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#8b5cf6', icon: <Bitcoin size={28} /> },
  { key: 'telecom', title: 'Utilities Portal', subtitle: 'Telecom', description: 'Issue utility bills and account standings.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#06b6d4', icon: <Radio size={28} /> },
  { key: 'gaming', title: 'Metaverse Portal', subtitle: 'Gaming', description: 'Issue gamer profiles and achievements.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#10b981', icon: <Gamepad2 size={28} /> },
  { key: 'legal', title: 'Notary Portal', subtitle: 'Legal', description: 'Issue notary certificates and PoA.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#64748b', icon: <Scale size={28} /> },
  { key: 'retail', title: 'Commerce Portal', subtitle: 'Retail', description: 'Issue VIP memberships and receipts.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#ec4899', icon: <ShoppingBag size={28} /> },
];

/* Hardcoded credentials — replace with real auth in production */
const CREDENTIALS: Record<Role, { username: string; password: string }> = {
  admin:   { username: 'admin',   password: 'sv-admin-2026'   },
  holder:  { username: 'holder',  password: 'sv-holder-2026'  },
  verifier:{ username: 'verifier',password: 'sv-verifier-2026'},
  edu:     { username: 'edu',     password: 'sv-issuer-2026' },
  med:     { username: 'med',     password: 'sv-issuer-2026' },
  finance: { username: 'finance', password: 'sv-issuer-2026' },
  gov:     { username: 'gov',     password: 'sv-issuer-2026' },
  hr:      { username: 'hr',      password: 'sv-issuer-2026' },
  realestate: { username: 'realestate', password: 'sv-issuer-2026' },
  travel:  { username: 'travel',  password: 'sv-issuer-2026' },
  insurance: { username: 'insurance', password: 'sv-issuer-2026' },
  web3:    { username: 'web3',    password: 'sv-issuer-2026' },
  telecom: { username: 'telecom', password: 'sv-issuer-2026' },
  gaming:  { username: 'gaming',  password: 'sv-issuer-2026' },
  legal:   { username: 'legal',   password: 'sv-issuer-2026' },
  retail:  { username: 'retail',  password: 'sv-issuer-2026' },
};


/* ─────────────────────────────────────────
   CHECKOUT FLOW
───────────────────────────────────────── */
function CheckoutFlow({ plan, onComplete, onCancel }: { plan: {name: string, price: number, role: 'issuer' | 'verifier' | 'holder'}, onComplete: () => void, onCancel: () => void }) {
  const [step, setStep] = useState<'details' | 'processing' | 'success'>('details');

  const handlePay = () => {
    setStep('processing');
    setTimeout(() => setStep('success'), 2000);
  };

  const getAuthCode = () => {
    if (plan.role === 'issuer') return 'sv-issuer-2026';
    if (plan.role === 'verifier') return 'sv-verifier-2026';
    return 'sv-holder-2026';
  };

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', position: 'relative' }}>
      <div className="bg-layer bg-mesh" />
      <div className="p-card" style={{ padding: 40, width: 450, position: 'relative', zIndex: 10 }}>
        {step === 'details' && (
          <>
            <h2 style={{ fontSize: '1.8rem', marginBottom: 10, color: 'var(--text-primary)' }}>Checkout</h2>
            <p style={{ color: 'var(--text-secondary)', marginBottom: 30 }}>You are purchasing the <strong>{plan.name}</strong> for ${plan.price}/mo.</p>
            
            <div style={{ marginBottom: 20 }}>
              <label style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: 5 }}>Name on Card</label>
              <input type="text" className="p-input" defaultValue="Satoshi Nakamoto" style={{ width: '100%' }} />
            </div>
            <div style={{ marginBottom: 20 }}>
              <label style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: 5 }}>Card Number</label>
              <input type="text" className="p-input" defaultValue="**** **** **** 4242" style={{ width: '100%' }} />
            </div>
            <div style={{ display: 'flex', gap: 10, marginBottom: 30 }}>
              <div style={{ flex: 1 }}>
                <label style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: 5 }}>Expiry</label>
                <input type="text" className="p-input" defaultValue="12/28" style={{ width: '100%' }} />
              </div>
              <div style={{ flex: 1 }}>
                <label style={{ display: 'block', color: 'var(--text-secondary)', marginBottom: 5 }}>CVC</label>
                <input type="text" className="p-input" defaultValue="***" style={{ width: '100%' }} />
              </div>
            </div>
            
            <div style={{ display: 'flex', gap: 10 }}>
              <button className="btn btn-primary" style={{ flex: 1 }} onClick={handlePay}>Pay Securely</button>
              <button className="btn" style={{ background: 'transparent', color: 'var(--text-secondary)' }} onClick={onCancel}>Cancel</button>
            </div>
          </>
        )}
        {step === 'processing' && (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <h3 style={{ color: 'var(--text-primary)', marginBottom: 20 }}>Processing Payment...</h3>
            <div style={{ width: 40, height: 40, border: '4px solid var(--border)', borderTopColor: 'var(--accent-primary)', borderRadius: '50%', animation: 'spin 1s linear infinite', margin: '0 auto' }} />
          </div>
        )}
        {step === 'success' && (
          <div style={{ textAlign: 'center' }}>
            <div style={{ color: '#10b981', marginBottom: 20 }}><CheckCircle size={60} /></div>
            <h2 style={{ fontSize: '1.8rem', marginBottom: 10, color: 'var(--text-primary)' }}>Payment Successful!</h2>
            <p style={{ color: 'var(--text-secondary)', marginBottom: 30 }}>Your subscription is active. Please save your authorization code below.</p>
            
            <div style={{ background: 'rgba(0,0,0,0.2)', padding: 20, borderRadius: 10, border: '1px solid var(--border)', marginBottom: 30 }}>
              <p style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', marginBottom: 10 }}>Your Auth Code:</p>
              <p style={{ fontSize: '1.5rem', fontWeight: 'bold', color: 'var(--accent-primary)', letterSpacing: 2 }}>{getAuthCode()}</p>
            </div>

            <button className="btn btn-primary" style={{ width: '100%' }} onClick={() => {
              alert('Downloading Software Installer...');
              onComplete();
            }}>
              Download Software & Login
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────
   LANDING PAGE (SOFTWARE DOWNLOAD)
───────────────────────────────────────── */
function LandingPage({ onBypass, onSelectPlan }: { onBypass: () => void, onSelectPlan: (plan: {name: string, price: number, role: 'issuer'|'verifier'|'holder'}) => void }) {
  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', position: 'relative', overflow: 'hidden' }}>
      <div className="bg-layer bg-mesh" />
      <GlobalNetwork />
      <div className="bg-layer bg-beam" />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      <div style={{ textAlign: 'center', maxWidth: 1000, padding: 40 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 0, marginBottom: 20 }}>
          <img src="/logo-transparent.png" alt="SovereignVault Logo" style={{ position: 'relative', zIndex: 10, width: 120, height: 'auto', clipPath: 'inset(0 0 35% 0)', marginBottom: -45, marginRight: -25, transform: 'translateY(-10px)' }} />
          <h1 style={{ position: 'relative', zIndex: 10, fontSize: '3.5rem', fontWeight: 800, color: '#ffffff', letterSpacing: -1, textShadow: '0 4px 12px rgba(0,0,0,0.8)', margin: 0 }}>
            SovereignVault Node
          </h1>
        </div>
        <p style={{ position: 'relative', zIndex: 10, fontSize: '1.2rem', color: '#ffffff', marginBottom: 60, lineHeight: 1.6, textShadow: '0 2px 6px rgba(0,0,0,0.9)' }}>
          The enterprise-grade zero-knowledge identity software suite. Run your own threshold node, issue privacy-preserving credentials, or verify proofs locally.
        </p>

        <div style={{ position: 'relative', zIndex: 10, display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 20, justifyContent: 'center', marginBottom: 60 }}>
          <div className="p-card" style={{ padding: 20 }}>
            <h3 style={{ fontSize: '1.2rem', color: '#ffffff', marginBottom: 10, textShadow: '0 2px 4px rgba(0,0,0,0.8)' }}>Enterprise</h3>
            <p style={{ fontSize: '1.6rem', fontWeight: 700, color: '#38bdf8', marginBottom: 20, textShadow: '0 2px 4px rgba(0,0,0,0.8)' }}>$2,500<span style={{ fontSize: '0.9rem', color: '#cbd5e1' }}>/mo</span></p>
            <ul style={{ listStyle: 'none', padding: 0, textAlign: 'left', color: '#ffffff', fontSize: '0.85rem', lineHeight: 1.8, marginBottom: 20, textShadow: '0 2px 4px rgba(0,0,0,0.9)', fontWeight: 600 }}>
              <li>- Unlimited issuance</li>
              <li>- 24/7 Priority SLA</li>
              <li>- White-label integration</li>
            </ul>
            <button className="btn btn-primary" style={{ width: '100%', fontSize: '0.9rem' }} onClick={() => onSelectPlan({name: 'Enterprise Plan', price: 2500, role: 'issuer'})}>Select Plan</button>
          </div>
          
          <div className="p-card" style={{ padding: 20 }}>
            <h3 style={{ fontSize: '1.2rem', color: '#ffffff', marginBottom: 10, textShadow: '0 2px 4px rgba(0,0,0,0.8)' }}>Basic</h3>
            <p style={{ fontSize: '1.6rem', fontWeight: 700, color: '#10b981', marginBottom: 20, textShadow: '0 2px 4px rgba(0,0,0,0.8)' }}>$500<span style={{ fontSize: '0.9rem', color: '#cbd5e1' }}>/mo</span></p>
            <ul style={{ listStyle: 'none', padding: 0, textAlign: 'left', color: '#ffffff', fontSize: '0.85rem', lineHeight: 1.8, marginBottom: 20, textShadow: '0 2px 4px rgba(0,0,0,0.9)', fontWeight: 600 }}>
              <li>- Up to 10k creds/mo</li>
              <li>- Standard support</li>
              <li>- Shared validators</li>
            </ul>
            <button className="btn btn-primary" style={{ width: '100%', background: 'transparent', border: '1px solid var(--accent-gold)', color: 'var(--text-primary)', fontSize: '0.9rem' }} onClick={() => onSelectPlan({name: 'Basic Plan', price: 500, role: 'issuer'})}>Select Plan</button>
          </div>

          <div className="p-card" style={{ padding: 20 }}>
            <h3 style={{ fontSize: '1.2rem', color: '#ffffff', marginBottom: 10, textShadow: '0 2px 4px rgba(0,0,0,0.8)' }}>Verifier</h3>
            <p style={{ fontSize: '1.6rem', fontWeight: 700, color: '#f59e0b', marginBottom: 20, textShadow: '0 2px 4px rgba(0,0,0,0.8)' }}>$49<span style={{ fontSize: '0.9rem', color: '#cbd5e1' }}>/mo</span></p>
            <ul style={{ listStyle: 'none', padding: 0, textAlign: 'left', color: '#ffffff', fontSize: '0.85rem', lineHeight: 1.8, marginBottom: 20, textShadow: '0 2px 4px rgba(0,0,0,0.9)', fontWeight: 600 }}>
              <li>- Unlimited verify reqs</li>
              <li>- Relying Party APIs</li>
              <li>- Compliance reporting</li>
            </ul>
            <button className="btn btn-primary" style={{ width: '100%', background: 'transparent', border: '1px solid var(--border)', color: 'var(--text-primary)', fontSize: '0.9rem' }} onClick={() => onSelectPlan({name: 'Verifier Plan', price: 49, role: 'verifier'})}>Select Plan</button>
          </div>

          <div className="p-card" style={{ padding: 20 }}>
            <h3 style={{ fontSize: '1.2rem', color: '#ffffff', marginBottom: 10, textShadow: '0 2px 4px rgba(0,0,0,0.8)' }}>Holder Pro</h3>
            <p style={{ fontSize: '1.6rem', fontWeight: 700, color: '#ec4899', marginBottom: 20, textShadow: '0 2px 4px rgba(0,0,0,0.8)' }}>$5<span style={{ fontSize: '0.9rem', color: '#cbd5e1' }}>/mo</span></p>
            <ul style={{ listStyle: 'none', padding: 0, textAlign: 'left', color: '#ffffff', fontSize: '0.85rem', lineHeight: 1.8, marginBottom: 20, textShadow: '0 2px 4px rgba(0,0,0,0.9)', fontWeight: 600 }}>
              <li>- Premium wallet</li>
              <li>- Encrypted cloud backup</li>
              <li>- Priority ID recovery</li>
            </ul>
            <button className="btn btn-primary" style={{ width: '100%', background: 'transparent', border: '1px solid var(--border)', color: 'var(--text-primary)', fontSize: '0.9rem' }} onClick={() => onSelectPlan({name: 'Holder Pro Plan', price: 5, role: 'holder'})}>Select Plan</button>
          </div>
        </div>

        <div style={{ position: 'relative', zIndex: 10, display: 'flex', flexDirection: 'column', gap: 20, alignItems: 'center' }}>
          <button className="btn btn-primary" style={{ padding: '16px 40px', fontSize: '1.1rem', borderRadius: 30, background: '#ff6a00', color: '#fff', border: 'none', boxShadow: '0 4px 14px rgba(255, 106, 0, 0.4)', fontWeight: 'bold' }} onClick={() => alert('Downloading installer...')}>
            Download Software (Win/Mac/Linux)
          </button>
          <button onClick={onBypass} style={{ background: 'rgba(0,0,0,0.8)', padding: '10px 24px', borderRadius: '20px', border: 'none', color: '#fff', fontSize: '0.9rem', cursor: 'pointer', marginTop: 10, fontWeight: 600, boxShadow: '0 2px 8px rgba(0,0,0,0.5)' }}>
            Bypass to Web Portal (Testing Mode)
          </button>
        </div>
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────
   GLOBAL ROLE SELECTION
───────────────────────────────────────── */
function MainRoleSelect({ onSelect, dkgStatus }: { onSelect: (r: 'issuer' | 'holder' | 'verifier') => void, dkgStatus: string }) {
  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', position: 'relative' }}>
      <div className="bg-layer bg-mesh" />
      <GlobalNetwork />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      <div style={{ position: 'relative', zIndex: 10, width: '100%', maxWidth: 1000, padding: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 20 }}>
          <div style={{ background: dkgStatus === 'complete' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)', border: `1px solid ${dkgStatus === 'complete' ? '#10b981' : '#ef4444'}`, padding: '6px 16px', borderRadius: 20, color: dkgStatus === 'complete' ? '#10b981' : '#ef4444', fontSize: '0.85rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 8 }}>
            <div style={{ width: 8, height: 8, borderRadius: '50%', background: dkgStatus === 'complete' ? '#10b981' : '#ef4444', boxShadow: `0 0 8px ${dkgStatus === 'complete' ? '#10b981' : '#ef4444'}` }} />
            DKG Network: {dkgStatus === 'complete' ? 'ACTIVE' : 'OFFLINE (Requires Infrastructure Activation)'}
          </div>
        </div>
        <h2 style={{ textAlign: 'center', fontSize: '2rem', color: 'var(--text-primary)', marginBottom: 40, letterSpacing: -0.5 }}>Select Network Participation Mode</h2>
        <div style={{ display: 'flex', gap: 24 }}>
          
          <div className="p-card" style={{ flex: 1, padding: 40, cursor: 'pointer', textAlign: 'center', transition: 'all 0.3s'}} onClick={() => onSelect('issuer')}
               onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-5px)'} onMouseLeave={(e) => e.currentTarget.style.transform = 'translateY(0)'}>
            <Building size={48} color="#0ea5e9" style={{ margin: '0 auto 20px' }} />
            <h3 style={{ fontSize: '1.5rem', color: 'var(--text-primary)', marginBottom: 10 }}>ISSUER</h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 1.5 }}>Access the infrastructure and organization portals to issue credentials.</p>
          </div>

          <div className="p-card" style={{ flex: 1, padding: 40, cursor: 'pointer', textAlign: 'center', transition: 'all 0.3s'}} onClick={() => onSelect('holder')}
               onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-5px)'} onMouseLeave={(e) => e.currentTarget.style.transform = 'translateY(0)'}>
            <ShieldCheck size={48} color="#ffd54f" style={{ margin: '0 auto 20px' }} />
            <h3 style={{ fontSize: '1.5rem', color: 'var(--text-primary)', marginBottom: 10 }}>HOLDER</h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 1.5 }}>Access your private ZK wallet to manage credentials and generate proofs.</p>
          </div>

          <div className="p-card" style={{ flex: 1, padding: 40, cursor: 'pointer', textAlign: 'center', transition: 'all 0.3s'}} onClick={() => onSelect('verifier')}
               onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-5px)'} onMouseLeave={(e) => e.currentTarget.style.transform = 'translateY(0)'}>
            <CheckCircle size={48} color="#10b981" style={{ margin: '0 auto 20px' }} />
            <h3 style={{ fontSize: '1.5rem', color: 'var(--text-primary)', marginBottom: 10 }}>VERIFIER</h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 1.5 }}>Request and verify zero-knowledge proofs from credential holders.</p>
          </div>

        </div>
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────
   ISSUER FLOW (INFRA vs ORG)
───────────────────────────────────────── */
function IssuerFlow({ onSelect, onBack }: { onSelect: (r: Role) => void, onBack: () => void }) {
  const [tab, setTab] = useState<'infra' | 'org'>('org');
  const [selectedOrg, setSelectedOrg] = useState<Role | null>(null);
  
  // Form state
  const [orgName, setOrgName] = useState('');
  const [orgId, setOrgId] = useState('');
  const [subCode, setSubCode] = useState('');
  const [error, setError] = useState('');

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgName || !orgId) {
      setError('Organization Name and ID are required.');
      return;
    }
    
    // MetaMask Authentication (Simulated if not installed for testing)
    if (!(window as any).ethereum) {
      console.warn("MetaMask not installed, proceeding with simulated wallet for testing.");
      if (selectedOrg) onSelect(selectedOrg);
      return;
    }

    try {
      const accounts = await (window as any).ethereum.request({ method: 'eth_requestAccounts' });
      if (accounts.length > 0) {
        console.log("Connected wallet:", accounts[0]);
        // Set the issuer's DID based on their MetaMask wallet address
        // Ideally we'd store this in state, but for now we just proceed
        if (selectedOrg) onSelect(selectedOrg);
      } else {
        setError('No accounts found. Please connect your wallet.');
      }
    } catch (err: any) {
      setError(err.message || 'Failed to connect wallet.');
    }
  };

  const orgRoles = roles.filter(r => !['admin', 'holder', 'verifier'].includes(r.key));

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', position: 'relative', paddingTop: 60 }}>
      <div className="bg-layer bg-mesh" />
      <GlobalNetwork />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      
      <div style={{ position: 'relative', zIndex: 10, width: '100%', maxWidth: 1000, padding: 20 }}>
        <button onClick={onBack} className="btn" style={{ background: 'transparent', color: 'var(--text-primary)', marginBottom: 20, display: 'flex', alignItems: 'center', gap: 8 }}>
          <ArrowRight size={14} style={{ transform: 'rotate(180deg)' }} /> Back to Main Menu
        </button>

        <div style={{ display: 'flex', gap: 10, marginBottom: 40, background: 'var(--bg-card)', padding: 6, borderRadius: 12, width: 'fit-content' }}>
          <button className={`btn ${tab === 'infra' ? 'btn-primary' : ''}`} style={{ background: tab === 'infra' ? '#0ea5e9' : 'transparent', color: tab === 'infra' ? '#fff' : 'var(--text-muted)', border: 'none' }} onClick={() => setTab('infra')}>Infrastructure System</button>
          <button className={`btn ${tab === 'org' ? 'btn-primary' : ''}`} style={{ background: tab === 'org' ? '#0ea5e9' : 'transparent', color: tab === 'org' ? '#fff' : 'var(--text-muted)', border: 'none' }} onClick={() => setTab('org')}>Organization Portal</button>
        </div>

        {tab === 'infra' && (
          <div className="p-card" style={{ maxWidth: 600, padding: 40}}>
            <h2 style={{ fontSize: '1.8rem', color: 'var(--text-primary)', marginBottom: 16 }}>DKG Threshold Node</h2>
            <p style={{ color: 'var(--text-secondary)', marginBottom: 30, lineHeight: 1.6 }}>Initialize the Decentralized Key Generation network and act as the core cryptographic infrastructure operator.</p>
            <button className="btn btn-primary" style={{ background: '#ff6a00', color: 'var(--text-primary)', width: '100%', height: 50, fontSize: '1.1rem' }} onClick={() => onSelect('admin')}>
              Activate DKG Infrastructure
            </button>
          </div>
        )}

        {tab === 'org' && !selectedOrg && (
          <div>
            <h2 style={{ fontSize: '1.5rem', color: 'var(--text-primary)', marginBottom: 24 }}>Select Organization Sector</h2>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 16 }}>
              {orgRoles.map(r => (
                <div key={r.key} className="p-card" style={{ padding: 20, cursor: 'pointer', border: `1px solid ${r.accent}40`, transition: 'all 0.2s' }}
                     onClick={() => setSelectedOrg(r.key)}
                     onMouseEnter={(e) => { e.currentTarget.style.transform = 'translateY(-3px)'; e.currentTarget.style.borderColor = r.accent; }}
                     onMouseLeave={(e) => { e.currentTarget.style.transform = 'translateY(0)'; e.currentTarget.style.borderColor = `${r.accent}40`; }}>
                  <div style={{ color: r.accent, marginBottom: 12 }}>{r.icon}</div>
                  <h4 style={{ color: 'var(--text-primary)', fontSize: '1.1rem', marginBottom: 4 }}>{r.title}</h4>
                  <p style={{ color: 'var(--text-primary)', fontSize: '0.8rem' }}>{r.subtitle}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === 'org' && selectedOrg && (
          <div className="p-card" style={{ maxWidth: 450, padding: 40, margin: '0 auto', border: `1px solid ${roles.find(r=>r.key===selectedOrg)?.accent}60` }}>
            <button onClick={() => setSelectedOrg(null)} style={{ background: 'none', border: 'none', color: 'var(--text-primary)', marginBottom: 20, cursor: 'pointer', fontSize: '0.8rem' }}>← Change Sector</button>
            <div style={{ color: roles.find(r=>r.key===selectedOrg)?.accent, marginBottom: 20, display: 'flex', justifyContent: 'center' }}>
              {roles.find(r=>r.key===selectedOrg)?.icon}
            </div>
            <h2 style={{ fontSize: '1.5rem', color: 'var(--text-primary)', marginBottom: 30, textAlign: 'center' }}>{roles.find(r=>r.key===selectedOrg)?.title} Login</h2>
            
            <form onSubmit={handleLogin}>
              <div className="form-group" style={{ marginBottom: 20 }}>
                <label className="form-label">Organization Name (e.g. Stanford Univ)</label>
                <input className="form-input" value={orgName} onChange={e=>setOrgName(e.target.value)} required />
              </div>
              <div className="form-group" style={{ marginBottom: 20 }}>
                <label className="form-label">Organization ID (Tax ID / Registration)</label>
                <input className="form-input" value={orgId} onChange={e=>setOrgId(e.target.value)} required />
              </div>
              <div className="form-group" style={{ marginBottom: 30 }}>
                <label className="form-label">Paid Subscription Auth Code</label>
                <input type="password" className="form-input" value={subCode} onChange={e=>setSubCode(e.target.value)} required />
              </div>
              {error && <div style={{ color: '#ef4444', marginBottom: 20, fontSize: '0.85rem', textAlign: 'center' }}>{error}</div>}
              <button type="submit" className="btn btn-primary" style={{ width: '100%', background: roles.find(r=>r.key===selectedOrg)?.accent, height: 46 }}>
                Authenticate Node
              </button>
            </form>
          </div>
        )}

      </div>
    </div>
  );
}

/* ─────────────────────────────────────────
   VERIFIER FLOW
───────────────────────────────────────── */
function VerifierFlow({ onSelect, onBack }: { onSelect: (r: Role) => void, onBack: () => void }) {
  const verifierTypes = [
    { name: 'Airlines / TSA', icon: <Plane size={32} />, color: '#14b8a6' },
    { name: 'Bank / Lender', icon: <Landmark size={32} />, color: '#0ea5e9' },
    { name: 'Employer / HR', icon: <Briefcase size={32} />, color: '#8b5cf6' },
    { name: 'Bar / Club / Age Restricted', icon: <ShieldAlert size={32} />, color: '#f43f5e' },
    { name: 'Custom Application', icon: <Layers size={32} />, color: '#10b981' }
  ];

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', position: 'relative', paddingTop: 60 }}>
      <div className="bg-layer bg-mesh" />
      <GlobalNetwork />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      
      <div style={{ position: 'relative', zIndex: 10, width: '100%', maxWidth: 800, padding: 20 }}>
        <button onClick={onBack} className="btn" style={{ background: 'transparent', color: 'var(--text-primary)', marginBottom: 40, display: 'flex', alignItems: 'center', gap: 8 }}>
          <ArrowRight size={14} style={{ transform: 'rotate(180deg)' }} /> Back to Main Menu
        </button>

        <h2 style={{ fontSize: '2rem', color: 'var(--text-primary)', marginBottom: 10 }}>Specify Verifier Type</h2>
        <p style={{ color: 'var(--text-secondary)', marginBottom: 40 }}>Who are you verifying credentials for?</p>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 16 }}>
          {verifierTypes.map(v => (
            <div key={v.name} className="p-card" style={{ padding: 30, cursor: 'pointer', border: `1px solid ${v.color}40`, textAlign: 'center', transition: 'all 0.2s' }}
                 onClick={() => onSelect('verifier')}
                 onMouseEnter={(e) => { e.currentTarget.style.transform = 'translateY(-3px)'; e.currentTarget.style.borderColor = v.color; }}
                 onMouseLeave={(e) => { e.currentTarget.style.transform = 'translateY(0)'; e.currentTarget.style.borderColor = `${v.color}40`; }}>
              <div style={{ color: v.color, marginBottom: 16 }}>{v.icon}</div>
              <h4 style={{ color: 'var(--text-primary)', fontSize: '1rem' }}>{v.name}</h4>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
export default function App() {
  const [appStage, setAppStage] = useState<'landing' | 'checkout' | 'role-selection' | 'issuer-flow' | 'verifier-flow' | 'app'>('landing');
  const [selectedPlan, setSelectedPlan] = useState<{name: string, price: number, role: 'issuer'|'verifier'|'holder'} | null>(null);
  const [role, setRole] = useState<Role | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>('dashboard');
  const [hoveredNav, setHoveredNav] = useState<Tab | null>(null);

  const handleSelectRole = (r: Role) => {
    setRole(r);
    if (r === 'admin')  setActiveTab('dashboard');
    if (['edu', 'med', 'finance', 'gov', 'hr', 'realestate', 'travel', 'insurance', 'web3', 'telecom', 'gaming', 'legal', 'retail'].includes(r)) setActiveTab('did');
    if (r === 'holder') setActiveTab('prover');
    if (r === 'verifier') setActiveTab('verifier');
  };


  // DKG State
  const [dkgStatus, setDkgStatus] = useState<'idle' | 'round1' | 'round2' | 'complete'>('idle');
  const [participants, setParticipants] = useState<Participant[]>([
    { id: 1, name: "Zurich Issuer Node",      secret: "", commitments: [], shares: {}, status: 'idle' },
    { id: 2, name: "MIT Identity Authority",   secret: "", commitments: [], shares: {}, status: 'idle' },
    { id: 3, name: "Stanford Verification Hub",secret: "", commitments: [], shares: {}, status: 'idle' },
    { id: 4, name: "Cambridge Trust Node",     secret: "", commitments: [], shares: {}, status: 'idle' },
    { id: 5, name: "Tokyo DID Issuer",         secret: "", commitments: [], shares: {}, status: 'idle' },
  ]);
  const [groupAddress, setGroupAddress] = useState('');
  const [activeSigners, setActiveSigners] = useState<number[]>([1, 2, 3]);
  


  // DID State
  const [registeredDIDs, setRegisteredDIDs] = useState<{ [key: string]: DIDDoc }>({
    "did:ethr:0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266": {
      id: "did:ethr:0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266",
      controller: "0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266",
      publicKey: "049e82e81fa9b1037995c6b0a088e482cf1f4bb988119e448add75db49b5c99984b",
      ipfsPointer: "QmYwAPJzv5CZ1A3SY5t4D6Z7gG1S1e5qf25uD1954G",
      updated: "2026-06-21T16:00:00Z"
    }
  });
  const [newDIDAddress, setNewDIDAddress] = useState("0x70997970C51812dc3A010C7d01b50e0d17dc79C8");
  const [newDIDPublicKey, setNewDIDPublicKey] = useState("0x04f9c46c9bde8029eb7a255ea7929441c53f294766c29f9374f9ef09d499cc9d6aa");
  const [resolveDIDInput, setResolveDIDInput] = useState("did:ethr:0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266");
  const [resolvedDoc, setResolvedDoc] = useState<DIDDoc | null>(null);

  // Issuer State
  const [issuedVCs, setIssuedVCs] = useState<VC[]>([]);
  const [issuerHolderDID, setIssuerHolderDID] = useState("did:ethr:0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266");
  const [issuerAge, setIssuerAge] = useState(27);
  const [issuerIncome, setIssuerIncome] = useState(85000);
  const [revocationIndex, setRevocationIndex] = useState(5);
  const [revokeIndexToUpdate, setRevokeIndexToUpdate] = useState(5);
  const [issuerAttachment, setIssuerAttachment] = useState("");
  const [recentIssuedVC, setRecentIssuedVC] = useState<VC | null>(null);
  
  // Custom Attributes for Portals
  const [customAttributes, setCustomAttributes] = useState<Record<string, string>>({
    name: "Alice Smith", degree: "B.S. Computer Science", gpa: "3.85",
    bloodType: "O+", vaccination: "Fully Vaccinated",
    creditScore: "780", accountTier: "Platinum"
  });

  // ZK State
  const [userVC, setUserVC] = useState<VC | null>(null);
  const [provenMinAge, setProvenMinAge] = useState(18);
  const [provenMaxAge, setProvenMaxAge] = useState(150);
  const [provenMinIncome, setProvenMinIncome] = useState(50000);
  const [provenMinCreditScore, setProvenMinCreditScore] = useState(700);
  const [zkStatus, setZkStatus] = useState<'idle' | 'proving' | 'verified' | 'failed'>('idle');
  const [zkProof, setZkProof] = useState<any>(null);
  const [verificationLogs, setVerificationLogs] = useState<string[]>([]);
  
  const [networkPresentationRequest, setNetworkPresentationRequest] = useState<PresentationRequest | null>(null);
  const [networkSubmittedProof, setNetworkSubmittedProof] = useState<any>(null);
  const [credentialRequests, setCredentialRequests] = useState<CredentialRequest[]>([]);
  const [requestSector, setRequestSector] = useState('edu');
  const [requestInstitution, setRequestInstitution] = useState('');

  useEffect(() => {
    fetch('/api/status').then(r => r.json()).then(data => {
      if (data.dkgStatus) setDkgStatus(data.dkgStatus);
      if (data.groupAddress) setGroupAddress(data.groupAddress);
      if (data.participants) setParticipants(data.participants);
      if (data.verificationLogs) setVerificationLogs(data.verificationLogs);
    }).catch(() => {});
  }, []);

  const handleStartDKG = async () => {
    setDkgStatus('round1');
    try {
      const res = await fetch('/api/dkg/start', { method: 'POST' });
      const data = await res.json();
      if (data.status === 'success') {
        setGroupAddress(data.groupAddress);
        setParticipants(data.participants);
        setDkgStatus('complete');
        setRegisteredDIDs(prev => ({
          ...prev,
          [`did:ethr:${data.groupAddress}`]: {
            id: `did:ethr:${data.groupAddress}`, controller: data.groupAddress,
            publicKey: "047e85258f86f4ce6ab8827279cfffb922668545ab89d38ef16fde81cc52d6d1d6",
            ipfsPointer: "QmDKGGroupPublicKeyThreshold", updated: new Date().toISOString()
          }
        }));
      } else { alert("DKG Failed: " + data.message); setDkgStatus('idle'); }
    } catch (e: any) { alert("DKG Failed: " + e.message); setDkgStatus('idle'); }
  };

  const handleProactiveRefresh = async () => {
    if (dkgStatus !== 'complete') return;
    setParticipants(prev => prev.map(p => ({ ...p, status: 'refreshed' })));
    try {
      const res = await fetch('/api/dkg/refresh', { method: 'POST' });
      const data = await res.json();
      if (data.status === 'success') setParticipants(data.participants);
      else { alert("Refresh Failed: " + data.message); setParticipants(prev => prev.map(p => ({ ...p, status: 'verified' }))); }
    } catch (e: any) { alert("Refresh Failed: " + e.message); setParticipants(prev => prev.map(p => ({ ...p, status: 'verified' }))); }
  };

  const handleCreateDID = async () => {
    try {
      const res = await fetch('/api/did/create', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ address: newDIDAddress, publicKey: newDIDPublicKey }) });
      const data = await res.json();
      if (data.status === 'success') {
        const doc: DIDDoc = { id: data.did, controller: data.doc.verificationMethod[0].controller,
          publicKey: data.doc.verificationMethod[0].publicKeyHex, ipfsPointer: data.ipfsPointer, updated: new Date().toISOString() };
        setRegisteredDIDs(prev => ({ ...prev, [data.did]: doc }));
      } else alert("DID Creation Failed: " + data.message);
    } catch (e: any) { alert("DID Creation Failed: " + e.message); }
  };

  const handleResolveDID = async () => {
    try {
      const res = await fetch('/api/did/resolve', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ did: resolveDIDInput }) });
      const data = await res.json();
      if (data.status === 'success') {
        setResolvedDoc({ id: data.doc.id, controller: data.doc.verificationMethod[0].controller,
          publicKey: data.doc.verificationMethod[0].publicKeyHex, ipfsPointer: data.doc.service[0].serviceEndpoint,
          updated: new Date().toISOString() });
      } else setResolvedDoc(null);
    } catch { setResolvedDoc(null); }
  };

  const handleIssueCredential = async (sector: string = 'edu') => {
    if (activeSigners.length < 3) { alert("Need at least 3 signers (t+1)."); return; }
    
    // Filter attributes based on the current portal role
    const filteredAttributes: Record<string, string | number> = { name: customAttributes.name };
    if (customAttributes.institution) {
      filteredAttributes.institution = customAttributes.institution;
    }
    if (role === 'edu') {
      filteredAttributes.degree = customAttributes.degree;
      filteredAttributes.gpa = customAttributes.gpa;
    } else if (role === 'med') {
      filteredAttributes.bloodType = customAttributes.bloodType;
      filteredAttributes.vaccination = customAttributes.vaccination;
    } else if (role === 'finance' || role === 'bank') {
      filteredAttributes.accountTier = customAttributes.accountTier;
      filteredAttributes.creditScore = Number(customAttributes.creditScore);
      filteredAttributes.income = Number(issuerIncome);
    } else if (role === 'gov') {
      filteredAttributes.nationality = customAttributes.nationality;
      filteredAttributes.idNumber = customAttributes.idNumber;
      filteredAttributes.age = Number(issuerAge);
    } else if (role === 'telecom') {
      filteredAttributes.phoneNumber = customAttributes.phoneNumber;
      filteredAttributes.planType = customAttributes.planType;
    } else if (role === 'hr') {
      filteredAttributes.department = customAttributes.department;
      filteredAttributes.employmentStatus = customAttributes.employmentStatus;
    }

    try {
      const res = await fetch('/api/credential/issue', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ holderDID: issuerHolderDID, revocationIndex: Number(revocationIndex), attachmentContent: issuerAttachment, customAttributes: { ...filteredAttributes, portalType: role } }) });
      const data = await res.json();
      if (data.status === 'success') { 
        setIssuedVCs(prev => [data.vc, ...prev]); 
        setRecentIssuedVC(data.vc); 
        setIssuerAttachment(""); 
        setCredentialRequests(prev => prev.map(r => r.holderDID === issuerHolderDID ? { ...r, status: 'issued' } : r));
      }
      else alert("Credential Issuance Failed: " + data.message);
    } catch (e: any) { alert("Credential Issuance Failed: " + e.message); }
  };

  const handleRevokeCredential = async () => {
    try {
      const res = await fetch('/api/credential/revoke', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ revocationIndex: Number(revokeIndexToUpdate) }) });
      const data = await res.json();
      if (data.status === 'success') { alert(data.message); }
      else alert("Revocation Failed: " + data.message);
    } catch (e: any) { alert("Revocation Failed: " + e.message); }
  };

  const handleGenerateZKProof = async (proofType: number) => {
    if (!userVC) return;
    setZkStatus('proving');
    try {
      const res = await fetch('/api/proof/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ proofType, vc: userVC, minAge: provenMinAge, maxAge: provenMaxAge, threshold: proofType === 3 ? provenMinCreditScore : provenMinIncome }) });
      const data = await res.json();
      if (data.status === 'success') {
        const proof = { proofType, solidityProof: data.solidityProof, publicSignals: data.publicSignals,
          holderDID: userVC.credentialSubject.id, credentialHash: data.credentialHash, nonce: data.nonce,
          revocationListId: userVC.credentialStatus.id, revocationIndex: userVC.credentialStatus.statusListIndex };
        setZkProof(proof); setZkStatus('verified');
        const verifyRes = await fetch('/api/proof/verify', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(proof) });
        const verifyData = await verifyRes.json();
        if (verifyData.status === 'success') setVerificationLogs(prev => [verifyData.log, ...prev]);
      } else { setZkStatus('failed'); }
    } catch { setZkStatus('failed'); }
  };

  const handleGenerateAndSendZKProof = async () => {
    if (!userVC || !networkPresentationRequest) return;
    setZkStatus('proving');
    try {
      const { proofType, minAge, minIncome, minCreditScore } = networkPresentationRequest;
      const threshold = proofType === 1 ? minIncome : (proofType === 3 ? minCreditScore : undefined);

      const res = await fetch('/api/proof/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ proofType, vc: userVC, minAge, maxAge: 150, threshold }) });
      const data = await res.json();
      if (data.status === 'success') {
        const proof = { proofType, solidityProof: data.solidityProof, publicSignals: data.publicSignals,
          holderDID: userVC.credentialSubject.id, credentialHash: data.credentialHash, nonce: data.nonce,
          revocationListId: userVC.credentialStatus.id, revocationIndex: userVC.credentialStatus.statusListIndex };
        setZkProof(proof); setZkStatus('verified');
        const verifyRes = await fetch('/api/proof/verify', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(proof) });
        const verifyData = await verifyRes.json();
        if (verifyData.status === 'success') {
          setVerificationLogs(prev => [verifyData.log, ...prev]);
          setNetworkSubmittedProof(proof);
        } else { 
          setZkStatus('failed'); 
          alert("On-chain verification failed: " + verifyData.message);
        }
      } else { setZkStatus('failed'); }
    } catch { setZkStatus('failed'); }
  };

    const allNavItems: { key: Tab; label: string; icon: React.ReactNode; roles: Role[] }[] = [
    { key: 'dashboard', label: 'Dashboard',        icon: <LayoutDashboard size={15} />, roles: ['admin'] },
    { key: 'dkg',       label: 'DKG Ceremony',      icon: <KeyRound size={15} />,        roles: ['admin'] },
    { key: 'did',       label: 'DID Registry',      icon: <IdCard size={15} />,          roles: ['edu', 'med', 'finance', 'gov', 'hr', 'realestate', 'travel', 'insurance', 'web3', 'telecom', 'gaming', 'legal', 'retail'] },
    { key: 'issuer',    label: 'Issuer Dashboard',  icon: <Building size={15} />,        roles: ['edu', 'med', 'finance', 'gov', 'hr', 'realestate', 'travel', 'insurance', 'web3', 'telecom', 'gaming', 'legal', 'retail'] },
    { key: 'prover',    label: 'ZK Wallet',         icon: <ShieldCheck size={15} />,     roles: ['holder'] },
    { key: 'verifier',  label: 'Verifier Portal',   icon: <CheckCircle size={15} />,     roles: ['verifier'] },
  ];
  const navItems = allNavItems.filter(item => item.roles.includes(role!));

    const roleConfig: Record<Role, { label: string; color: string }> = {
    admin:      { label: 'System Admin', color: 'var(--accent-lava)' },
    holder:     { label: 'Holder',       color: 'var(--accent-gold)' },
    verifier:   { label: 'Relying Party',color: 'var(--accent-emerald)' },
    edu:        { label: 'University',   color: 'var(--accent-amber)' },
    med:        { label: 'Hospital',     color: '#ef4444' },
    finance:    { label: 'Bank',         color: '#0ea5e9' },
    gov:        { label: 'Government',   color: '#6366f1' },
    hr:         { label: 'HR Dept',      color: '#8b5cf6' },
    realestate: { label: 'Real Estate',  color: '#f97316' },
    travel:     { label: 'Immigration',  color: '#14b8a6' },
    insurance:  { label: 'Insurance',    color: '#f43f5e' },
    web3:       { label: 'Web3 DAO',     color: '#8b5cf6' },
    telecom:    { label: 'Telecom',      color: '#06b6d4' },
    gaming:     { label: 'Gaming',       color: '#10b981' },
    legal:      { label: 'Notary',       color: '#64748b' },
    retail:     { label: 'Commerce',     color: '#ec4899' },
  };

  const megaVariants = {
    hidden: { opacity: 0, y: -6 },
    visible: { opacity: 1, y: 0, transition: { duration: 0.25, ease: [0.22, 1, 0.36, 1] as [number,number,number,number], staggerChildren: 0.04 } },
    exit:   { opacity: 0, y: -6, transition: { duration: 0.2 } },
  };
  const colItemVariants = {
    hidden: { opacity: 0, y: -4 },
    visible: { opacity: 1, y: 0 },
  };

  
  if (appStage === 'landing') {
    return <LandingPage 
      onBypass={() => setAppStage('role-selection')} 
      onSelectPlan={(plan) => {
        setSelectedPlan(plan);
        setAppStage('checkout');
      }} 
    />;
  }

  if (appStage === 'checkout' && selectedPlan) {
    return <CheckoutFlow 
      plan={selectedPlan} 
      onCancel={() => setAppStage('landing')}
      onComplete={() => setAppStage('role-selection')} 
    />;
  }

  if (appStage === 'role-selection') {
    return <MainRoleSelect dkgStatus={dkgStatus} onSelect={(r) => {
      if (r === 'holder') { setRole('holder'); handleSelectRole('holder'); setAppStage('app'); }
      if (r === 'issuer') setAppStage('issuer-flow');
      if (r === 'verifier') setAppStage('verifier-flow');
    }} />;
  }
  if (appStage === 'issuer-flow') return <IssuerFlow onSelect={(r) => { setRole(r); handleSelectRole(r); setAppStage('app'); }} onBack={() => setAppStage('role-selection')} />;
  if (appStage === 'verifier-flow') return <VerifierFlow onSelect={(r) => { setRole(r); handleSelectRole(r); setAppStage('app'); }} onBack={() => setAppStage('role-selection')} />;

  if (!role) return null;


  return (
    <div data-theme={role} style={{ minHeight: '100vh', background: 'var(--bg-primary)' }}>
      {/* Background layers */}
      <div className="bg-layer bg-mesh" />
      
      {/* Global Network Background */}
      <GlobalNetwork />

      <div className="bg-layer bg-beam" />
      <div className="bg-layer bg-wave" />
      <EnergyCanvas />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      <CursorGlow />

      {/* ── TOP NAVIGATION ── */}
      <nav className="top-nav" onMouseLeave={() => setHoveredNav(null)}>
        <div className="nav-logo" style={{ display: 'flex', alignItems: 'center' }}><img src="/logo.png" alt="Logo" style={{ height: 26, marginRight: 10 }} /><span>SOVEREIGNVAULT</span></div>

        <div className="nav-links">
          {navItems.map(item => (
            <button key={item.key}
              className={`nav-link ${activeTab === item.key ? 'active' : ''}`}
              onClick={() => { setActiveTab(item.key); setHoveredNav(null); }}
              onMouseEnter={() => setHoveredNav(item.key)}>
              {item.icon}
              {item.label}
              <ChevronDown size={12} style={{ opacity: 0.4, transition: 'transform 0.25s ease',
                transform: hoveredNav === item.key ? 'rotate(180deg)' : 'rotate(0deg)' }} />
            </button>
          ))}
        </div>

        <div className="nav-status">
          <div className="nav-status-dot" />
          <span>Arbitrum L2 · 31337</span>
          <div style={{
            display: 'flex', alignItems: 'center', gap: 6,
            padding: '4px 12px', borderRadius: 20,
            background: `${roleConfig[role!].color}15`,
            border: `1px solid ${roleConfig[role!].color}30`,
            color: roleConfig[role!].color,
            fontSize: '0.72rem', fontWeight: 700,
            letterSpacing: 1, textTransform: 'uppercase',
            marginLeft: 8,
          }}>
            {roleConfig[role!].label}
          </div>
          <button onClick={() => { 
            setRole(null); 
            setAppStage('role-selection'); 
            setNetworkPresentationRequest(null);
            setNetworkSubmittedProof(null);
            setZkProof(null);
            setZkStatus('idle');
            setUserVC(null);
          }}
            style={{ background: 'var(--bg-card)', border: '1px solid rgba(255,255,255,0.08)',
              color: 'var(--text-primary)', borderRadius: 8, padding: '4px 12px',
              fontSize: '0.75rem', cursor: 'pointer', fontFamily: 'inherit',
              transition: 'all 0.2s ease', marginLeft: 4,
              display: 'flex', alignItems: 'center', gap: 5 }}
            onMouseEnter={e => { (e.currentTarget as HTMLElement).style.color = '#ef4444'; (e.currentTarget as HTMLElement).style.borderColor = 'rgba(239,68,68,0.3)'; }}
            onMouseLeave={e => { (e.currentTarget as HTMLElement).style.color = 'var(--text-muted)'; (e.currentTarget as HTMLElement).style.borderColor = 'rgba(255,255,255,0.08)'; }}>
            <Lock size={11} /> Logout
          </button>
        </div>
      </nav>

      {/* ── MEGA MENU ── */}
      <AnimatePresence>
        {hoveredNav && (
          <motion.div className="mega-panel"
            variants={megaVariants} initial="hidden" animate="visible" exit="exit"
            onMouseEnter={() => setHoveredNav(hoveredNav)}
            onMouseLeave={() => setHoveredNav(null)}>
            <div className="mega-panel-inner">
              {megaMenus[hoveredNav].cols.map((col, ci) => (
                <motion.div key={ci} variants={colItemVariants}>
                  <div className="mega-col-title">{col.title}</div>
                  {col.items.map((item, ii) => (
                    <motion.div key={ii} className="mega-link" variants={colItemVariants}
                      onClick={() => { setActiveTab(hoveredNav!); setHoveredNav(null); }}>
                      <div className="mega-link-icon">{item.icon}</div>
                      <div className="mega-link-text">
                        <h4>{item.label}</h4>
                        <p>{item.desc}</p>
                      </div>
                    </motion.div>
                  ))}
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── MAIN CONTENT ── */}
      <div className="main-content">
        <AnimatePresence mode="wait">
          <motion.div key={activeTab}
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0, transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] } }}
            exit={{ opacity: 0, y: -10, transition: { duration: 0.25 } }}>

            {/* ─ DASHBOARD ─ */}
            {activeTab === 'dashboard' && (
              <div>
                <h1 className="page-title">Security & Cost Overview</h1>
                <p className="page-subtitle">
                  Real-time cryptographic parameters and network telemetry for the SovereignVault threshold identity system.
                </p>

                {/* Metric cards */}
                <div className="grid-3" style={{ marginBottom: 32 }}>
                  {[
                    {
                      label: 'Active DKG Group', sub: 'Threshold 2-of-5 active',
                      value: groupAddress ? `${groupAddress.slice(0,10)}…${groupAddress.slice(-6)}` : '—',
                      mono: true, badge: groupAddress ? 'LIVE' : 'PENDING'
                    },
                    { label: 'Registered DIDs', sub: 'W3C compliant identities', value: Object.keys(registeredDIDs).length.toString(), badge: 'ON-CHAIN' },
                    { label: 'Verification Cost', sub: 'Optimized UUPS proxy', value: '89,772', unit: 'gas', badge: 'L2' },
                  ].map((m, i) => (
                    <TiltCard key={i} className="p-card">
                      <div className="metric-label">{m.label}</div>
                      <div className="metric-value" style={{ fontFamily: m.mono ? 'JetBrains Mono, monospace' : undefined, fontSize: m.mono ? '1.1rem' : undefined }}>
                        {m.value}{m.unit && <span style={{ fontSize: '1rem', marginLeft: 4, color: 'var(--text-secondary)', fontWeight: 400 }}>{m.unit}</span>}
                      </div>
                      <div className="metric-sub">
                        <span className="metric-badge">{m.badge}</span>
                        {m.sub}
                      </div>
                    </TiltCard>
                  ))}
                </div>

                {/* Cost comparison */}
                <TiltCard className="p-card-lg" style={{ marginBottom: 32 }}>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 48, alignItems: 'center' }}>
                    <div>
                      <h3 style={{ fontSize: '1.25rem', fontWeight: 600, marginBottom: 14 }}>
                        On-Chain Verification Cost
                      </h3>
                      <p style={{ color: 'var(--text-secondary)', fontSize: '0.92rem', lineHeight: 1.7, marginBottom: 28 }}>
                        SovereignVault routes all verification through Arbitrum L2 rollups, reducing Groth16 pairing costs from $8+ on Ethereum mainnet to fractions of a cent via UUPS proxy optimization.
                      </p>
                      <div style={{ display: 'flex', gap: 32 }}>
                        {[['L1 Gas', '30 Gwei', 'var(--text-secondary)'], ['L2 Gas', '0.1 Gwei', 'var(--accent-lava)'], ['Saved', '99.67%', 'var(--accent-gold)']].map(([k, v, c]) => (
                          <div key={k}>
                            <div style={{ fontSize: '0.72rem', fontWeight: 700, letterSpacing: 1, textTransform: 'uppercase', color: 'var(--text-primary)', marginBottom: 4 }}>{k}</div>
                            <div style={{ fontSize: '1.1rem', fontWeight: 700, color: c }}>{v}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div>
                      {[{ label: 'Ethereum L1', value: '$8.08', cls: 'l1', width: '100%' },
                        { label: 'SovereignVault L2', value: '$0.027', cls: 'l2', width: '3.4%' }].map(b => (
                        <div key={b.cls} className="thermo-row">
                          <div className="thermo-label">
                            <span style={{ fontWeight: 500 }}>{b.label}</span>
                            <span style={{ color: b.cls === 'l1' ? '#ef4444' : 'var(--accent-gold)', fontWeight: 700 }}>{b.value}</span>
                          </div>
                          <div className="thermo-track">
                            <div className={`thermo-fill ${b.cls}`} style={{ width: b.width }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </TiltCard>

                {/* Verification logs */}
                <TiltCard className="p-card">
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 }}>
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 600 }}>Verification Logs</h3>
                    <span className="tag tag-orange"><Activity size={10} style={{ marginRight: 4 }} />LIVE</span>
                  </div>
                  <div className="terminal" style={{ maxHeight: 200, overflowY: 'auto' }}>
                    {verificationLogs.length === 0
                      ? <span className="dim">// Awaiting proof verifications...</span>
                      : verificationLogs.map((l, i) => (
                        <div key={i} style={{ marginBottom: 12, paddingBottom: 10, borderBottom: '1px solid rgba(255,255,255,0.04)', whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>{l}</div>
                      ))}
                  </div>
                </TiltCard>
              </div>
            )}

            {/* ─ DKG ─ */}
            {activeTab === 'dkg' && (
              <div>
                <h1 className="page-title">Distributed Key Generation</h1>
                <p className="page-subtitle">
                  Pedersen (t,n) threshold ceremony across 5 autonomous issuer nodes. Generates a joint group key without any single party holding the full secret.
                </p>

                <div className="grid-2-1" style={{ alignItems: 'start' }}>
                  <TiltCard className="p-card-lg" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 32 }}>
                    <div style={{ alignSelf: 'flex-start', width: '100%' }}>
                      <h3 style={{ fontSize: '1.15rem', fontWeight: 600, marginBottom: 6 }}>Ignition Ring</h3>
                      <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                        Nodes exchange polynomial commitments and verify Feldman VSS shares.
                      </p>
                    </div>

                    <DKGRing participants={participants} dkgStatus={dkgStatus} />

                    <div style={{ display: 'flex', gap: 14, width: '100%' }}>
                      <button className="btn btn-primary" style={{ flex: 1 }}
                        onClick={handleStartDKG} disabled={dkgStatus !== 'idle'}>
                        <KeyRound size={15} />
                        {dkgStatus === 'round1' ? 'Running…' : 'Run DKG Ceremony'}
                      </button>
                      <button className="btn btn-secondary"
                        onClick={handleProactiveRefresh} disabled={dkgStatus !== 'complete' || participants.some(p => p.status === 'refreshed')}>
                        {participants.some(p => p.status === 'refreshed') ? 'Refreshing...' : 'Refresh Shares'}
                      </button>
                    </div>
                  </TiltCard>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                    <TiltCard className="p-card">
                      <div style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: 1.5, textTransform: 'uppercase', color: 'var(--text-primary)', marginBottom: 16 }}>Protocol Console</div>
                      <div className="terminal" style={{ minHeight: 140, fontSize: '0.78rem' }}>
                        {dkgStatus === 'idle' && <><span className="dim">// Pedersen DKG Protocol ready</span><br /><span className="dim">// Scheme: t=2, n=5 (secp256k1)</span><br /><span className="dim">// Awaiting ceremony trigger...</span></>}
                        {dkgStatus === 'round1' && <><span className="hot">[R1]</span>{' Generating polynomials f_i(x)...'}<br /><span className="hot">[R1]</span>{' Computing Feldman commitments...'}<br /><span className="hot">[R1]</span>{' Broadcasting to all 5 nodes...'}</>}
                        {dkgStatus === 'complete' && <><span className="gold">[OK]</span>{' DKG complete. Group key reconstructed.'}<br /><span className="dim">{'Address: '}</span><span className="gold">{groupAddress}</span><br /><span className="dim">{'// Ready for threshold VC signing.'}</span></>}
                      </div>
                    </TiltCard>

                    <TiltCard className="p-card">
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                        <div style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: 1.5, textTransform: 'uppercase', color: 'var(--text-primary)' }}>Consortium Infrastructure</div>
                        <span className="tag" style={{ background: 'rgba(34,197,94,0.1)', color: '#22c55e', border: '1px solid rgba(34,197,94,0.2)' }}><Network size={10} style={{ marginRight: 4 }} />ALL SYSTEMS NOMINAL</span>
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                        {participants.map((p, i) => {
                          const ips = ['18.196.12.33', '54.172.99.11', '13.52.22.8', '35.176.104.2', '18.179.44.88'];
                          const regions = ['eu-central-1', 'us-east-1', 'us-west-1', 'eu-west-2', 'ap-northeast-1'];
                          const pings = ['12ms', '8ms', '14ms', '11ms', '24ms'];
                          return (
                            <div key={p.id} style={{ display: 'flex', flexDirection: 'column', gap: 6, paddingBottom: 10, borderBottom: i < 4 ? '1px solid rgba(255,255,255,0.04)' : 'none' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.85rem' }}>
                                <span style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{p.name}</span>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                  <span style={{ fontSize: '0.65rem', color: 'var(--text-secondary)' }}>{regions[i]}</span>
                                  <div style={{ width: 6, height: 6, borderRadius: '50%',
                                    background: p.status === 'verified' ? '#22c55e' : '#eab308',
                                    boxShadow: p.status === 'verified' ? '0 0 8px #22c55e' : 'none' }} />
                                </div>
                              </div>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: 'JetBrains Mono, monospace', fontSize: '0.72rem', color: 'var(--text-primary)' }}>
                                <span>{ips[i]} · <span style={{ color: '#22c55e' }}>{pings[i]}</span></span>
                                <span style={{ color: p.status === 'verified' ? 'var(--accent-gold)' : 'var(--text-muted)' }}>
                                  {p.secret ? `s_${p.id} · 0x${p.secret.slice(2, 8)}…` : 'AWAITING DKG SYNC'}
                                </span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </TiltCard>
                  </div>
                </div>
              </div>
            )}

            {/* ─ DID ─ */}
            {activeTab === 'did' && (
              <div>
                <h1 className="page-title">W3C DID Registry</h1>
                <p className="page-subtitle">
                  Register Ethereum-anchored decentralized identifiers and resolve their JSON-LD W3C documents from the on-chain registry.
                </p>
                <div className="grid-equal" style={{ alignItems: 'start' }}>
                  <TiltCard className="p-card-lg">
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: 24 }}>Register DID Document</h3>
                    <div className="form-group">
                      <label className="form-label">Ethereum Address</label>
                      <input className="form-input" value={newDIDAddress} onChange={e => setNewDIDAddress(e.target.value)} />
                    </div>
                    <div className="form-group">
                      <label className="form-label">Public Key (Hex)</label>
                      <input className="form-input" value={newDIDPublicKey} onChange={e => setNewDIDPublicKey(e.target.value)} />
                    </div>
                    <button className="btn btn-primary" onClick={handleCreateDID} style={{ width: '100%', marginTop: 8 }}>
                      <IdCard size={15} /> Create W3C DID Document
                    </button>
                    <div className="divider" />
                    <div style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: 1.5, textTransform: 'uppercase', color: 'var(--text-primary)', marginBottom: 12 }}>
                      Registered DIDs ({Object.keys(registeredDIDs).length})
                    </div>
                    {Object.values(registeredDIDs).slice(0, 3).map(d => (
                      <div key={d.id} style={{ padding: '10px 14px', borderRadius: 10, background: 'var(--bg-card)', border: '1px solid var(--border-subtle)', marginBottom: 8, cursor: 'pointer' }}
                        onClick={() => { setResolveDIDInput(d.id); }}>
                        <div style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: '0.75rem', color: 'var(--accent-amber)' }}>{d.id.slice(0, 38)}…</div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-primary)', marginTop: 3 }}>{d.updated.slice(0, 10)}</div>
                      </div>
                    ))}
                  </TiltCard>

                  <TiltCard className="p-card-lg">
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: 24 }}>Resolve DID</h3>
                    <div style={{ display: 'flex', gap: 10, marginBottom: 24 }}>
                      <input className="form-input" value={resolveDIDInput} onChange={e => setResolveDIDInput(e.target.value)} placeholder="did:ethr:0x…" />
                      <button className="btn btn-primary" onClick={handleResolveDID} style={{ whiteSpace: 'nowrap' }}>Resolve</button>
                    </div>
                    {resolvedDoc ? (
                      <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14, color: 'var(--accent-gold)', fontSize: '0.85rem', fontWeight: 600 }}>
                          <CheckCircle2 size={15} /> W3C Document Decoded
                        </div>
                        <pre className="terminal" style={{ fontSize: '0.73rem', maxHeight: 280 }}>
                          {JSON.stringify({ "@context": "https://www.w3.org/ns/did/v1", id: resolvedDoc.id,
                            verificationMethod: [{ id: `${resolvedDoc.id}#keys-1`, type: "Ed25519VerificationKey2020",
                            controller: resolvedDoc.id, publicKeyHex: resolvedDoc.publicKey }],
                            authentication: [`${resolvedDoc.id}#keys-1`],
                            service: [{ id: `${resolvedDoc.id}#ipfs-pointer`, type: "IPFSMetadata", serviceEndpoint: resolvedDoc.ipfsPointer }]
                          }, null, 2)}
                        </pre>
                      </div>
                    ) : (
                      <div style={{ textAlign: 'center', padding: '48px 24px', border: '1px dashed rgba(255,255,255,0.06)', borderRadius: 14, color: 'var(--text-primary)', fontSize: '0.88rem' }}>
                        Enter a registered DID to decode its W3C JSON-LD document.
                      </div>
                    )}
                  </TiltCard>
                </div>
              </div>
            )}

            {/* ─ ISSUER PORTALS ─ */}
            {activeTab === 'issuer' && (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
                  <div>
                    <h1 className="page-title" style={{ marginBottom: 4 }}>
                      {role === 'edu' && 'University Credentials Portal'}
                      {role === 'med' && 'Hospital Health Records Portal'}
                      {role === 'finance' && 'Banking KYC & Credit Portal'}
                      {role === 'gov' && 'Government & Identity Portal'}
                      {role === 'hr' && 'Employment & HR Portal'}
                      {role === 'realestate' && 'Real Estate & Housing Portal'}
                      {role === 'travel' && 'Travel & Immigration Portal'}
                      {role === 'insurance' && 'Insurance Providers Portal'}
                      {role === 'web3' && 'Web3 & DeFi Portal'}
                      {role === 'telecom' && 'Telecom & Utilities Portal'}
                      {role === 'gaming' && 'Gaming & Metaverse Portal'}
                      {role === 'legal' && 'Legal & Notary Portal'}
                      {role === 'retail' && 'E-Commerce & Retail Portal'}
                    </h1>
                    <p className="page-subtitle" style={{ marginBottom: 0 }}>Issue cryptographically verifiable credentials directly to user wallets.</p>
                  </div>
                </div>
                <div className="grid-2-1" style={{ alignItems: 'start' }}>
                  <TiltCard className="p-card-lg">
                    {credentialRequests.filter(r => r.status === 'pending').length > 0 && (
                      <div style={{ marginBottom: 30, padding: '16px', background: 'rgba(255,106,0,0.05)', border: '1px solid var(--accent-gold)', borderRadius: 12 }}>
                        <h3 style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--accent-gold)', marginBottom: 12 }}>Pending Verification Requests</h3>
                        {credentialRequests.filter(r => r.status === 'pending').map(req => (
                          <div key={req.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 14px', background: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: 8, marginBottom: 8 }}>
                            <div>
                              <div style={{ fontSize: '0.75rem', fontFamily: 'JetBrains Mono, monospace', color: 'var(--text-primary)' }}>{req.holderDID.slice(0, 24)}...</div>
                              {req.institutionName && <div style={{ fontSize: '0.75rem', color: 'var(--accent-gold)', marginTop: 4, fontWeight: 600 }}>{req.institutionName}</div>}
                              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', marginTop: 4 }}>Requested at {new Date(req.timestamp).toLocaleTimeString()}</div>
                            </div>
                            <button className="btn btn-secondary" style={{ padding: '4px 10px', fontSize: '0.75rem' }} onClick={() => {
                              setIssuerHolderDID(req.holderDID);
                              if (req.institutionName) {
                                setCustomAttributes({ ...customAttributes, institution: req.institutionName });
                              }
                            }}>
                              Auto-Fill
                            </button>
                          </div>
                        ))}
                      </div>
                    )}
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
                      <h3 style={{ fontSize: '1.1rem', fontWeight: 600 }}>Credential Subject Details</h3>
                      <button className="btn btn-secondary" style={{ padding: '4px 10px', fontSize: '0.75rem' }} onClick={() => alert('Simulating fetch from internal database...')}>
                        <Activity size={12} style={{ marginRight: 6 }} />
                        Fetch from Database
                      </button>
                    </div>

                    <div className="grid-equal">
                      <div className="form-group"><label className="form-label">Holder DID</label><input className="form-input" value={issuerHolderDID} onChange={e => setIssuerHolderDID(e.target.value)} /></div>
                      <div className="form-group"><label className="form-label">Issuing Institution</label><input className="form-input" placeholder="e.g. Chase Bank, Mayo Clinic" value={customAttributes.institution || ''} onChange={e => setCustomAttributes({...customAttributes, institution: e.target.value})} /></div>
                      
                      {role === 'edu' && (
                        <>
                          <div className="form-group"><label className="form-label">Student Name</label><input className="form-input" value={customAttributes.name} onChange={e => setCustomAttributes({...customAttributes, name: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Degree Program</label><input className="form-input" value={customAttributes.degree} onChange={e => setCustomAttributes({...customAttributes, degree: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Cumulative GPA</label><input className="form-input" value={customAttributes.gpa} onChange={e => setCustomAttributes({...customAttributes, gpa: e.target.value})} /></div>
                        </>
                      )}

                      {role === 'med' && (
                        <>
                          <div className="form-group"><label className="form-label">Patient Name</label><input className="form-input" value={customAttributes.name} onChange={e => setCustomAttributes({...customAttributes, name: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Blood Type</label><input className="form-input" value={customAttributes.bloodType} onChange={e => setCustomAttributes({...customAttributes, bloodType: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Vaccination Status</label><input className="form-input" value={customAttributes.vaccination} onChange={e => setCustomAttributes({...customAttributes, vaccination: e.target.value})} /></div>
                        </>
                      )}

                      {(role === 'finance' || role === 'bank') && (
                        <>
                          <div className="form-group"><label className="form-label">Customer Name</label><input className="form-input" value={customAttributes.name} onChange={e => setCustomAttributes({...customAttributes, name: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Account Tier</label><input className="form-input" value={customAttributes.accountTier} onChange={e => setCustomAttributes({...customAttributes, accountTier: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label" style={{ color: 'var(--accent-amber)' }}>Annual Income ($)</label><input className="form-input" type="number" value={issuerIncome} onChange={e => setIssuerIncome(Number(e.target.value))} /></div>
                          <div className="form-group"><label className="form-label" style={{ color: 'var(--accent-amber)' }}>Credit Score</label><input className="form-input" type="number" value={customAttributes.creditScore} onChange={e => setCustomAttributes({...customAttributes, creditScore: e.target.value})} /></div>
                        </>
                      )}

                      {role === 'gov' && (
                        <>
                          <div className="form-group"><label className="form-label">Citizen Name</label><input className="form-input" value={customAttributes.name} onChange={e => setCustomAttributes({...customAttributes, name: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Nationality</label><input className="form-input" value={customAttributes.nationality} onChange={e => setCustomAttributes({...customAttributes, nationality: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">ID Number</label><input className="form-input" value={customAttributes.idNumber} onChange={e => setCustomAttributes({...customAttributes, idNumber: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label" style={{ color: 'var(--accent-amber)' }}>Age</label><input className="form-input" type="number" value={issuerAge} onChange={e => setIssuerAge(Number(e.target.value))} /></div>
                        </>
                      )}

                      {role === 'telecom' && (
                        <>
                          <div className="form-group"><label className="form-label">Subscriber Name</label><input className="form-input" value={customAttributes.name} onChange={e => setCustomAttributes({...customAttributes, name: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Phone Number</label><input className="form-input" value={customAttributes.phoneNumber} onChange={e => setCustomAttributes({...customAttributes, phoneNumber: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Plan Type</label><input className="form-input" value={customAttributes.planType} onChange={e => setCustomAttributes({...customAttributes, planType: e.target.value})} /></div>
                        </>
                      )}

                      {role === 'hr' && (
                        <>
                          <div className="form-group"><label className="form-label">Employee Name</label><input className="form-input" value={customAttributes.name} onChange={e => setCustomAttributes({...customAttributes, name: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Department</label><input className="form-input" value={customAttributes.department} onChange={e => setCustomAttributes({...customAttributes, department: e.target.value})} /></div>
                          <div className="form-group"><label className="form-label">Employment Status</label><input className="form-input" value={customAttributes.employmentStatus} onChange={e => setCustomAttributes({...customAttributes, employmentStatus: e.target.value})} /></div>
                        </>
                      )}
                      
                    </div>
                    
                    <div className="form-group" style={{ marginTop: 16 }}><label className="form-label">Revocation Index</label><input className="form-input" type="number" value={revocationIndex} onChange={e => setRevocationIndex(Number(e.target.value))} /></div>
                    <div className="form-group" style={{ marginTop: 16 }}>
                      <label className="form-label">Document Attachment (Optional)</label>
                      <input className="form-input" placeholder="Enter text to simulate PDF upload to IPFS..." value={issuerAttachment} onChange={e => setIssuerAttachment(e.target.value)} />
                    </div>
                  </TiltCard>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                    <TiltCard className="p-card">
                      <h3 style={{ fontSize: '1.05rem', fontWeight: 600, marginBottom: 8 }}>Threshold Signers</h3>
                      <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 18, lineHeight: 1.5 }}>
                        Minimum 3 of 5 signers required (t+1) to aggregate a valid threshold signature.
                      </p>
                      {[1, 2, 3, 4, 5].map(id => (
                        <label key={id} className="check-row" style={{ cursor: 'pointer' }}>
                          <span style={{ fontSize: '0.88rem', fontWeight: 500, color: activeSigners.includes(id) ? 'var(--text-primary)' : 'var(--text-secondary)' }}>
                            Issuer Node {id}
                          </span>
                          <input type="checkbox" checked={activeSigners.includes(id)} onChange={() => setActiveSigners(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id])} />
                        </label>
                      ))}
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 20 }}>
                        <span style={{ fontSize: '0.82rem', fontWeight: 600, color: activeSigners.length >= 3 ? 'var(--accent-gold)' : 'var(--text-muted)' }}>
                          {activeSigners.length}/5 active
                        </span>
                        <button className="btn btn-primary" onClick={() => handleIssueCredential(role!)} disabled={activeSigners.length < 3}>
                          <FileSignature size={14} /> Issue VC
                        </button>
                      </div>
                    </TiltCard>

                    {recentIssuedVC && (
                      <TiltCard className="p-card">
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14, color: 'var(--accent-gold)', fontSize: '0.85rem', fontWeight: 600 }}>
                          <CheckCircle2 size={14} /> Credential Issued
                        </div>
                        <pre className="terminal" style={{ fontSize: '0.72rem', maxHeight: 260 }}>
                          {JSON.stringify(recentIssuedVC, null, 2)}
                        </pre>
                      </TiltCard>
                    )}

                    <TiltCard className="p-card">
                      <h3 style={{ fontSize: '1.05rem', fontWeight: 600, marginBottom: 8, color: 'var(--accent-lava)' }}>Revoke Credential</h3>
                      <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 18, lineHeight: 1.5 }}>
                        Update the on-chain StatusList2021 registry to instantly revoke an issued credential.
                      </p>
                      <div className="grid-equal" style={{ alignItems: 'end' }}>
                        <div className="form-group"><label className="form-label">Revocation Index</label><input className="form-input" type="number" value={revokeIndexToUpdate} onChange={e => setRevokeIndexToUpdate(Number(e.target.value))} /></div>
                        <button className="btn btn-secondary" onClick={handleRevokeCredential} style={{ height: 42, color: 'var(--accent-lava)', borderColor: 'rgba(255,106,0,0.3)' }}>
                           Revoke
                        </button>
                      </div>
                    </TiltCard>
                  </div>
                </div>
              </div>
            )}

            {/* ─ ZK PROVER ─ */}
            {activeTab === 'prover' && (
              <div>
                <h1 className="page-title">ZK-SNARK Wallet & Proof Forge</h1>
                <p className="page-subtitle">
                  Compute Groth16 zero-knowledge proofs for selective credential disclosure and verify them on-chain without revealing private attributes.
                </p>

                <div className="grid-1-2" style={{ alignItems: 'start' }}>
                  <TiltCard className="p-card">
                    <h3 style={{ fontSize: '1.05rem', fontWeight: 600, marginBottom: 20 }}>Holder Wallet</h3>
                    <div style={{ display: 'flex', gap: 10, marginBottom: 16 }}>
                      <select className="form-input" value={requestSector} onChange={e => setRequestSector(e.target.value)} style={{ flex: 1, height: 42 }}>
                        <option value="edu">University (Degree)</option>
                        <option value="med">Hospital (Health)</option>
                        <option value="finance">Bank (Financial)</option>
                        <option value="gov">Government (ID)</option>
                        <option value="travel">Immigration (Travel)</option>
                        <option value="hr">HR (Employment)</option>
                        <option value="realestate">Real Estate</option>
                        <option value="insurance">Insurance</option>
                      </select>
                      <input className="form-input" placeholder="Specific Institution (Optional)" value={requestInstitution} onChange={e => setRequestInstitution(e.target.value)} style={{ flex: 1, height: 42 }} />
                      <button className="btn btn-primary" style={{ padding: '0 20px', height: 42, whiteSpace: 'nowrap' }} onClick={() => {
                        const req: CredentialRequest = {
                          id: `req-${Date.now()}`,
                          holderDID: "did:ethr:0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266",
                          portalType: requestSector,
                          institutionName: requestInstitution || undefined,
                          status: 'pending',
                          timestamp: new Date().toISOString()
                        };
                        setCredentialRequests(prev => [req, ...prev]);
                        setRequestInstitution('');
                        alert(`Verification request sent to ${requestInstitution || requestSector} issuer!`);
                      }}>
                        Request
                      </button>
                    </div>
                    {issuedVCs.length === 0 ? (
                      <div style={{ textAlign: 'center', padding: '40px 16px', border: '1px dashed rgba(255,255,255,0.06)', borderRadius: 12, color: 'var(--text-primary)', fontSize: '0.88rem' }}>
                        No credentials. Issue one from the Credential Issuer tab.
                      </div>
                    ) : (
                      <>
                        <div style={{ fontSize: '0.75rem', fontWeight: 700, letterSpacing: 1, textTransform: 'uppercase', color: 'var(--text-primary)', marginBottom: 12 }}>
                          Select Credential
                        </div>
                        {issuedVCs.map(vc => {
                          const pType = vc.credentialSubject.portalType;
                          let title = vc.credentialSubject.institution;
                          if (!title) {
                            if (pType === 'edu') title = vc.credentialSubject.degree || 'Academic Degree';
                            else if (pType === 'med') title = 'Health Record';
                            else if (pType === 'finance' || pType === 'bank') title = 'Financial Passport';
                            else if (pType === 'gov') title = 'Government ID';
                            else title = 'Credential';
                          }
                          
                          return (
                            <div key={vc.id} onClick={() => { setUserVC(vc); setZkStatus('idle'); setZkProof(null); }}
                              style={{ padding: '14px 16px', borderRadius: 12, cursor: 'pointer', marginBottom: 8,
                                background: userVC?.id === vc.id ? 'rgba(255,106,0,0.07)' : 'rgba(255,255,255,0.02)',
                                border: `1px solid ${userVC?.id === vc.id ? 'var(--border-active)' : 'var(--border-subtle)'}`,
                                transition: 'all 0.3s ease' }}>
                              <div style={{ fontWeight: 600, fontSize: '0.9rem', color: userVC?.id === vc.id ? 'var(--text-primary)' : 'var(--text-secondary)' }}>{title}</div>
                              <div style={{ fontSize: '0.78rem', color: 'var(--text-primary)', marginTop: 3 }}>{vc.credentialSubject.name || 'Unknown Subject'}</div>
                            </div>
                          );
                        })}
                        {userVC && (
                          <div style={{ marginTop: 16, padding: '14px 16px', borderRadius: 12, background: 'var(--bg-card)', border: '1px solid var(--border-subtle)' }}>
                            <div style={{ fontSize: '0.72rem', fontWeight: 700, letterSpacing: 1, textTransform: 'uppercase', color: 'var(--text-primary)', marginBottom: 10 }}>Private Attributes</div>
                            
                            {/* Dynamically render all attributes in credentialSubject except reserved ones */}
                            {Object.entries(userVC.credentialSubject)
                              .filter(([k]) => !['id', 'portalType', 'type', 'attachmentCID'].includes(k))
                              .map(([k, v]) => (
                              <div key={k} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: 6 }}>
                                <span style={{ color: 'var(--text-secondary)', textTransform: 'capitalize' }}>{k.replace(/([A-Z])/g, ' $1').trim()}</span>
                                <span style={{ fontWeight: 600 }}>{String(v)}</span>
                              </div>
                            ))}

                            <div style={{ height: 1, background: 'var(--border-subtle)', margin: '8px 0' }} />
                            
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: 6 }}>
                              <span style={{ color: 'var(--text-secondary)' }}>Status Index</span>
                              <span style={{ fontWeight: 600 }}>{userVC.credentialStatus.statusListIndex}</span>
                            </div>
                            {userVC.expirationDate && (
                              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', color: new Date(userVC.expirationDate) < new Date() ? 'var(--accent-lava)' : 'inherit' }}>
                                <span style={{ color: 'var(--text-secondary)' }}>Expires</span>
                                <span style={{ fontWeight: 600 }}>{new Date(userVC.expirationDate).toLocaleDateString()}</span>
                              </div>
                            )}
                            {userVC.credentialSubject.attachmentCID && (
                              <div style={{ marginTop: 12 }}>
                                <button className="btn btn-secondary" style={{ width: '100%', padding: '6px' }} onClick={() => alert(`Simulating IPFS fetch for CID: ${userVC.credentialSubject.attachmentCID}`)}>
                                  <Activity size={14} style={{ marginRight: 6 }} /> View Attached File
                                </button>
                              </div>
                            )}
                          </div>
                        )}
                      </>
                    )}
                  </TiltCard>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                    <TiltCard className="p-card-lg">
                      <h3 style={{ fontSize: '1.05rem', fontWeight: 600, marginBottom: 20 }}>Proof Forge</h3>
                      <ProofForge status={zkStatus} hasVC={!!userVC} />
                    </TiltCard>

                    {userVC && (
                      <TiltCard className="p-card">
                        <h3 style={{ fontSize: '1.0rem', fontWeight: 600, marginBottom: 20 }}>Presentation Request</h3>
                        
                        {!networkPresentationRequest ? (
                           <div style={{ textAlign: 'center', padding: '20px 0' }}>
                             <ScanLine size={48} style={{ opacity: 0.3, margin: '0 auto 16px', color: 'var(--text-secondary)' }} />
                             <p style={{ color: 'var(--text-primary)', marginBottom: 20 }}>No active request found.</p>
                             <button className="btn btn-secondary" onClick={() => alert("Simulating camera scan... Waiting for Verifier to generate a QR code.")}>
                               <ScanLine size={16} style={{ marginRight: 8 }} /> Scan Verifier QR Code
                             </button>
                           </div>
                        ) : (
                          <div>
                            <div style={{ background: 'rgba(16, 185, 129, 0.1)', border: '1px solid var(--accent-emerald)', padding: 16, borderRadius: 8, marginBottom: 20 }}>
                              <div style={{ fontWeight: 600, color: 'var(--accent-emerald)', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 8 }}>
                                <CheckCircle size={16} /> Request Found
                              </div>
                              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                                {networkPresentationRequest.proofType === 0 && `Verifier requests Age Range Proof (Min Age: ${networkPresentationRequest.minAge})`}
                                {networkPresentationRequest.proofType === 1 && `Verifier requests Income Proof (Min Income: $${networkPresentationRequest.minIncome})`}
                                {networkPresentationRequest.proofType === 3 && `Verifier requests Credit Score Proof (Min Score: ${networkPresentationRequest.minCreditScore})`}
                              </div>
                            </div>
                            <button className="btn btn-primary" style={{ width: '100%' }} onClick={handleGenerateAndSendZKProof} disabled={zkStatus === 'proving' || (userVC?.expirationDate && new Date(userVC.expirationDate) < new Date()) || !!networkSubmittedProof}>
                              <ArrowRight size={14} /> Generate & Send ZK-SNARK Proof
                            </button>
                          </div>
                        )}
                      </TiltCard>
                    )}

                    {zkProof && (
                      <TiltCard className="p-card">
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14, color: 'var(--accent-gold)', fontSize: '0.85rem', fontWeight: 600 }}>
                          <Hexagon size={14} /> Groth16 Proof Output
                        </div>
                        <pre className="terminal" style={{ fontSize: '0.72rem', maxHeight: 200 }}>
                          {JSON.stringify(zkProof, null, 2)}
                        </pre>
                      </TiltCard>
                    )}
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'verifier' && (
              <div>
                <h1 className="page-title">Verifier Dashboard</h1>
                <p className="page-subtitle">
                  Generate Presentation Requests (QR Codes) and receive Zero-Knowledge proofs from Holders.
                </p>

                <div className="grid-equal">
                  <TiltCard className="p-card-lg">
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: 20 }}>Generate Presentation Request</h3>
                    <div style={{ marginBottom: 20 }}>
                      <label className="form-label">Requested Proof Type</label>
                      <select className="form-input" value={networkPresentationRequest?.proofType ?? (role === 'realestate' ? 1 : (role === 'bank' || role === 'finance' ? 3 : 0))} onChange={e => {
                        const type = Number(e.target.value);
                        setNetworkPresentationRequest({ proofType: type, timestamp: Date.now(), minAge: 18, minIncome: 50000, minCreditScore: 700 });
                      }}>
                        {role === 'retail' && <option value={0}>Age Range Verification (requires Gov ID)</option>}
                        {role === 'realestate' && <option value={1}>Income Verification (requires Bank ID)</option>}
                        {(role === 'bank' || role === 'finance') && <option value={3}>Credit Score Verification (requires Bank ID)</option>}
                        {/* If not a specific role, allow all for demo purposes */}
                        {!['retail', 'realestate', 'bank', 'finance'].includes(role || '') && (
                          <>
                            <option value={0}>Age Range Verification (requires Gov ID)</option>
                            <option value={1}>Income Verification (requires Bank ID)</option>
                            <option value={3}>Credit Score Verification (requires Bank ID)</option>
                          </>
                        )}
                      </select>
                    </div>

                    {!networkPresentationRequest && (
                      <button className="btn btn-primary" onClick={() => {
                        let defaultProof = 0;
                        if (role === 'realestate') defaultProof = 1;
                        if (role === 'bank' || role === 'finance') defaultProof = 3;
                        setNetworkPresentationRequest({ proofType: defaultProof, timestamp: Date.now(), minAge: 18, minIncome: 50000, minCreditScore: 700 });
                      }}>
                        <QrCode size={16} style={{ marginRight: 8 }} /> Create Request QR
                      </button>
                    )}

                    {networkPresentationRequest && (
                      <div style={{ background: 'var(--bg-secondary)', padding: 20, borderRadius: 12, border: '1px solid var(--border-subtle)', textAlign: 'center' }}>
                        <div style={{ background: '#fff', padding: 16, display: 'inline-block', borderRadius: 8, marginBottom: 16 }}>
                          <QRCodeSVG value={JSON.stringify(networkPresentationRequest)} size={200} />
                        </div>
                        <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: 12 }}>
                          Holder should scan this QR code or use the link below to configure their Proof Forge.
                        </div>
                        <button className="btn btn-secondary" onClick={() => {
                          navigator.clipboard.writeText(`sovereignvault://request?payload=${btoa(JSON.stringify(networkPresentationRequest))}`);
                          alert("Verification Link Copied to Clipboard!");
                        }}>
                          <Copy size={14} style={{ marginRight: 6 }} /> Copy Verification Link
                        </button>
                        <div style={{ marginTop: 16, display: 'flex', gap: 10, flexDirection: 'column' }}>
                          {networkPresentationRequest.proofType === 0 && <div><label className="form-label">Required Min Age</label><input type="number" className="form-input" value={networkPresentationRequest.minAge} onChange={e => setNetworkPresentationRequest({...networkPresentationRequest, minAge: Number(e.target.value)})} /></div>}
                          {networkPresentationRequest.proofType === 1 && <div><label className="form-label">Required Min Income</label><input type="number" className="form-input" value={networkPresentationRequest.minIncome} onChange={e => setNetworkPresentationRequest({...networkPresentationRequest, minIncome: Number(e.target.value)})} /></div>}
                          {networkPresentationRequest.proofType === 3 && <div><label className="form-label">Required Min Credit</label><input type="number" className="form-input" value={networkPresentationRequest.minCreditScore} onChange={e => setNetworkPresentationRequest({...networkPresentationRequest, minCreditScore: Number(e.target.value)})} /></div>}
                        </div>
                      </div>
                    )}
                  </TiltCard>

                  <TiltCard className="p-card-lg">
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: 20 }}>Incoming Proofs</h3>
                    {!networkSubmittedProof ? (
                      <div style={{ textAlign: 'center', padding: '40px 20px', color: 'var(--text-primary)' }}>
                        <Activity size={48} style={{ opacity: 0.5, margin: '0 auto 16px' }} />
                        <div>Waiting for Holder to submit proof over network...</div>
                      </div>
                    ) : (
                      <div>
                        <div style={{ background: 'rgba(16, 185, 129, 0.1)', border: '1px solid var(--accent-emerald)', padding: 16, borderRadius: 8, color: 'var(--accent-emerald)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 8, marginBottom: 16 }}>
                          <CheckCircle size={20} /> Proof Verified Successfully
                        </div>
                        <pre className="terminal" style={{ fontSize: '0.72rem', maxHeight: 300 }}>
                          {JSON.stringify(networkSubmittedProof, null, 2)}
                        </pre>
                      </div>
                    )}
                  </TiltCard>
                </div>
              </div>
            )}

          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
