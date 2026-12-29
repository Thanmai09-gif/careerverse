/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        canvas: "#07080a",
        surface: {
          1: "#0d0e11",
          2: "#121318",
          3: "#181a21",
        },
        ray: {
          red: "#ff6363",
          crimson: "#ff3e6c",
          glow: "rgba(255, 99, 99, 0.22)",
        },
        brand: {
          50: "rgba(255, 99, 99, 0.12)",
          100: "rgba(255, 99, 99, 0.20)",
          200: "rgba(255, 99, 99, 0.35)",
          300: "#ff9b9b",
          400: "#ff7e7e",
          500: "#ff6363",
          600: "#f05050",
          700: "#ff7b7b",
          800: "#ffd0d0",
          900: "#fff1f1",
        },
      },
      boxShadow: {
        "rc-window":
          "0 30px 80px -20px rgba(0,0,0,0.85), 0 0 0 1px rgba(255,255,255,0.08), inset 0 1px 0 rgba(255,255,255,0.10)",
        "rc-card":
          "0 12px 32px -12px rgba(0,0,0,0.7), inset 0 1px 0 rgba(255,255,255,0.07)",
        "rc-glow": "0 0 28px -4px rgba(255, 99, 99, 0.45)",
      },
      animation: {
        "float-slow": "floatSlow 7s ease-in-out infinite",
        "beam-pulse": "beamPulse 9s ease-in-out infinite",
        "fade-up": "fadeUp 0.5s ease-out both",
      },
      keyframes: {
        floatSlow: {
          "0%, 100%": { transform: "perspective(1200px) rotateX(6deg) rotateY(-4deg) translateY(0px)" },
          "50%": { transform: "perspective(1200px) rotateX(4deg) rotateY(-2deg) translateY(-8px)" },
        },
        beamPulse: {
          "0%, 100%": { opacity: "0.72" },
          "50%": { opacity: "0.95" },
        },
        fadeUp: {
          "0%": { opacity: "0", transform: "translateY(14px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
    },
  },
  plugins: [],
};
