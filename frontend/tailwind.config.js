/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50:  '#f0f4ff',
          100: '#e0eaff',
          200: '#c7d7fe',
          300: '#a4bafd',
          400: '#7e95fa',
          500: '#6271f5',
          600: '#5058e8',
          700: '#4245cd',
          800: '#3639a5',
          900: '#313583',
          950: '#1e1f4f',
        },
      },
    },
  },
  plugins: [],
}
