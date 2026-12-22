// Dach per Adresse: Photon/Nominatim (OSM) → LGLN ALKIS Gebäude (WFS) + DOP20-Luftbild (WMS), EPSG:25832.
// Kopie aus richtfest/src/scripts/geo.ts (Modul _briefs/_module/grundstueck-adresse.txt), ohne Flurstücke.
// Wiederverwendbar (siehe _briefs/_module/grundstueck-adresse.txt). Keine Daten werden gespeichert.
import proj4 from 'proj4';

import type { Pt } from './geom';
export type { Pt } from './geom';
export * from './geom';
export interface Place { label: string; lat: number; lon: number; ohneNr?: boolean; }

proj4.defs('EPSG:25832', '+proj=utm +zone=32 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs');
const toUtm = (lon: number, lat: number) => proj4('EPSG:4326', 'EPSG:25832', [lon, lat]) as [number, number];

const WFS = 'https://opendata.lgln.niedersachsen.de/doorman/noauth/alkis_wfs_einfach';
const PHOTON = 'https://photon.komoot.io/api/';
const NDS_BBOX = '6.6,51.29,11.6,53.9';

const NOMI = 'https://nominatim.openstreetmap.org/search';
const dedupe = (l: Place[]) => { const seen = new Set<string>(); return l.filter((p) => (seen.has(p.label) ? false : (seen.add(p.label), true))); };
const mkLabel = (street: string, zip?: string, city?: string) => [street, [zip, city].filter(Boolean).join(' ')].filter(Boolean).join(', ');

async function photon(q: string, signal: AbortSignal): Promise<Place[]> {
  const u = `${PHOTON}?q=${encodeURIComponent(q)}&limit=6&lang=de&bbox=${NDS_BBOX}`;
  const r = await fetch(u, { signal });
  if (!r.ok) throw new Error('geocode');
  const j = await r.json();
  return dedupe((j.features || [])
    .filter((f: any) => f.properties?.state === 'Niedersachsen')
    .map((f: any) => {
      const p = f.properties;
      return { label: mkLabel([p.street || p.name, p.housenumber].filter(Boolean).join(' '), p.postcode, p.city || p.district), lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] };
    }));
}

// Ausweichdienst, falls Photon (öffentlicher Server) nicht antwortet. Nur bei Knopfdruck, ein Aufruf pro Suche.
async function nominatim(q: string, signal: AbortSignal): Promise<Place[]> {
  const u = `${NOMI}?q=${encodeURIComponent(q)}&format=jsonv2&addressdetails=1&limit=6&countrycodes=de&accept-language=de&viewbox=6.6,53.9,11.6,51.29&bounded=1`;
  const r = await fetch(u, { signal });
  if (!r.ok) throw new Error('geocode2');
  const j = await r.json();
  return dedupe((j || [])
    .filter((x: any) => x.address?.state === 'Niedersachsen')
    .map((x: any) => {
      const a = x.address;
      return { label: mkLabel([a.road || a.pedestrian || x.name, a.house_number].filter(Boolean).join(' '), a.postcode, a.city || a.town || a.village || a.municipality), lon: Number(x.lon), lat: Number(x.lat) };
    }));
}

/** Adresse → Orte. Photon zuerst (6 s), danach Nominatim. Abbruch durch den Nutzer wird weitergereicht. */
export async function geocode(q: string, signal?: AbortSignal): Promise<Place[]> {
  const run = async (fn: (q: string, s: AbortSignal) => Promise<Place[]>, ms: number) => {
    const c = new AbortController();
    const onAbort = () => c.abort();
    signal?.addEventListener('abort', onAbort);
    const t = setTimeout(() => c.abort(), ms);
    try { return await fn(q, c.signal); } finally { clearTimeout(t); signal?.removeEventListener('abort', onAbort); }
  };
  try {
    return await run(photon, 6000);
  } catch (e) {
    if (signal?.aborted) throw e;
    return await run(nominatim, 8000);
  }
}

