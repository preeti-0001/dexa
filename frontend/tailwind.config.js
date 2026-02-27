/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Syne"', 'sans-serif'],
        body: ['"DM Sans"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      colors: {
        ink: {
          950: '#080C14',
          900: '#0D1421',
          800: '#131D2E',
          700: '#1A2640',
          600: '#243352',
        },
        glow: {
          cyan: '#00E5FF',
          blue: '#3B82F6',
          violet: '#8B5CF6',
          amber: '#F59E0B',
          green: '#10B981',
          red: '#EF4444',
        },
        surface: {
          DEFAULT: '#131D2E',
          raised: '#1A2640',
          overlay: '#1F2E45',
        }
      },
      boxShadow: {
        glow: '0 0 20px rgba(0, 229, 255, 0.15)',
        'glow-sm': '0 0 10px rgba(0, 229, 255, 0.1)',
        'glow-violet': '0 0 20px rgba(139, 92, 246, 0.2)',
        'glow-amber': '0 0 20px rgba(245, 158, 11, 0.2)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-up': 'fadeUp 0.4s ease forwards',
        'slide-in': 'slideIn 0.3s ease forwards',
      },
      keyframes: {
        fadeUp: { from: { opacity: 0, transform: 'translateY(12px)' }, to: { opacity: 1, transform: 'translateY(0)' } },
        slideIn: { from: { opacity: 0, transform: 'translateX(-10px)' }, to: { opacity: 1, transform: 'translateX(0)' } },
      }
    },
  },
  plugins: [],
}
