import { useEffect, useRef } from 'react';
import c from './fx.module.css';

/* Plexus field: drifting mint nodes joined by faint lines, drawn toward the pointer. Homepage only. */
export default function Constellation() {
  const ref = useRef(null);
  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas && canvas.getContext ? canvas.getContext('2d') : null;
    if (!ctx) return undefined;
    const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    let w = 0, h = 0, pts = [], raf = 0;
    const mouse = { x: -9999, y: -9999 };
    const resize = () => {
      w = window.innerWidth; h = window.innerHeight;
      canvas.width = w * dpr; canvas.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const n = Math.round(Math.min(170, (w * h) / 6800));
      pts = Array.from({ length: n }, () => ({ x: Math.random() * w, y: Math.random() * h, vx: (Math.random() - 0.5) * 0.72, vy: (Math.random() - 0.5) * 0.72, r: Math.random() * 1.9 + 0.8, gold: Math.random() < 0.28 }));
    };
    const draw = () => {
      ctx.clearRect(0, 0, w, h);
      for (const p of pts) {
        if (!reduce) { p.x += p.vx; p.y += p.vy; }
        if (p.x < 0 || p.x > w) p.vx *= -1;
        if (p.y < 0 || p.y > h) p.vy *= -1;
        const dx = mouse.x - p.x, dy = mouse.y - p.y, d = Math.hypot(dx, dy);
        if (d < 220 && !reduce) { p.x += dx * 0.007; p.y += dy * 0.007; }
      }
      for (let i = 0; i < pts.length; i++) {
        const a = pts[i];
        for (let j = i + 1; j < pts.length; j++) {
          const b = pts[j], d = Math.hypot(a.x - b.x, a.y - b.y);
          if (d < 175) { const al = (1 - d / 175) * 0.58; ctx.strokeStyle = a.gold || b.gold ? `rgba(240, 196, 92, ${al})` : `rgba(110, 231, 183, ${al * 0.85})`; ctx.lineWidth = a.gold && b.gold ? 1.3 : 1; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }
        }
        const md = Math.hypot(a.x - mouse.x, a.y - mouse.y);
        if (md < 180) { ctx.strokeStyle = `rgba(245, 200, 90, ${(1 - md / 180) * 0.7})`; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(mouse.x, mouse.y); ctx.stroke(); }
        ctx.shadowBlur = a.gold ? 10 : 6; ctx.shadowColor = a.gold ? 'rgba(245, 200, 90, 0.9)' : 'rgba(110, 231, 183, 0.8)'; ctx.fillStyle = a.gold ? 'rgba(250, 214, 120, 0.95)' : 'rgba(191, 243, 220, 0.95)'; ctx.beginPath(); ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
      }
      if (!reduce) raf = requestAnimationFrame(draw);
    };
    const move = (e) => { mouse.x = e.clientX; mouse.y = e.clientY; };
    const leave = () => { mouse.x = -9999; mouse.y = -9999; };
    resize(); draw();
    window.addEventListener('resize', resize);
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerleave', leave);
    return () => { cancelAnimationFrame(raf); window.removeEventListener('resize', resize); window.removeEventListener('pointermove', move); window.removeEventListener('pointerleave', leave); };
  }, []);
  return <canvas ref={ref} className={c.canvas} aria-hidden="true" />;
}


/* Full background: gradient night, glows and the plexus field. Shared by homepage and auth pages. */
export function NightBackdrop() {
  return (<><Constellation /><div className={c.glowA} aria-hidden="true" /><div className={c.glowB} aria-hidden="true" /></>);
}
