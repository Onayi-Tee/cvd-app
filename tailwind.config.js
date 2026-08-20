/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Medical Spring Palette
        'medical': {
          'light': '#f0fdf4',      // Very light green
          'mint': '#a7f3d0',        // Spring mint
          'emerald': '#10b981',     // Healing green
          'forest': '#059669',      // Deep medical green
          'clinical': '#3b82f6',    // Trust blue
          'navy': '#1e3a8a',        // Professional navy
          'accent': '#f97316',      // Warm orange for alerts
          'success': '#16a34a',     // Success green
          'warning': '#ea580c',     // Warning orange
          'danger': '#dc2626',      // Critical red
          'neutral': '#f3f4f6',     // Light gray background
          'text': '#1f2937',        // Dark text
        },
      },
    },
  },
  plugins: [],
}
