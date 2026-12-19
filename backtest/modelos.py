"""20/12 (Marcos, fases 2-4). Modelos candidatos para el backtest walk-forward. NO los usa el bot para publicar.

Cada partido se predice SOLO con lo jugado antes (historia por equipo que se va llenando en orden de fecha).

Familias y modelos:
  - Frecuencia «actual» (réplica de picks_datos): % en los últimos 10 de cada lado, encogido (a + 2·0,65)/(n + 2),
    y se queda con el PEOR lado (min).
  - Frecuencia Bayes: media de los dos lados, encogida hacia la tasa base de la liga con k = 10.
  - Frecuencia casa/fuera: igual, pero el local con sus partidos en casa y el visitante con los de fuera.
  - Poisson (goles): λ = media de la liga (por campo) × ataque × defensa, con medias ponderadas (vida media 6
    partidos, últimos 20) de lo marcado/encajado relativo a la media de la liga, encogidas hacia 1.
  - Poisson xG: lo mismo con xG a favor/en contra (y su mezcla 50/50 con los goles).
  - Dixon-Coles: la corrección ρ de los marcadores bajos (0-0, 1-0, 0-1, 1-1) sobre el Poisson, con ρ estimado
    solo con partidos anteriores.
  - Binomial negativa (córners, tiros, a puerta, faltas): μ igual que el Poisson; dispersión r estimada con los
    errores de las predicciones anteriores. También su versión Poisson (r = ∞) y casa/fuera.
"""
import math
from collections import defaultdict

N_FREC = 10
K_ACTUAL, BASE_ACTUAL = 2, 0.65
K_BAYES = 10
VIDA_MEDIA, MAX_PARTIDOS = 6, 20
K_FUERZA = 4          # peso del «1» (equipo medio) al encoger ataque/defensa
MAXG = 11             # marcador máximo en las matrices de goles

STATS = {"goles": ("gf", "gc"), "xg": ("xgf", "xgc"), "corners": ("cf", "cc"), "tiros": ("tf", "tc"),
         "a_puerta": ("sf", "sc"), "faltas": ("ff", "fc")}


# ───────────────────────── distribuciones ─────────────────────────
def pois_pmf(lam, n):
    lam = max(lam, 1e-6)
    out, p = [], math.exp(-lam)
    for k in range(n):
        out.append(p)
        p *= lam / (k + 1)
    return out


def nb_pmf(mu, r, n):
    """Binomial negativa con media mu y dispersión r (var = mu + mu²/r). r = None → Poisson."""
    if r is None or r > 1e5:
        return pois_pmf(mu, n)
    mu = max(mu, 1e-6)
    p = r / (r + mu)
    out = []
    for k in range(n):
        lg = math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1) + r * math.log(p) + k * math.log(1 - p)
        out.append(math.exp(lg))
    return out


def sobre(pmf, linea):
    """P(X > linea)."""
    return max(0.0, min(1.0, 1.0 - sum(pmf[:int(math.floor(linea)) + 1])))


