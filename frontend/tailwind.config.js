/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                argus: {
                    neon: '#00ff41',     /* Matrix green */
                    dark: '#0a0a0c',     /* Deep void */
                    panel: '#111217',    /* Surface */
                    grid: '#1a1f24',     /* Grid lines */
                    alert: '#ff003c',    /* Cybersecurity red */
                }
            },
            fontFamily: {
                mono: ['"JetBrains Mono"', 'monospace'],
                sans: ['Inter', 'sans-serif'],
            },
        },
    },
    plugins: [],
}
