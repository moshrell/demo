// Fotos nur zeigen, wenn Stepan die Datei aus PROMPTS.txt schon in public/img/ gelegt hat (Prüfung beim Build).
import fs from 'node:fs';
import path from 'node:path';
export const hatBild = (datei: string) => fs.existsSync(path.join(process.cwd(), 'public/img', datei));
