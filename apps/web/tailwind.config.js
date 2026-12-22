/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "var(--nova-bg)",
        surface: "var(--nova-surface)",
        subtle: "var(--nova-subtle)",
        ink: "var(--nova-ink)",
        muted: "var(--nova-muted)",
        line: "var(--nova-border)",
        accent: "var(--nova-accent)",
      },
    },
  },
  plugins: [],
};
