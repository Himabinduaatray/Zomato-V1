import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#0B0D10",
        surface: {
          DEFAULT: "#111317",
          dim: "#111317",
          bright: "#37393d",
          "container-lowest": "#0c0e11",
          "container-low": "#1a1c1f",
          container: "#1e2023",
          "container-high": "#282a2d",
          "container-highest": "#333538",
          variant: "#333538",
        },
        stroke: "#2A303A",
        primary: {
          DEFAULT: "#ffb3b1",
          container: "#ff535a",
          soft: "#E23744",
          fixed: "#ffdad8",
        },
        secondary: {
          DEFAULT: "#ffb955",
          container: "#dc9100",
          amber: "#F5A623",
        },
        tertiary: {
          DEFAULT: "#71d7cf",
          container: "#32a099",
        },
        "on-surface": {
          DEFAULT: "#e2e2e6",
          variant: "#e4bebc",
        },
        "on-primary": {
          DEFAULT: "#680011",
          container: "#5b000e",
        },
        muted: "#6B7380",
        outline: {
          DEFAULT: "#ab8987",
          variant: "#5b403f",
        },
      },
      fontFamily: {
        display: ["var(--font-playfair)", "Georgia", "serif"],
        sans: ["var(--font-jakarta)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0 8px 24px -4px rgba(0, 0, 0, 0.5)",
        elevated: "0 16px 40px -8px rgba(0, 0, 0, 0.7)",
      },
      maxWidth: {
        content: "72rem",
      },
      keyframes: {
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        shimmer: "shimmer 1.6s ease-in-out infinite",
        "fade-up": "fade-up 0.45s ease-out both",
      },
    },
  },
  plugins: [],
};

export default config;