def suma(a, b):
    out = [0.0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x < 1e-12:
            continue
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def mayor(a, b):
    """P(A > B) con A y B independientes."""
    cb, acc = [], 0.0
    for y in b:
        acc += y
        cb.append(acc)
    return sum(x * (cb[i - 1] if i - 1 < len(cb) else 1.0) for i, x in enumerate(a) if i > 0)


def matriz_goles(lh, la, rho=0.0):
    ph, pa = pois_pmf(lh, MAXG), pois_pmf(la, MAXG)
    m = [[ph[i] * pa[j] for j in range(MAXG)] for i in range(MAXG)]
    if rho:
        m[0][0] *= max(1 - lh * la * rho, 0)
        m[0][1] *= max(1 + lh * rho, 0)
        m[1][0] *= max(1 + la * rho, 0)
        m[1][1] *= max(1 - rho, 0)
    s = sum(map(sum, m))
    return [[x / s for x in fila] for fila in m]


def mercados_goles(m):
    """Probabilidades de los mercados de goles/resultado desde la matriz de marcadores."""
    P = defaultdict(float)
    for i in range(MAXG):
        for j in range(MAXG):
            x = m[i][j]
            t = i + j
            for L in (0.5, 1.5, 2.5, 3.5, 4.5):
                if t > L:
                    P[f"tot>{L}"] += x
                if i > L:
                    P[f"loc>{L}"] += x
                if j > L:
                    P[f"vis>{L}"] += x
            if i > 0 and j > 0:
                P["btts"] += x
            P["1" if i > j else "X" if i == j else "2"] += x
    P["1X"], P["X2"] = P["1"] + P["X"], P["X"] + P["2"]
    return P


# ───────────────────────── historia y medias de liga ─────────────────────────
class Liga:
    """Medias por liga y campo (local/visitante) de cada estadística, con lo jugado hasta ahora."""
    def __init__(self):
        self.s = defaultdict(lambda: [0.0, 0])   # (liga, campo, stat) → [suma, n]
        self.g = defaultdict(lambda: [0.0, 0])   # (campo, stat) → global
        self.base = defaultdict(lambda: [0, 0])  # (liga, mercado) → [sí, n] para tasas base de mercados

    def media(self, liga, campo, stat):
        a, n = self.s[(liga, campo, stat)]
        ga, gn = self.g[(campo, stat)]
        glob = ga / gn if gn else {"goles": 1.4, "xg": 1.4, "corners": 5, "tiros": 12, "a_puerta": 4.3, "faltas": 11.5}[stat]
        return (a + 30 * glob) / (n + 30)   # con pocos partidos de esa liga manda la media global

    def anotar(self, liga, campo, stat, v):
        if v is None:
            return
        self.s[(liga, campo, stat)][0] += v
        self.s[(liga, campo, stat)][1] += 1
        self.g[(campo, stat)][0] += v
        self.g[(campo, stat)][1] += 1

    def tasa(self, liga, clave, glob=0.5):
        a, n = self.base[(liga, clave)]
        return (a + 20 * glob) / (n + 20)


def media_ponderada(vals):
    """vals: lista de (valor, peso_extra) del más reciente al más antiguo."""
    num = den = 0.0
    for i, v in enumerate(vals[:MAX_PARTIDOS]):
        w = 0.5 ** (i / VIDA_MEDIA)
        num += w * v
        den += w
    return num, den


def fuerzas(recs, stat, liga_obj, solo_campo=None):
    """(ataque, defensa) relativos a la media de la liga, encogidos hacia 1. recs: del más reciente al más antiguo."""
    kf, kc = STATS[stat]
    rf, rc = [], []
    for r in recs:
        if solo_campo is not None and r["casa"] != solo_campo:
            continue
        if r.get(kf) is None or r.get(kc) is None:
            continue
        campo = "local" if r["casa"] else "visitante"
        rival = "visitante" if r["casa"] else "local"
        mf, mc = liga_obj.media(r["liga"], campo, stat), liga_obj.media(r["liga"], rival, stat)
        rf.append(r[kf] / mf if mf else 1.0)
        rc.append(r[kc] / mc if mc else 1.0)
    nf, df = media_ponderada(rf)
    nc, dc = media_ponderada(rc)
    return (nf + K_FUERZA) / (df + K_FUERZA), (nc + K_FUERZA) / (dc + K_FUERZA), len(rf)


def medias_partido(hrec, arec, liga, stat, L, casa_fuera=False):
    ah, dh, nh = fuerzas(hrec, stat, L, True if casa_fuera else None)
    aa, da, na = fuerzas(arec, stat, L, False if casa_fuera else None)
    if casa_fuera and (nh < 3 or na < 3):
        ah, dh, nh = fuerzas(hrec, stat, L)
        aa, da, na = fuerzas(arec, stat, L)
    return L.media(liga, "local", stat) * ah * da, L.media(liga, "visitante", stat) * aa * dh, min(nh, na)


# ───────────────────────── frecuencias ─────────────────────────
def frec(recs, f, n=N_FREC, solo_campo=None):
    v = []
    for r in recs:
        if solo_campo is not None and r["casa"] != solo_campo:
            continue
        try:
            y = f(r)
        except TypeError:
            y = None
        if y is not None:
            v.append(bool(y))
        if len(v) >= n:
            break
    return sum(v), len(v)


def p_actual(hrec, arec, f_loc, f_vis):
    a1, n1 = frec(hrec, f_loc)
    a2, n2 = frec(arec, f_vis)
    if n1 < 4 or n2 < 4:
        return None
    e = lambda a, n: (a + K_ACTUAL * BASE_ACTUAL) / (n + K_ACTUAL)
    return min(e(a1, n1), e(a2, n2))


def p_bayes(hrec, arec, f_loc, f_vis, base, casa_fuera=False):
    a1, n1 = frec(hrec, f_loc, solo_campo=True if casa_fuera else None)
    a2, n2 = frec(arec, f_vis, solo_campo=False if casa_fuera else None)
    if casa_fuera and (n1 < 4 or n2 < 4):
        return p_bayes(hrec, arec, f_loc, f_vis, base)
    if n1 < 4 or n2 < 4:
        return None
    return ((a1 + a2) + K_BAYES * base) / (n1 + n2 + K_BAYES)
