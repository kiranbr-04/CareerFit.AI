/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          blue: "#2563eb",
          violet: "#7c3aed",
          indigo: "#4f46e5",
        },
      },
      boxShadow: {
        glass: "0 12px 40px -10px rgba(37, 99, 235, 0.16), 0 4px 16px rgba(15, 23, 42, 0.05)",
      },
    },
  },
  plugins: [],
};
