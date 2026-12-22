/* Himmel, Wolkenmeer und Erde für den Film «Aufstieg» (lerche). Echte Volumenwolken und Streuung der Atmosphäre, Einheit km.
   gcc -O3 -march=native -ffast-math -fopenmp himmel.c -o himmel -lm
   ./himmel aus.raw w=360 h=640 alt=5 yaw=0 pitch=-4 roll=0 fov=60 sun=3 saz=20 [pano=1] [ss=2] [cx= cz= Lage] [t= Wolkendrift] [cov=.62] [shx= shy=]
   Ausgabe: float32 RGB linear, Zeile 0 oben. fov = senkrecht in Grad. yaw 0 = +z, Sonne saz relativ zur Welt. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef struct { float x, y, z; } V;
#define F static inline
F V v(float a, float b, float c) { V r = {a, b, c}; return r; }
F V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
F V mul(V a, float s) { return v(a.x * s, a.y * s, a.z * s); }
F V mm(V a, V b) { return v(a.x * b.x, a.y * b.y, a.z * b.z); }
F float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
F V nrm(V a) { return mul(a, 1 / sqrtf(dot(a, a))); }
F V ex(V a) { return v(expf(-a.x), expf(-a.y), expf(-a.z)); }
F float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
F float ss_(float a, float b, float x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
F float mix(float a, float b, float t) { return a + (b - a) * t; }
#define PI 3.14159265f
static float RP = 2200, RA;                       /* Planetenradius kleiner als echt: Krümmung wird im Hochformat sichtbar */
static const V BR = {5.802e-3f, 13.558e-3f, 33.1e-3f}, OZ = {0.650e-3f, 1.881e-3f, 0.085e-3f};
static const float BM = 3.996e-3f, BME = 4.44e-3f, HR = 8, HM = 1.2f;
static float CB = 1.7f, CT = 3.6f, COV = .62f, DRX, DRZ, MIE = 1.0f;
static float CIR = .42f, GROSS = .35f; static V SUN; static float ESUN = 20;
F V extk(float h) { float r = expf(-h / HR), m = expf(-h / HM) * MIE, o = fmaxf(0, 1 - fabsf(h - 25) / 15); return v(BR.x * r + BME * m + OZ.x * o, BR.y * r + BME * m + OZ.y * o, BR.z * r + BME * m + OZ.z * o); }
F int sph(V o, V d, float r, float *a, float *b) { float B = dot(o, d), C = dot(o, o) - r * r, D = B * B - C; if (D < 0) return 0; D = sqrtf(D); *a = -B - D; *b = -B + D; return 1; }
/* ---- Tabellen: Durchlässigkeit zur Sonne, Mehrfachstreuung ---- */
#define TW 256
#define TH 64
static V TL[TH][TW], MS[32][32];
static V trans_ray(V o, V d) { float a, b; if (sph(o, d, RP, &a, &b) && a > 0) return v(0, 0, 0); if (!sph(o, d, RA, &a, &b)) return v(1, 1, 1); V s = v(0, 0, 0); int n = 60; float st = b / n; for (int i = 0; i < n; i++) { V p = add(o, mul(d, (i + .5f) * st)); s = add(s, mul(extk(sqrtf(dot(p, p)) - RP), st)); } return ex(s); }
F V tl(float h, float mu) { float y = sqrtf(cl(h / (RA - RP), 0, 1)) * (TH - 1), hor = -sqrtf(fmaxf(0, 1 - (RP / (RP + fmaxf(h, 0))) * (RP / (RP + fmaxf(h, 0))))), u = cl((mu - hor + .02f) / (1.02f - hor), 0, 1), x = sqrtf(u) * (TW - 1); int i = x, j = y; if (i > TW - 2) i = TW - 2; if (j > TH - 2) j = TH - 2; float fx = x - i, fy = y - j; return add(mul(add(mul(TL[j][i], 1 - fx), mul(TL[j][i + 1], fx)), 1 - fy), mul(add(mul(TL[j + 1][i], 1 - fx), mul(TL[j + 1][i + 1], fx)), fy)); }
static void tables(void) {
#pragma omp parallel for schedule(dynamic)
  for (int j = 0; j < TH; j++) for (int i = 0; i < TW; i++) { float q = (float)j / (TH - 1), h = q * q * (RA - RP), r = RP + h, hor = -sqrtf(fmaxf(0, 1 - (RP / r) * (RP / r))), u = (float)i / (TW - 1); u *= u; float mu = cl(hor - .02f + u * (1.02f - hor), -1, 1);
    /* weicher Sonnenrand: unter dem Horizont noch halb sichtbar */
    V o = v(0, r + 1e-4f, 0), s = v(0, 0, 0); for (int k = -2; k <= 2; k++) { float m = cl(mu + k * .0035f, -1, 1); s = add(s, trans_ray(o, v(sqrtf(1 - m * m), m, 0))); } TL[j][i] = mul(s, .2f); }
#pragma omp parallel for schedule(dynamic)
  for (int j = 0; j < 32; j++) for (int i = 0; i < 32; i++) { float h = (float)j / 31 * (RA - RP) * .98f + .005f, mu = (float)i / 31 * 2 - 1; V o = v(0, RP + h, 0), s = v(sqrtf(1 - mu * mu), mu, 0), L = v(0, 0, 0), f = v(0, 0, 0); int N = 64;
    for (int k = 0; k < N; k++) { float ct = 1 - 2 * (k + .5f) / N, ph = k * 2.39996f, st = sqrtf(1 - ct * ct); V d = v(st * cosf(ph), ct, st * sinf(ph)); float a, b, e; sph(o, d, RA, &a, &e); int hit = sph(o, d, RP, &a, &b) && a > 0; if (hit) e = a; V T = v(1, 1, 1); int n = 20; float dt = e / n;
      for (int q = 0; q < n; q++) { V p = add(o, mul(d, (q + .5f) * dt)); float r = sqrtf(dot(p, p)), hh = r - RP; V E = extk(hh), sc = add(mul(BR, expf(-hh / HR)), mul(v(1, 1, 1), BM * MIE * expf(-hh / HM))), t = ex(mul(E, dt)); V w = v((1 - t.x) / E.x, (1 - t.y) / E.y, (1 - t.z) / E.z); V S = mm(mm(sc, T), w); L = add(L, mul(mm(S, tl(hh, dot(p, s) / r)), 1 / (4 * PI))); f = add(f, S); T = mm(T, t); }
      if (hit) { V p = add(o, mul(d, e)); float c = dot(nrm(p), s); if (c > 0) L = add(L, mul(mm(T, tl(0, c)), .25f * c / PI)); } }
    L = mul(L, 1.f / N); f = mul(f, 1.f / N); MS[j][i] = v(L.x / (1 - f.x * .9f), L.y / (1 - f.y * .9f), L.z / (1 - f.z * .9f)); }
}
F V ms(float h, float mu) { float x = (mu * .5f + .5f) * 31, y = cl(h / (RA - RP) / .98f, 0, 1) * 31; int i = cl(x, 0, 30), j = cl(y, 0, 30); float fx = x - i, fy = y - j; return add(mul(add(mul(MS[j][i], 1 - fx), mul(MS[j][i + 1], fx)), 1 - fy), mul(add(mul(MS[j + 1][i], 1 - fx), mul(MS[j + 1][i + 1], fx)), fy)); }
/* Luft zwischen o und o+d*tmax: Farbe + Durchlass */
static V luft(V o, V d, float tmax, V *Tout) { float a, b; *Tout = v(1, 1, 1); if (!sph(o, d, RA, &a, &b) || b < 0) return v(0, 0, 0); float t0 = fmaxf(a, 0), t1 = fminf(b, tmax); if (t1 <= t0) return v(0, 0, 0);
  float mu = dot(d, SUN), pr = 3 / (16 * PI) * (1 + mu * mu), g = .8f, pm = 3 / (8 * PI) * ((1 - g * g) * (1 + mu * mu)) / ((2 + g * g) * powf(1 + g * g - 2 * g * mu, 1.5f)); V L = v(0, 0, 0), T = v(1, 1, 1); int n = 36; float pt = t0;
  for (int i = 0; i < n; i++) { float u = (i + 1.f) / n, tt = t0 + (t1 - t0) * u * u, dt = tt - pt, tm = pt + dt * .5f; pt = tt; V p = add(o, mul(d, tm)); float r = sqrtf(dot(p, p)), h = fmaxf(r - RP, 0), ms_ = dot(p, SUN) / r; V E = extk(h), sr = mul(BR, expf(-h / HR)); float sm = BM * MIE * expf(-h / HM); V Ts = tl(h, ms_), M = ms(h, ms_), S = add(mm(Ts, add(mul(sr, pr), mul(v(1, 1, 1), sm * pm))), mm(M, add(sr, mul(v(1, 1, 1), sm)))); V t = ex(mul(E, dt)); S = v(S.x * (1 - t.x) / E.x, S.y * (1 - t.y) / E.y, S.z * (1 - t.z) / E.z); L = add(L, mm(T, S)); T = mm(T, t); }
  *Tout = T; return mul(L, ESUN); }