async function wfs(type: string, lat: number, lon: number, r: number, signal?: AbortSignal) {
  const dLat = r / 111320, dLon = r / (111320 * Math.cos((lat * Math.PI) / 180));
  const bbox = `${lat - dLat},${lon - dLon},${lat + dLat},${lon + dLon},urn:ogc:def:crs:EPSG::4326`;
  const u = `${WFS}?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=${type}&COUNT=80&BBOX=${encodeURIComponent(bbox)}`;
  const res = await fetch(u, { signal });
  if (!res.ok) throw new Error('wfs');
  const xml = new DOMParser().parseFromString(await res.text(), 'application/xml');
  if (xml.getElementsByTagName('parsererror').length) throw new Error('wfs-parse');
  return [...xml.getElementsByTagNameNS('*', 'member')].map((m) => m.firstElementChild as Element).filter(Boolean);
}
const txt = (el: Element, name: string) => el.getElementsByTagNameNS('*', name)[0]?.textContent?.trim() || '';
const ringOf = (el: Element, ox: number, oy: number): Pt[] => {
  const pos = el.getElementsByTagNameNS('*', 'exterior')[0]?.getElementsByTagNameNS('*', 'posList')[0]?.textContent;
  if (!pos) return [];
  const n = pos.trim().split(/\s+/).map(Number);
  const ring: Pt[] = [];
  for (let i = 0; i + 1 < n.length; i += 2) ring.push([n[i] - ox, oy - n[i + 1]]);
  if (ring.length > 2) { const a = ring[0], b = ring[ring.length - 1]; if (a[0] === b[0] && a[1] === b[1]) ring.pop(); }
  return ring;
};

export type Haus = { ring: Pt[]; dach: Facette[] | null };
/** Gebäude um die Adresse. `dach` = Dachseiten aus dem amtlichen 3D-Modell (null = nicht im Datenbestand). */
export async function loadBuildings(place: Place, base: string, signal?: AbortSignal): Promise<Haus[]> {
  const [ox, oy] = toUtm(place.lon, place.lat);
  const feats = await wfs('ave:GebaeudeBauwerk', place.lat, place.lon, 60, signal);
  const l = feats.map((f) => ({ ring: ringOf(f, ox, oy), id: txt(f, 'oid').slice(8, 16) /* DENIAL43 + 8 Zeichen, danach nur Objektart */ })).filter((r) => r.ring.length >= 3);
  // Kacheln (1 km²) rund um die Adresse: meist eine, an der Kante bis zu vier
  const ks = new Set<string>();
  for (const dx of [-60, 60]) for (const dy of [-60, 60]) ks.add(`${Math.floor((ox + dx) / 1000)}_${Math.floor((oy + dy) / 1000)}`);
  const da = (await Promise.all([...ks].filter((k) => KACHELN.has(k)).map((k) => kachel(base, k, signal)))).filter((x) => x !== null);
  return l.map(({ ring, id }) => {
    for (const { k, d } of da) if (id in d) { const [kx, ky] = k.split('_').map(Number); return { ring, dach: facetten(d[id], kx, ky, ox, oy) }; }
    return { ring, dach: null };
  });
}

// Dachseiten: LGLN LoD2 (CC BY 4.0), mit tools/lod2dach.py auf Neigung, Richtung und Umriss verkleinert, gzip, liegt auf unserem Server.
import liste from '../data/dach-kacheln.json';
import { facetten, type Facette } from './dach-rechner';
const KACHELN = new Set<string>(liste);
async function kachel(base: string, k: string, signal?: AbortSignal) {
  try {
    const r = await fetch(`${base}dach/${k}.dach`, { signal });
    if (!r.ok || !r.body) throw new Error(`dach ${r.status}`);
    const d = await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json() as Record<string, number[][]>;
    return { k, d };
  } catch (e) { if (signal?.aborted) throw e; console.error('[geo] Dachdaten', k, e); return null; }
}


const DOP = 'https://opendata.lgln.niedersachsen.de/doorman/noauth/dop_wms';
/** Luftbild DOP20 um den Punkt, Kante 2·r Meter, px Pixel. Lokale Koordinaten wie ringOf: x Ost, y Süd, Ursprung = Punkt. */
export function dopUrl(place: Place, r: number, px: number) {
  const [ox, oy] = toUtm(place.lon, place.lat);
  const bbox = [ox - r, oy - r, ox + r, oy + r].map((v) => v.toFixed(1)).join(',');
  return `${DOP}?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ni_dop20&STYLES=&CRS=EPSG:25832&BBOX=${bbox}&WIDTH=${px}&HEIGHT=${px}&FORMAT=image/jpeg`;
}
