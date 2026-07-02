import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        cream: "#f6ecd6",
        parchment: "#efe2c4",
        ink: "#3a2c1e",
        cocoa: "#5c4632",
        ochre: "#d9a441",
        terracotta: "#c56b46",
        moss: "#6f8f5a",
        dusk: "#20243f",
        night: "#141830",
      },
      fontFamily: {
        display: ["var(--font-display)", "Georgia", "serif"],
        body: ["var(--font-body)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        cozy: "0 8px 30px rgba(58,44,30,0.18)",
        glow: "0 0 24px rgba(217,164,65,0.55)",
      },
      keyframes: {
        floaty: {
          "0%,100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-6px)" },
        },
      },
      animation: {
        floaty: "floaty 4s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
export default config;