/* ---- Rauschen: kachelnde 3D-Texturen mit Verkleinerungsstufen ---- */
static float SCH = 1;
static uint32_t hsh(int x, int y, int z, int s) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u + s * 1274126177u; h = (h ^ (h >> 13)) * 1274126177u; return h ^ (h >> 16); }
F float r01(uint32_t h) { return (h & 0xffffff) / 16777216.f; }
static float worley(float x, float y, float z, int n, int s) { x *= n; y *= n; z *= n; int ix = floorf(x), iy = floorf(y), iz = floorf(z); float m = 9; for (int c = -1; c < 2; c++) for (int b = -1; b < 2; b++) for (int a = -1; a < 2; a++) { int X = ((ix + a) % n + n) % n, Y = ((iy + b) % n + n) % n, Z = ((iz + c) % n + n) % n; uint32_t h = hsh(X, Y, Z, s); float dx = ix + a + r01(h) - x, dy = iy + b + r01(h * 7919u + 13) - y, dz = iz + c + r01(h * 104729u + 77) - z, d = dx * dx + dy * dy + dz * dz; if (d < m) m = d; } return 1 - cl(sqrtf(m), 0, 1); }
static float gr(int x, int y, int z, int n, int s, float a, float b, float c) { x = (x % n + n) % n; y = (y % n + n) % n; z = (z % n + n) % n; uint32_t h = hsh(x, y, z, s) >> 5; float u = r01(h * 2654435761u) * 2 - 1, w = r01(h * 40503u + 991) * 2 - 1, q = r01(h * 69069u + 5) * 2 - 1; return u * a + w * b + q * c; }
static float perlin(float x, float y, float z, int n, int s) { x *= n; y *= n; z *= n; int i = floorf(x), j = floorf(y), k = floorf(z); float a = x - i, b = y - j, c = z - k; 
#define Q(t) (t * t * t * (t * (t * 6 - 15) + 10))
  float u = Q(a), w = Q(b), q = Q(c), r[8]; for (int m = 0; m < 8; m++) r[m] = gr(i + (m & 1), j + (m >> 1 & 1), k + (m >> 2), n, s, a - (m & 1), b - (m >> 1 & 1), c - (m >> 2)); return mix(mix(mix(r[0], r[1], u), mix(r[2], r[3], u), w), mix(mix(r[4], r[5], u), mix(r[6], r[7], u), w), q); }
