/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "#FFF8EF",
        surface: "#FFFDF9",
        primary: {
          DEFAULT: "#F57C2A",
          light: "#FFE7D3",
        },
        blue: "#2E64E5",
        pink: "#F09BCB",
        green: "#42A85F",
        yellow: "#FFD34D",
        success: "#42A85F",
        warning: "#F3B13D",
        "text-primary": "#292625",
        "text-secondary": "#6F6761",
      },
      borderRadius: {
        card: "8px",
        xl: "8px",
        "2xl": "10px",
      },
      fontFamily: {
        sans: [
          "ui-rounded",
          "Nunito",
          "Inter",
          "system-ui",
          "-apple-system",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};
