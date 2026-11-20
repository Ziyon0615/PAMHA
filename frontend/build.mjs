import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const projectDirectory = path.dirname(fileURLToPath(import.meta.url));
const outputDirectory = path.join(projectDirectory, 'dist');
const rawBackendUrl = (process.env.BACKEND_API_URL || '').trim();

if (process.env.VERCEL && !rawBackendUrl) {
    throw new Error('BACKEND_API_URL must be set to the Render service URL in Vercel');
}

const apiBaseUrl = rawBackendUrl
    ? `${rawBackendUrl.replace(/\/+$/, '').replace(/\/api$/, '')}/api`
    : '/api';

await rm(outputDirectory, { recursive: true, force: true });
await mkdir(path.join(outputDirectory, 'static'), { recursive: true });
await cp(path.join(projectDirectory, 'css'), path.join(outputDirectory, 'static', 'css'), { recursive: true });
await cp(path.join(projectDirectory, 'js'), path.join(outputDirectory, 'static', 'js'), { recursive: true });

const sourceHtml = await readFile(path.join(projectDirectory, 'public', 'index.html'), 'utf8');
await writeFile(path.join(outputDirectory, 'index.html'), sourceHtml, 'utf8');
await writeFile(
    path.join(outputDirectory, 'static', 'js', 'config.js'),
    `window.MENTAL_HEALTH_API_URL = ${JSON.stringify(apiBaseUrl)};\n`,
    'utf8',
);

console.log(`Built PAMHA frontend with API target ${apiBaseUrl}`);