typedef struct { int n; float *d; } T3; static T3 BA[5], DE[4];
F float tex(const T3 *t, float x, float y, float z) { int n = t->n, m = n - 1; x = (x - floorf(x)) * n; y = (y - floorf(y)) * n; z = (z - floorf(z)) * n; int i = x, j = y, k = z; float a = x - i, b = y - j, c = z - k; i &= m; j &= m; k &= m; int I = (i + 1) & m, J = (j + 1) & m, K = (k + 1) & m; const float *d = t->d;
#define D(i, j, k) d[((k) * n + (j)) * n + (i)]
  return mix(mix(mix(D(i, j, k), D(I, j, k), a), mix(D(i, J, k), D(I, J, k), a), b), mix(mix(D(i, j, K), D(I, j, K), a), mix(D(i, J, K), D(I, J, K), a), b), c); }
static void mips(T3 *t, int c) { for (int q = 1; q < c; q++) { int n = t[q - 1].n / 2; t[q].n = n; t[q].d = malloc(n * n * n * 4); for (int k = 0; k < n; k++) for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) { float s = 0; for (int m = 0; m < 8; m++) s += t[q - 1].d[((k * 2 + (m >> 2)) * 2 * n + j * 2 + (m >> 1 & 1)) * 2 * n + i * 2 + (m & 1)]; t[q].d[(k * n + j) * n + i] = s / 8; } } }
static void noise(void) { const char *fn = "/tmp/lerche_noise.bin"; int A = 128, B = 64; BA[0].n = A; DE[0].n = B; BA[0].d = malloc(A * A * A * 4); DE[0].d = malloc(B * B * B * 4); FILE *f = fopen(fn, "rb"); if (f && fread(BA[0].d, 4, A * A * A, f) == (size_t)A * A * A && fread(DE[0].d, 4, B * B * B, f) == (size_t)B * B * B) fclose(f); else {
#pragma omp parallel for
  for (int k = 0; k < A; k++) for (int j = 0; j < A; j++) for (int i = 0; i < A; i++) { float x = (i + .5f) / A, y = (j + .5f) / A, z = (k + .5f) / A, p = 0, a = .6f; for (int o = 0, n = 4; o < 4; o++, n *= 2, a *= .5f) p += a * perlin(x, y, z, n, o); p = cl(p * .9f + .5f, 0, 1); float w = worley(x, y, z, 4, 11) * .6f + worley(x, y, z, 8, 12) * .27f + worley(x, y, z, 16, 13) * .13f; BA[0].d[(k * A + j) * A + i] = p * .38f + w * .62f; }
#pragma omp parallel for
  for (int k = 0; k < B; k++) for (int j = 0; j < B; j++) for (int i = 0; i < B; i++) { float x = (i + .5f) / B, y = (j + .5f) / B, z = (k + .5f) / B; DE[0].d[(k * B + j) * B + i] = worley(x, y, z, 4, 21) * .55f + worley(x, y, z, 8, 22) * .3f + worley(x, y, z, 16, 23) * .15f; }
  f = fopen("/tmp/lerche_noise.tmp", "wb"); if (f) { fwrite(BA[0].d, 4, A * A * A, f); fwrite(DE[0].d, 4, B * B * B, f); fclose(f); rename("/tmp/lerche_noise.tmp", fn); } }
  mips(BA, 5); mips(DE, 4); }
