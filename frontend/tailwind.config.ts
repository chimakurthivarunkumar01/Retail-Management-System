import type { Config } from 'tailwindcss';

const config: Config = {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Figtree', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      colors: {
        night: {
          DEFAULT: '#171721',
          panel: '#1E1E2A',
          elevated: '#272735',
        },
        mist: {
          text: '#EDEDF3',
        },
        periwinkle: {
          DEFAULT: '#5266EB',
          hover: '#4355D6',
        },
        paper: {
          DEFAULT: '#FCFCFA',
        },
      },
      borderRadius: {
        pill: '32px',
        card: '16px',
      },
      keyframes: {
        heroFadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        mistDrift: {
          '0%, 100%': { transform: 'translate3d(0, 0, 0) scale(1.02)' },
          '50%': { transform: 'translate3d(-1.2%, -0.4%, 0) scale(1.04)' },
        },
      },
      animation: {
        'hero-fade': 'heroFadeIn 1s ease-out 0.25s both',
        'mist-drift': 'mistDrift 22s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};

export default config;
