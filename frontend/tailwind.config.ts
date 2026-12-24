import type { Config } from "tailwindcss";
import animate from "tailwindcss-animate";
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    container: { center: true, padding: "1.5rem" },
    extend: {
      fontFamily: { sans: ["Inter", "sans-serif"] },
      fontSize: {
        xs: ["12px", "18px"],
        sm: ["14px", "20px"],
        base: ["16px", "24px"],
        lg: ["20px", "28px"],
        "2xl": ["28px", "36px"],
      },
      colors: {
        background: "var(--background)",
        card: "var(--card)",
        raised: "var(--raised)",
        border: "var(--border)",
        foreground: "var(--foreground)",
        muted: "var(--muted)",
        primary: { DEFAULT: "var(--primary)", foreground: "#FFFFFF" },
        link: "var(--link)",
        success: "var(--success)",
        warning: "var(--warning)",
        danger: "var(--danger)",
      },
      borderRadius: { xl: "12px", lg: "8px", md: "6px" },
      boxShadow: { soft: "0 2px 8px rgb(0 0 0 / .035)" },
      keyframes: {
        "dialog-in": {
          from: { opacity: "0", transform: "translate(-50%, -48%) scale(.98)" },
          to: { opacity: "1", transform: "translate(-50%, -50%) scale(1)" },
        },
      },
      animation: { "dialog-in": "dialog-in 180ms ease-out" },
    },
  },
  plugins: [animate],
} satisfies Config;
