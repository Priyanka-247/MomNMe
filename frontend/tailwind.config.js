/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#f7fbfb",
        surface: "#ffffff",
        ink: "#0f2c33",
        primary: "#00a8b5",
        accent: "#ff7f50",
        turquoise: "#99E1D9",
        border: "#e4eeee",
        muted: "#6b8185",
        success: "#16a34a",
        warning: "#f59e0b",
        danger: "#dc2626",
      },
      fontFamily: {
        sans: ["'Inter'", "'Noto Sans Tamil'", "system-ui", "sans-serif"],
      },
      boxShadow: {
        soft: "0 4px 20px -2px rgba(15, 44, 51, 0.06), 0 1px 4px rgba(15, 44, 51, 0.04)",
      },
    },
  },
  plugins: [],
};
