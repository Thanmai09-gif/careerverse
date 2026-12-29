import { useState } from "react";
import type { MouseEvent, ReactNode } from "react";

interface TiltCardProps {
  children: ReactNode;
  className?: string;
  maxTilt?: number;
}

/**
 * Lightweight 60fps 3D perspective card inspired by Raycast's machined glass tiles.
 * Tracks pointer position to apply subtle rotateX/rotateY and a specular light glint.
 */
export function TiltCard({ children, className = "", maxTilt = 5 }: TiltCardProps) {
  const [style, setStyle] = useState<{ transform: string; glowX: number; glowY: number; active: boolean }>({
    transform: "perspective(1000px) rotateX(0deg) rotateY(0deg) translateZ(0px)",
    glowX: 50,
    glowY: 50,
    active: false,
  });

  const handleMove = (e: MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const px = (e.clientX - rect.left) / rect.width;
    const py = (e.clientY - rect.top) / rect.height;
    const rotY = (px - 0.5) * 2 * maxTilt;
    const rotX = (0.5 - py) * 2 * maxTilt;
    setStyle({
      transform: `perspective(1000px) rotateX(${rotX.toFixed(2)}deg) rotateY(${rotY.toFixed(2)}deg) translateZ(6px)`,
      glowX: px * 100,
      glowY: py * 100,
      active: true,
    });
  };

  const handleLeave = () => {
    setStyle({
      transform: "perspective(1000px) rotateX(0deg) rotateY(0deg) translateZ(0px)",
      glowX: 50,
      glowY: 50,
      active: false,
    });
  };

  return (
    <div
      onMouseMove={handleMove}
      onMouseLeave={handleLeave}
      style={{
        transform: style.transform,
        transition: style.active ? "transform 90ms ease-out" : "transform 360ms cubic-bezier(.22,1,.36,1)",
        transformStyle: "preserve-3d",
      }}
      className={`rc-card relative overflow-hidden rounded-xl ${className}`}
    >
      {/* Dynamic cursor-tracking specular glass sheen */}
      <div
        aria-hidden
        style={{
          opacity: style.active ? 1 : 0,
          background: `radial-gradient(280px circle at ${style.glowX}% ${style.glowY}%, rgba(255, 99, 99, 0.14), rgba(255,255,255,0.04) 40%, transparent 72%)`,
        }}
        className="pointer-events-none absolute inset-0 transition-opacity duration-200"
      />
      <div className="relative z-10">{children}</div>
    </div>
  );
}
