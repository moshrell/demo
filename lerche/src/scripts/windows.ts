// Startfenster «плавают»: всегда субботы в будущем (первое ≥ 4 недели от сегодня), восход считается по дате.
// Используется при сборке (HTML без JS) и в браузере (ui.ts пересчитывает от сегодняшнего дня, чтобы демо не устаревало).
const LAT = 52.4, LON = 9.7;           // стартовая площадка: Нижняя Саксония
const GAPS = [0, 3, 4, 3, 5];          // недели между окнами
const rad = Math.PI / 180;

// последнее воскресенье месяца (UTC), для летнего времени ЕС
const lastSunday = (y: number, m: number) => { const d = new Date(Date.UTC(y, m + 1, 0)); return d.getUTCDate() - d.getUTCDay(); };
function berlinOffset(d: Date) {
  const y = d.getUTCFullYear(), m = d.getUTCMonth(), day = d.getUTCDate();
  if (m < 2 || m > 9) return 1;
  if (m > 2 && m < 9) return 2;
  return m === 2 ? (day >= lastSunday(y, 2) ? 2 : 1) : (day < lastSunday(y, 9) ? 2 : 1);
}

// восход (местное время, HH:MM), упрощённая формула NOAA, точность ±3 мин
export function sunrise(d: Date) {
  const n = Math.round((d.getTime() - Date.UTC(d.getUTCFullYear(), 0, 0)) / 864e5);
  const g = 2 * Math.PI / 365 * (n - 1);
  const eot = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const ha = Math.acos(Math.cos(90.833 * rad) / (Math.cos(LAT * rad) * Math.cos(decl)) - Math.tan(LAT * rad) * Math.tan(decl)) / rad;
  const min = Math.round(720 - 4 * (LON + ha) - eot + berlinOffset(d) * 60);
  return `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;
}

export function windowDates(today: Date, count: number) {
  const t = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate() + 28));
  t.setUTCDate(t.getUTCDate() + ((6 - t.getUTCDay() + 7) % 7)); // nächster Samstag
  let week = 0;
  return Array.from({ length: count }, (_, i) => {
    week += GAPS[i] ?? 4;
    const d = new Date(t.getTime() + week * 7 * 864e5);
    return { date: d.toISOString().slice(0, 10), sunrise: sunrise(d) };
  });
}
