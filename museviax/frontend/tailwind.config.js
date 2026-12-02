/** Museviax design tokens: obsidian + silver, Syne for display, Hanken Grotesk for text. */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['Syne', 'Hanken Grotesk', 'system-ui', 'sans-serif'],
        sans: ['"Hanken Grotesk"', 'system-ui', 'sans-serif'],
      },
      colors: {
        obsidian: '#08080a', graphite: '#121215', steel: '#24262b', ash: '#8b909a',
        silver: '#c7ccd4', bone: '#f4f4f2',
      },
      keyframes: {
        scan: { '0%': { top: '4%' }, '50%': { top: '94%' }, '100%': { top: '4%' } },
        rise: { from: { opacity: 0, transform: 'translateY(14px)' }, to: { opacity: 1, transform: 'none' } },
        sheen: { '0%': { backgroundPosition: '200% 0' }, '100%': { backgroundPosition: '-200% 0' } },
        spin_slow: { to: { transform: 'rotate(360deg)' } },
      },
      animation: {
        scan: 'scan 3.2s ease-in-out infinite',
        rise: 'rise .6s cubic-bezier(.2,.7,.2,1) both',
        sheen: 'sheen 6s linear infinite',
        spin_slow: 'spin_slow 40s linear infinite',
      },
    },
  },
  plugins: [],
}
