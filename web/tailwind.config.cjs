/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        pixel: ['"Silkscreen"', '"Press Start 2P"', '"ZCOOL QingKe HuangYou"', '"Microsoft YaHei UI"', 'monospace'],
        serif: ['"Noto Serif SC"', '"Source Han Serif SC"', '"Songti SC"', 'Georgia', 'serif'],
        sans: ['"HarmonyOS Sans SC"', '"Microsoft YaHei UI"', '"PingFang SC"', 'system-ui', 'sans-serif']
      }
    }
  },
  plugins: []
};