/* Wetterkarte: wo Decke, wo Lücken, wie hoch die Türme */
F float n2(float x, float z, float s) { return tex(&BA[0], x / s + .37f, .31f, z / s + .71f); }
F float wetter(float x, float z) { float a = n2(x + .3f * z, z - .3f * x, 97), b = n2(x - .5f * z, z + .5f * x, 31); float g = n2(x + .2f * z + 40, z - .4f * x, 330); return a * .6f + b * .4f + (g - .52f) * GROSS; }
static float dichte(V p, float h, float t, int fein) { float q = (h - CB) / (CT - CB); if (q <= 0 || q >= 1) return 0; float x = p.x + DRX, z = p.z + DRZ, w = wetter(x, z), c = cl(COV + (w - .5f) * 2.2f, 0, 1); float topq = mix(.35f, 1, cl((w - .42f) * 3.2f, 0, 1)); float g = ss_(0, .12f, q) * (1 - ss_(topq * .45f, topq, q)); if (g <= 0) return 0;
  float lv = log2f(fmaxf(t * .0012f / (7.3f / 128), 1)); int m = lv > 3 ? 3 : lv; float b = tex(&BA[m], x / 7.3f, h / 5.1f, z / 7.3f); float d = b * .82f + g * .30f - (1.02f - c * .55f); d *= g; if (d <= 0) return 0; if (fein && t < 60) { int k = t > 30 ? 2 : t > 14 ? 1 : 0; float e = tex(&DE[k], x / 1.35f + h * .2f, h / 1.2f, z / 1.35f); if (t < 16) e = e * .62f + .38f * tex(&DE[t > 7 ? 1 : 0], x / .37f, h / .33f, z / .37f + x * .3f); d -= (1 - e) * .19f * (1 - ss_(40, 60, t)) * (1 - cl(d * 2.4f, 0, 1) * .65f); } else d -= .04f; return d > 0 ? cl(d * 5.5f, 0, 1) : 0; }
