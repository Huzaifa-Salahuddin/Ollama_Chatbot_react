/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#1C1B1A',
        paper: '#FAFAF9',
        panel: '#F1EFE9',
        hairline: '#E3DFD6',
        muted: '#6B6862',
        accent: '#2D5C4E',
        accentSoft: '#E6EEE9',
        accentDeep: '#1F4438',
        sidebar: '#171615',
        sidebarSoft: '#252320',
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        soft: '0 1px 2px rgba(28, 27, 26, 0.06)',
      },
    },
  },
  plugins: [],
}
