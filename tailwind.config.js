/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './index.html',
    './privacy.html',
    './404.html',
    './audio/**/*.html',
    './books/**/*.html',
    './news/**/*.html',
    './words/**/*.html',
    './js/**/*.js',
    './scripts/**/*.py'
  ],
  theme: {
    extend: {
      colors: {
        nordic: {
          950: '#0a0d14',
          900: '#0f141c',
          800: '#171f2c',
          700: '#222d3d',
          600: '#334155',
          100: '#e2e8f0',
          50: '#f8fafc'
        },
        amber: {
          400: '#fbbf24',
          500: '#f59e0b',
          600: '#d97706'
        }
      },
      fontFamily: {
        cinzel: ['Cinzel', 'Georgia', 'serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        serif: ['Lora', 'Georgia', 'serif']
      }
    }
  },
  plugins: []
};