static V AMBT, AMBB;
F float hg(float mu, float g) { return (1 - g * g) / (4 * PI * powf(1 + g * g - 2 * g * mu, 1.5f)); }
static float schatten(V p, float t) { float s = 0, st = .05f, x = .03f; for (int i = 0; i < 7; i++) { V q = add(p, mul(SUN, x + st * .5f)); float h = sqrtf(dot(q, q)) - RP; if (h > CT) break; s += dichte(q, h, t + 4, i < 3) * st; x += st; st *= 1.75f; } return s; }
#define SIG 34.f
static V boden(V p, V d, float t) { V n = nrm(p); float mu = dot(n, SUN); float a = tex(&BA[1], p.x / 23, .2f, p.z / 23), b = tex(&BA[0], p.x / 5.1f, .6f, p.z / 5.1f), wald = ss_(.42f, .55f, a * .6f + b * .4f), fl = fabsf(n2(p.x, p.z, 61) - .52f); V al = v(mix(.10f, .022f, wald), mix(.115f, .04f, wald), mix(.05f, .022f, wald)); al = mul(al, .7f + b * .6f); if (fl < .012f) al = v(.02f, .035f, .05f); float sh = 1; if (mu > 0) { V q = add(p, mul(SUN, (CB + .4f) / fmaxf(mu, .05f))); sh = expf(-SIG * .4f * dichte(q, CB + .5f, t + 20, 0)); }
  V L = mul(tl(0, mu), fmaxf(mu, 0) * ESUN * sh / PI); L = mm(al, add(L, mul(AMBB, 1.6f)));
  /* Lichter der Dörfer und Straßen, solange es dunkel ist */
  float nacht = 1 - ss_(-.05f, .03f, SUN.y); if (nacht > 0 && t < 90) { float ort = ss_(.60f, .74f, n2(p.x * 3, p.z * 3, 17)); float str = expf(-powf((fabsf(tex(&BA[1], p.x / 9.3f, .9f, p.z / 9.3f) - .5f)) / .004f, 2)); for (int k = 0; k < 2; k++) { float z = k ? .035f : .075f; float X = floorf(p.x / z), Z = floorf(p.z / z); uint32_t h = hsh(X, k, Z, 5); float dx = (p.x / z - X - .2f - .6f * r01(h * 31u)) * z, dz = (p.z / z - Z - .2f - .6f * r01(h * 57u)) * z, g = .0022f + t * .00055f; float w = (r01(h) < ort * .75f + str * .55f) ? 1 : 0; L = add(L, mul(v(1, .62f, .30f), nacht * w * (.4f + r01(h * 91u)) * .055f * (.0022f * .0022f) / (g * g) * 9 * expf(-(dx * dx + dz * dz) / (g * g)))); } }
  return L; }
