"""Utilidades geográficas (sistema de geolocalización). No dependen de ninguna región concreta."""
import math


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def interpolar(lat1, lon1, lat2, lon2, t):
    """Punto a fracción t del segmento (aproximación lineal, válida a escala de calle)."""
    return lat1 + (lat2 - lat1) * t, lon1 + (lon2 - lon1) * t
