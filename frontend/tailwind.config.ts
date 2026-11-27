import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./hooks/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#060a14",
          900: "#0a0f1e",
          800: "#0f172a",
          700: "#172136",
        },
        electric: {
          500: "#2563EB",
          400: "#3B82F6",
        },
        cyan: {
          500: "#06B6D4",
          400: "#22D3EE",
        },
        violet: {
          500: "#7C3AED",
          400: "#8B5CF6",
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
