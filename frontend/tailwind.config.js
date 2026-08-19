/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        base: "#0b0e14",
        panel: "#141922",
        "panel-2": "#1a2029",
        line: "#232a36",
        "line-soft": "#1c232e",
        ink: "#e6ebf2",
        muted: "#8b95a7",
        faint: "#5b6577",
        pass: "#38e0c8",
        retry: "#f5a623",
        fail: "#e5624d",
      },
      fontFamily: {
        sans: ["ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};
