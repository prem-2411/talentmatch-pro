/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        sans: ['"Instrument Sans"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      colors: {
        ink: { DEFAULT: '#10242B', soft: '#3C5159', mute: '#6B7F86' },
        mist: { DEFAULT: '#EDF1F3', deep: '#DDE5E9', line: '#CFD9DE' },
        pine: { DEFAULT: '#0E5C63', dark: '#0A4147', light: '#D7EBEC' },
        amber: { DEFAULT: '#E3A02E', light: '#FBEFD3' },
        stage: { applied: '#6F8089', shortlisted: '#2F6FBF', interview: '#7A4FB5', selected: '#2E8B57', rejected: '#C4524A' },
        comp: { skills: '#0E5C63', experience: '#2F6FBF', education: '#7A4FB5', certifications: '#E3A02E', location: '#C4524A' },
      },
      boxShadow: { card: '0 1px 2px rgba(16,36,43,.06), 0 4px 14px rgba(16,36,43,.05)' },
    },
  },
  plugins: [],
}
