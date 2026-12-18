// GitHub Pages has no SPA fallback: serving index.html as 404.html makes deep links (/ott/title/...) load the app
import { copyFileSync, writeFileSync } from 'node:fs'
const out = process.argv[2] ?? 'dist'
copyFileSync(`${out}/index.html`, `${out}/404.html`)
writeFileSync(`${out}/.nojekyll`, '')
console.log(`pages: ${out}/404.html and .nojekyll written`)
