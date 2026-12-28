/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        soc: {
          void: '#040812',
          bg: '#060B17',
          base: '#081020',
          panel: '#0B1325',
          card: '#0E182D',
          elevated: '#13213B',
          border: '#1A2942',
          'border-bright': '#284066',
          cyan: '#22D3EE',
          blue: '#3B82F6',
          green: '#22C55E',
          orange: '#F59E0B',
          red: '#EF4444',
        },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      },
      boxShadow: {
        'glow-cyan': '0 0 24px rgba(34, 211, 238, 0.14)',
        'glow-blue': '0 0 24px rgba(59, 130, 246, 0.14)',
        'glow-red': '0 0 24px rgba(239, 68, 68, 0.18)',
        'glow-orange': '0 0 20px rgba(245, 158, 11, 0.15)',
        'glow-green': '0 0 20px rgba(34, 197, 94, 0.14)',
        'panel-inset': 'inset 0 1px 0 rgba(148, 163, 184, 0.06)',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideIn: {
          '0%': { opacity: '0', transform: 'translateX(16px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
        radarSweep: {
          '0%': { transform: 'rotate(0deg)' },
          '100%': { transform: 'rotate(360deg)' },
        },
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out both',
        'slide-in': 'slideIn 0.24s ease-out both',
        'radar-sweep': 'radarSweep 6s linear infinite',
      },
    },
  },
  plugins: [],
};
