/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        tt: {
          red: '#ED1C24',
          blue: '#0066CC',
          dark: '#1A1A2E',
          light: '#F8F9FA'
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        arabic: ['Amiri', 'Tahoma', 'sans-serif']
      }
    },
  },
  plugins: [],
}