static float PXW = .0009f;
#include "boden.h"
static float Rnd(uint32_t *s) { *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return (*s & 0xffffff) / 16777216.f; }
static float NAH = 0, *NB; static int NX;
static V strahl(V o, V d, uint32_t *rs, int stern) { float a, b, tg = 1e9f; int hit = sph(o, d, RP, &a, &b) && a > 0; if (hit) tg = a; float ho = sqrtf(dot(o, o)) - RP;
  /* Abschnitt in der Wolkenschicht */
  float ta, tb, ua, ub, t0 = 1, t1 = 0; int A = sph(o, d, RP + CT, &ta, &tb), B = sph(o, d, RP + CB, &ua, &ub); if (A && tb > 0) { if (ho > CT) { t0 = ta; t1 = B && ua > 0 ? ua : tb; } else if (ho < CB) { t0 = ub; t1 = tb; } else { t0 = 0; t1 = B && ua > 0 ? ua : tb; } if (hit && t0 > tg) t1 = t0 - 1; }
  V C = v(0, 0, 0); float T = 1, tw = 0, ww = 0; if (t1 > t0 && t0 < 420) { t1 = fminf(t1, NAH > 0 ? NAH : 460); if (NAH > 0 && t1 <= t0) return v(0, 0, 0); float mu = dot(d, SUN), t = t0, st = fmaxf(.022f, t * .0045f); t += st * Rnd(rs); float ph[3]; for (int i = 0; i < 3; i++) { float k = powf(.5f, i); ph[i] = mix(hg(mu, .82f * k), hg(mu, -.25f * k), .32f) * powf(.62f, i); } int leer = 0;
    while (t < t1 && T > .012f) { st = fmaxf(.022f, t * .0045f); V p = add(o, mul(d, t)); float r = sqrtf(dot(p, p)), h = r - RP, de = dichte(p, h, t, leer < 3); if (de <= 0) { leer++; t += leer > 3 ? st * 2.2f : st; continue; } if (leer > 3) { t -= st * 1.6f; leer = 0; continue; } leer = 0;
      float s = SIG * de, ta_ = expf(-s * st), od = SIG * schatten(p, t), m = dot(p, SUN) / r; V Ls = mul(tl(h, m), ESUN); float in = 0; for (int i = 0; i < 3; i++) in += ph[i] * expf(-od * powf(.38f, i)); in *= 1.9f; float q = cl((h - CB) / (CT - CB), 0, 1), puder = 1 - .55f * expf(-od * 1.5f - s * .06f); V am = add(mul(AMBT, (.25f + .75f * q) / (1.0f * PI) * .85f), mul(AMBB, (1 - q) * .15f)); V S = add(mul(Ls, in * puder), am); C = add(C, mul(S, T * (1 - ta_))); float w = T * (1 - ta_); tw += w * t; ww += w; T *= ta_; t += st; } }
  T = fmaxf(0, (T - .012f) / .988f);                             /* der abgebrochene Rest: sonst scheint der helle Himmel mit 1 % durch die dunkle Wolke */
  if (NAH > 0) { if (NB) NB[NX] = T; return C; }
  V Tl, L; V bg, gr = v(0, 0, 0); if (hit && BOAN > 0) gr = echt(o, d, &tg); float tend = hit ? tg : 1e9f; V Lall = luft(o, d, tend, &Tl); if (hit) { V p = add(o, mul(d, tg)); bg = add(Lall, mm(BOAN > 0 ? gr : boden(p, d, tg), Tl)); } else { bg = Lall; float mu = dot(d, SUN), th = acosf(cl(mu, -1, 1)); float R = .0062f; if (SCH > 0 && th < R * 1.25f) { float k = 1 - ss_(R * .8f, R * 1.2f, th); bg = add(bg, mul(mm(tl(fmaxf(ho, 0), dot(nrm(o), SUN)), v(1, .96f, .9f)), ESUN * 260 * k)); }
    if (stern) { V q = mul(d, 230); int X = floorf(q.x), Y = floorf(q.y), Z = floorf(q.z); uint32_t h = hsh(X, Y, Z, 77); if (r01(h) > .9925f) { V c = v(X + .3f + .4f * r01(h * 31u), Y + .3f + .4f * r01(h * 57u), Z + .3f + .4f * r01(h * 91u)); V e = add(q, mul(c, -1)); float s = expf(-dot(e, e) * 46) * (.10f + powf(r01(h * 131u), 6) * 1.6f); bg = add(bg, mul(mix(.8f, 1, r01(h * 3u)) * s > 0 ? v(s, s * .97f, s * 1.05f) : v(0, 0, 0), Tl.x)); } } }
  /* hohe Schleierwolken */
  float ca, cb; if (ho < 9.2f && !hit && sph(o, d, RP + 9.4f, &ca, &cb) && cb < 260) { V p = add(o, mul(d, cb)); float x = p.x + DRX * 1.6f, z = p.z + DRZ, wx = n2(x, z, 83) * 34, wz = n2(z, x, 71) * 26; int m = cb > 90 ? 2 : cb > 40 ? 1 : 0; float f = tex(&BA[m], (x + wx) / 62, .4f, (z * 2.1f + wz) / 62) * .55f + tex(&BA[m], (x + wx) / 23, .8f, (z * 2.6f + wz) / 23) * .3f + tex(&BA[m], (x + wx * 1.4f) / 7.1f, .15f, (z * 3 + wz) / 7.1f) * .15f; f = ss_(.44f, .74f, f) * CIR * (1 - ss_(90, 230, cb)); float r = sqrtf(dot(p, p)), mu = dot(d, SUN); V S = add(mul(tl(9.4f, dot(p, SUN) / r), ESUN * (.09f + .5f * hg(mu, .75f))), mul(AMBT, .12f)); V Tc, Lc = luft(o, d, cb, &Tc); bg = add(mul(bg, 1 - f), mul(add(mm(S, Tc), Lc), f)); }
  if (ww > 0) { V Tc, Lc = luft(o, d, tw / ww, &Tc); L = add(mul(bg, T), add(mm(C, Tc), mul(Lc, 1 - T))); } else L = bg; return L; }
int main(int n, char **q) { float w = 360, h = 640, alt = 5, yaw = 0, pitch = -4, roll = 0, fov = 60, sun = 3, saz = 20, pano = 0, ss = 2, cx = 0, cz = 0, t = 0, shx = 0, shy = 0, stern = 0, seed = 1, scheibe = 1, nah = 0; struct { char *k; float *p; } K[] = {{"w", &w}, {"h", &h}, {"alt", &alt}, {"yaw", &yaw}, {"pitch", &pitch}, {"roll", &roll}, {"fov", &fov}, {"sun", &sun}, {"saz", &saz}, {"pano", &pano}, {"ss", &ss}, {"cx", &cx}, {"cz", &cz}, {"t", &t}, {"cov", &COV}, {"cb", &CB}, {"ct", &CT}, {"shx", &shx}, {"shy", &shy}, {"stern", &stern}, {"mie", &MIE}, {"rp", &RP}, {"seed", &seed}, {"cir", &CIR}, {"gross", &GROSS}, {"scheibe", &scheibe}, {"nah", &nah}, {"boden", &BOAN}, {"bx", &BX}, {"bz", &BZ}, {"licht", &LICHTAN}};
  for (int i = 2; i < n; i++) { char *e = strchr(q[i], '='); if (!e) continue; *e = 0; int ok = 0; for (size_t k = 0; k < sizeof K / sizeof *K; k++) if (!strcmp(K[k].k, q[i])) *K[k].p = atof(e + 1), ok = 1; if (!ok) fprintf(stderr, "unbekannt: %s\n", q[i]); }
  RA = RP + 100; DRX = cx + t * .012f; DRZ = cz + t * .004f; float D = PI / 180; SUN = v(sinf(saz * D) * cosf(sun * D), sinf(sun * D), cosf(saz * D) * cosf(sun * D)); tables(); noise(); if (BOAN > 0) boden_auf(); PXW = pano ? PI / h : 2 * tanf(fov * D / 2) / h;
  SCH = scheibe; V o = v(0, RP + alt, 0); { V a = tl(alt, dot(v(0, 1, 0), SUN)); if (!pano) a = mul(a, .02f + .98f * expf(-SIG * .3f * schatten(o, 0))); /* in der Wolke kommt keine Sonne an */ printf("%f,%f,%f\n", a.x, a.y, a.z); } /* Himmelslicht für Wolken und Boden */ { V oo = v(0, RP + CT, 0), s = v(0, 0, 0), T; int N = 64; for (int k = 0; k < N; k++) { float ct = sqrtf((k + .5f) / N), ph = k * 2.39996f, st = sqrtf(1 - ct * ct); s = add(s, luft(oo, v(st * cosf(ph), ct, st * sinf(ph)), 1e9f, &T)); } AMBT = mul(s, 1.f * PI / N); oo = v(0, RP + .01f, 0); s = v(0, 0, 0); for (int k = 0; k < N; k++) { float ct = sqrtf((k + .5f) / N), ph = k * 2.39996f, st = sqrtf(1 - ct * ct); s = add(s, luft(oo, v(st * cosf(ph), ct, st * sinf(ph)), 1e9f, &T)); } AMBB = mul(s, 1.f / N); }
  int W = w, H = h, S = ss; float *im = malloc(W * H * 12), tf = tanf(fov * D / 2), cy = cosf(yaw * D), sy = sinf(yaw * D), cp = cosf(pitch * D), sp = sinf(pitch * D), cr = cosf(roll * D), sr = sinf(roll * D);
#pragma omp parallel for schedule(dynamic, 4)
  for (int y = 0; y < H; y++) { uint32_t rs = (y + 1) * 9781u + (uint32_t)seed * 7u; for (int x = 0; x < W; x++) { V s = v(0, 0, 0); for (int k = 0; k < S * S; k++) { float px = x + (k % S + Rnd(&rs)) / S, py = y + (k / S + Rnd(&rs)) / S; V d; if (pano) { float a = (px / W * 2 - 1) * PI, b = (.5f - py / H) * PI; d = v(cosf(b) * sinf(a), sinf(b), cosf(b) * cosf(a)); } else { float X = (2 * px / W - 1 + 2 * shx) * tf * W / H, Y = (1 - 2 * py / H + 2 * shy) * tf, X2 = X * cr - Y * sr, Y2 = X * sr + Y * cr; V e = v(X2, Y2 * cp + sp, cp - Y2 * sp); d = nrm(v(e.x * cy + e.z * sy, e.y, e.z * cy - e.x * sy)); }
        V L = strahl(o, d, &rs, stern > 0); float m = fmaxf(L.x, fmaxf(L.y, L.z)); if (m > 400) L = mul(L, 400 / m); s = add(s, L); } s = mul(s, 1.f / (S * S)); float *z = im + (y * W + x) * 3; z[0] = s.x; z[1] = s.y; z[2] = s.z; } }
  if (nah > 0) { NAH = nah; int w2 = W / 4, h2 = H / 4; float *n4 = malloc(w2 * h2 * 16); uint32_t rs = 77; for (int y = 0; y < h2; y++) for (int x = 0; x < w2; x++) { V s = v(0, 0, 0); float T = 0, tt; NB = &tt; NX = 0; for (int k = 0; k < 4; k++) { float X = (2 * (x + .5f) / w2 - 1) * tf * W / H, Y = (1 - 2 * (y + .5f) / h2) * tf; V e = v(X, Y * cp + sp, cp - Y * sp), d = nrm(v(e.x * cy + e.z * sy, e.y, e.z * cy - e.x * sy)); tt = 1; s = add(s, strahl(o, d, &rs, 0)); T += tt; } float *z = n4 + (y * w2 + x) * 4; z[0] = s.x / 4; z[1] = s.y / 4; z[2] = s.z / 4; z[3] = T / 4; } char nm[600]; snprintf(nm, 600, "%s.nah", q[1]); FILE *g = fopen(nm, "wb"); fwrite(n4, 4, w2 * h2 * 4, g); fclose(g); }
  FILE *f = fopen(q[1], "wb"); fwrite(im, 4, W * H * 3, f); fclose(f); return 0; }
