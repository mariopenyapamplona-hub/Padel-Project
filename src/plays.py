"""Biblioteca de jugadas animadas (vista cenital de la pista).

Coordenadas en metros: x de 0 (izquierda) a 10 (derecha), y de 0 (fondo rival)
a 20 (nuestro fondo). La red está en y=10. Nuestro equipo (A1 = "TÚ", A2 = "COMPI")
juega en la mitad de abajo; los rivales (B1, B2) en la de arriba.

Los tiempos "t" van de 0 a 1 y se estiran a la duración de la frase narrada.

Cada jugada tiene:
  desc     descripción corta (la usa también el generador automático de guiones)
  players  lista de (t, {jugador: (x, y)}) — se interpola con suavizado
  ball     lista de (t, x, y, z[, h]) — z = altura, h = altura extra del arco hasta ese punto
  arrows   flechas: {"from", "to", "t", "color"}
  zones    zonas: {"poly", "color", "t"}
  labels   textos sobre la pista: {"text", "at", "t", "color"}
  link     ("A1", "A2") dibuja la "cuerda" entre compañeros
"""

L, R = 2.6, 7.4            # carril izquierdo / derecho
A_NET, A_BACK = 12.8, 18.3  # posiciones de nuestro equipo
B_NET, B_BACK = 7.2, 1.7    # posiciones rivales

POS_A_NET = {"A1": (L, A_NET), "A2": (R, A_NET)}
POS_A_BACK = {"A1": (L, A_BACK), "A2": (R, A_BACK)}
POS_B_NET = {"B1": (L, B_NET), "B2": (R, B_NET)}
POS_B_BACK = {"B1": (L, B_BACK), "B2": (R, B_BACK)}


def _m(*dicts):
    out = {}
    for d in dicts:
        out.update(d)
    return out


PLAYS = {
    "neutral_red": {
        "desc": "Nosotros en la red y los rivales en el fondo: posición ideal de ataque.",
        "players": [(0, _m(POS_A_NET, POS_B_BACK))],
        "ball": [(0.05, L, 2.2, 1.0), (0.45, R - 0.3, 12.5, 1.2, 1.2), (0.85, 5.0, 2.6, 0.6, 0.6)],
        "zones": [{"poly": [(0, 11.3), (10, 11.3), (10, 14.2), (0, 14.2)], "color": "green", "t": 0.1}],
        "link": ("A1", "A2"),
    },
    "neutral_fondo": {
        "desc": "Nosotros en el fondo y los rivales en la red: toca defender con paciencia.",
        "players": [(0, _m(POS_A_BACK, POS_B_NET))],
        "ball": [(0.05, R, 7.6, 1.0), (0.4, L + 0.4, 17.8, 0.8, 0.8), (0.8, 5.0, 7.8, 1.2, 1.4)],
        "zones": [{"poly": [(0, 5.8), (10, 5.8), (10, 8.7), (0, 8.7)], "color": "red", "t": 0.1}],
        "link": ("A1", "A2"),
    },
    "globo_y_subir": {
        "desc": "Desde el fondo tiramos un globo por encima de los rivales y subimos juntos a la red.",
        "players": [
            (0, _m(POS_A_BACK, POS_B_NET)),
            (0.22, _m(POS_A_BACK, POS_B_NET)),
            (0.62, _m(POS_A_NET, {"B1": (3.0, 2.4), "B2": (6.6, 1.2)})),
        ],
        "ball": [(0.08, L + 0.2, 18.0, 1.0), (0.55, 6.6, 1.4, 0.0, 6.5), (0.75, 6.6, 1.1, 0.9, 1.0)],
        "arrows": [
            {"from": (L, A_BACK), "to": (L, A_NET + 0.6), "t": 0.22},
            {"from": (R, A_BACK), "to": (R, A_NET + 0.6), "t": 0.22},
        ],
        "labels": [{"text": "GLOBO", "at": (5.0, 9.0), "t": 0.25, "color": "yellow"}],
        "link": ("A1", "A2"),
    },
    "subir_juntos": {
        "desc": "Los dos compañeros suben a la red a la vez, como unidos por una cuerda.",
        "players": [
            (0, _m(POS_A_BACK, POS_B_BACK)),
            (0.2, _m(POS_A_BACK, POS_B_BACK)),
            (0.7, _m(POS_A_NET, POS_B_BACK)),
        ],
        "ball": [],
        "arrows": [
            {"from": (L, A_BACK), "to": (L, A_NET + 0.6), "t": 0.15},
            {"from": (R, A_BACK), "to": (R, A_NET + 0.6), "t": 0.15},
        ],
        "labels": [{"text": "JUNTOS", "at": (5.0, 15.6), "t": 0.45, "color": "green"}],
        "link": ("A1", "A2"),
    },
    "subir_separados": {
        "desc": "Error: solo un jugador sube a la red y se abre un hueco en diagonal entre ambos.",
        "players": [
            (0, _m(POS_A_BACK, POS_B_NET)),
            (0.15, _m(POS_A_BACK, POS_B_NET)),
            (0.5, _m({"A1": (L, A_NET)}, POS_B_NET)),
        ],
        "ball": [(0.6, L + 0.3, 7.6, 1.2), (0.78, 6.0, 15.4, 0.0, 0.6), (0.95, 6.4, 19.9, 0.5, 0.4)],
        "zones": [{"poly": [(3.8, 13.6), (10, 13.6), (10, 16.6), (3.8, 16.6)], "color": "red", "t": 0.5}],
        "labels": [{"text": "HUECO", "at": (6.5, 14.4), "t": 0.55, "color": "red"}],
        "link": ("A1", "A2"),
    },
    "globo_rival_bajar": {
        "desc": "Estamos en la red, el rival nos supera con un globo y bajamos los dos juntos al fondo.",
        "players": [
            (0, _m(POS_A_NET, POS_B_BACK)),
            (0.18, _m(POS_A_NET, POS_B_BACK)),
            (0.6, _m({"A1": (3.0, 18.6), "A2": (R, 18.0)}, POS_B_BACK)),
            (0.95, _m({"A1": (3.0, 18.6), "A2": (R, 18.0)}, POS_B_NET)),
        ],
        "ball": [(0.08, L, 1.9, 0.8), (0.55, 3.0, 18.8, 0.0, 6.5), (0.68, 3.0, 19.3, 1.0, 0.6), (0.9, 5.0, 2.6, 0.0, 4.5)],
        "arrows": [
            {"from": (L, A_NET), "to": (L, 18.0), "t": 0.18},
            {"from": (R, A_NET), "to": (R, 17.6), "t": 0.18},
        ],
        "labels": [{"text": "¡ATRÁS!", "at": (5.0, 15.5), "t": 0.25, "color": "yellow"}],
        "link": ("A1", "A2"),
    },
    "cambio_de_lado": {
        "desc": "Globo por encima de un jugador: el compañero cruza en diagonal a por la bola y el otro cambia de lado.",
        "players": [
            (0, _m(POS_A_NET, POS_B_BACK)),
            (0.18, _m(POS_A_NET, POS_B_BACK)),
            (0.62, _m({"A1": (R, 17.4), "A2": (2.8, 18.6)}, POS_B_BACK)),
        ],
        "ball": [(0.06, L, 1.9, 0.8), (0.55, 2.6, 18.9, 0.0, 6.5), (0.7, 2.8, 19.3, 1.0, 0.6), (0.92, 6.0, 2.0, 0.0, 5.0)],
        "arrows": [
            {"from": (R, A_NET), "to": (3.2, 18.2), "t": 0.18},
            {"from": (L, A_NET), "to": (6.8, 17.2), "t": 0.18, "color": "yellow"},
        ],
        "labels": [{"text": "¡CAMBIO!", "at": (5.0, 15.0), "t": 0.3, "color": "yellow"}],
    },
    "bajada_pared": {
        "desc": "La bola bota, rebota en la pared de fondo y sale alta: el jugador la ataca hacia abajo.",
        "players": [
            (0, _m({"A1": (2.8, 17.2), "A2": (R, 17.8)}, POS_B_NET)),
            (0.3, _m({"A1": (2.8, 17.2), "A2": (R, 17.8)}, POS_B_NET)),
            (0.58, _m({"A1": (3.2, 18.4), "A2": (R, 17.8)}, POS_B_NET)),
        ],
        "ball": [
            (0.05, R - 0.2, 7.6, 1.2),
            (0.33, 3.1, 17.0, 0.0, 1.6),
            (0.48, 3.2, 19.95, 2.6, 0.3),
            (0.6, 3.2, 18.6, 1.7, 0.2),
            (0.78, 6.8, 7.9, 0.0, 0.3),
            (0.92, 7.0, 4.8, 0.4, 0.3),
        ],
        "arrows": [{"from": (3.2, 18.4), "to": (6.7, 8.4), "t": 0.6}],
        "labels": [{"text": "PARED", "at": (3.2, 19.4), "t": 0.45, "color": "yellow"}],
    },
    "bajada_pared_pies": {
        "desc": "Bajada de pared dirigida a los pies del rival que está en la red, por el centro.",
        "players": [
            (0, _m({"A1": (2.8, 17.2), "A2": (R, 17.8)}, POS_B_NET)),
            (0.3, _m({"A1": (2.8, 17.2), "A2": (R, 17.8)}, POS_B_NET)),
            (0.58, _m({"A1": (3.2, 18.4), "A2": (R, 17.8)}, POS_B_NET)),
        ],
        "ball": [
            (0.05, L + 0.2, 7.6, 1.2),
            (0.33, 3.1, 17.0, 0.0, 1.6),
            (0.48, 3.2, 19.95, 2.6, 0.3),
            (0.6, 3.2, 18.6, 1.7, 0.2),
            (0.78, 5.2, 8.6, 0.0, 0.1),
            (0.92, 5.2, 6.4, 0.2, 0.1),
        ],
        "arrows": [{"from": (3.2, 18.4), "to": (5.2, 9.0), "t": 0.6}],
        "zones": [{"poly": [(3.8, 7.6), (6.6, 7.6), (6.6, 9.6), (3.8, 9.6)], "color": "green", "t": 0.55}],
        "labels": [{"text": "A LOS PIES", "at": (5.2, 4.9), "t": 0.7, "color": "green"}],
    },
    "bajada_pared_globo": {
        "desc": "La bola sale baja de la pared: en vez de atacar, el jugador juega un globo seguro.",
        "players": [
            (0, _m({"A1": (2.8, 17.2), "A2": (R, 17.8)}, POS_B_NET)),
            (0.3, _m({"A1": (2.8, 17.2), "A2": (R, 17.8)}, POS_B_NET)),
            (0.58, _m({"A1": (3.2, 18.6), "A2": (R, 17.8)}, POS_B_NET)),
        ],
        "ball": [
            (0.05, R - 0.2, 7.6, 1.0),
            (0.33, 3.1, 17.6, 0.0, 0.9),
            (0.48, 3.2, 19.95, 0.9, 0.1),
            (0.6, 3.2, 19.0, 0.5, 0.1),
            (0.95, 5.5, 1.5, 0.0, 6.5),
        ],
        "labels": [
            {"text": "SALE BAJA", "at": (3.2, 16.6), "t": 0.5, "color": "red"},
            {"text": "GLOBO", "at": (5.0, 9.0), "t": 0.65, "color": "yellow"},
        ],
    },
    "globo_defensivo": {
        "desc": "El rival ataca fuerte desde la red; defendemos con un globo alto que le obliga a retroceder.",
        "players": [
            (0, _m(POS_A_BACK, POS_B_NET)),
            (0.4, _m(POS_A_BACK, POS_B_NET)),
            (0.85, _m({"A1": (L, 15.2), "A2": (R, 15.2)}, {"B1": (2.4, 2.0), "B2": (6.0, 1.4)})),
        ],
        "ball": [(0.05, 2.8, 7.4, 2.4), (0.25, 6.6, 16.6, 0.0, 0.2), (0.38, 7.0, 18.6, 0.9, 0.4),
                 (0.8, 4.0, 1.3, 0.0, 7.0)],
        "labels": [{"text": "GANAS TIEMPO", "at": (5.0, 9.0), "t": 0.45, "color": "green"}],
        "link": ("A1", "A2"),
    },
    "globo_corto": {
        "desc": "Error: el globo se queda corto y el rival en la red remata fácil.",
        "players": [
            (0, _m(POS_A_BACK, POS_B_NET)),
            (0.45, _m(POS_A_BACK, {"B1": (4.6, 6.6), "B2": (R, B_NET)})),
        ],
        "ball": [(0.05, L + 0.2, 18.0, 1.0), (0.48, 4.8, 6.8, 2.9, 3.0), (0.65, 8.2, 16.5, 0.0, 0.1),
                 (0.8, 8.6, 19.9, 2.2, 0.6)],
        "zones": [{"poly": [(2.5, 5.2), (7.5, 5.2), (7.5, 8.6), (2.5, 8.6)], "color": "red", "t": 0.4}],
        "labels": [{"text": "REMATE FÁCIL", "at": (5.0, 4.6), "t": 0.5, "color": "red"}],
    },
    "volea_profunda": {
        "desc": "Desde la red volea profunda al fondo rival para que no puedan subir.",
        "players": [(0, _m(POS_A_NET, POS_B_BACK))],
        "ball": [(0.05, L, 2.0, 0.8), (0.4, L + 0.2, 12.4, 1.0, 1.0), (0.78, 6.4, 1.0, 0.0, 1.5), (0.92, 6.4, 0.2, 1.0, 0.5)],
        "zones": [{"poly": [(0, 0), (10, 0), (10, 3.0), (0, 3.0)], "color": "green", "t": 0.45}],
        "labels": [{"text": "PROFUNDA", "at": (5.0, 4.0), "t": 0.6, "color": "green"}],
        "link": ("A1", "A2"),
    },
    "por_el_centro": {
        "desc": "Bola por el centro, entre los dos rivales, para provocar duda y error.",
        "players": [
            (0, _m(POS_A_NET, POS_B_BACK)),
            (0.45, _m(POS_A_NET, POS_B_BACK)),
            (0.75, _m(POS_A_NET, {"B1": (4.2, 2.2), "B2": (5.8, 2.2)})),
        ],
        "ball": [(0.05, R, 2.0, 0.8), (0.4, R - 0.2, 12.4, 1.0, 1.0), (0.75, 5.0, 2.6, 0.0, 1.2), (0.9, 5.0, 1.2, 0.6, 0.4)],
        "zones": [{"poly": [(3.8, 0.5), (6.2, 0.5), (6.2, 4.5), (3.8, 4.5)], "color": "green", "t": 0.45}],
        "labels": [{"text": "¿MÍA O TUYA?", "at": (5.0, 5.4), "t": 0.75, "color": "yellow"}],
        "link": ("A1", "A2"),
    },
}

PLAYS.update({
    "saque": {
        "desc": "Saque cruzado desde detrás de la línea de saque; el que saca sube a la red y su compañero ya espera en ella.",
        "players": [
            (0, {"A1": (L, A_NET), "A2": (7.0, 17.6), "B1": (2.4, 1.8), "B2": (R, B_NET)}),
            (0.4, {"A2": (7.0, 17.6)}),
            (0.85, {"A2": (R, A_NET)}),
        ],
        "ball": [(0.0, 7.0, 17.9, 0.9), (0.08, 7.0, 17.9, 0.0, 0.0), (0.18, 7.0, 17.8, 0.7, 0.2),
                 (0.5, 3.4, 5.0, 0.0, 0.9), (0.68, 2.6, 2.2, 0.9, 0.5)],
        "arrows": [{"from": (7.0, 17.6), "to": (R, A_NET), "t": 0.45}],
        "zones": [{"poly": [(0, 3.05), (5, 3.05), (5, 10), (0, 10)], "color": "green", "t": 0.15}],
        "labels": [{"text": "CRUZADO", "at": (2.5, 6.5), "t": 0.45, "color": "green"}],
        "secs": 2.6,
    },
    "resto_globo": {
        "desc": "Al resto, en vez de pegar fuerte, globo por encima del rival que está en la red.",
        "players": [
            (0, {"A1": (2.8, 18.4), "A2": (R, 16.6), "B1": (L, B_NET), "B2": (7.2, 2.4)}),
            (0.45, {"B2": (R, B_NET), "B1": (L, B_NET)}),
            (0.9, {"B1": (3.0, 1.6), "A1": (L, 14.6), "A2": (R, 14.6)}),
        ],
        "ball": [(0.0, 7.2, 2.6, 0.8), (0.22, 3.0, 15.0, 0.0, 0.9), (0.33, 2.9, 17.9, 0.8, 0.5),
                 (0.78, 2.8, 1.4, 0.0, 6.5), (0.86, 2.8, 0.6, 0.8, 0.5)],
        "labels": [{"text": "GLOBO", "at": (5.0, 8.5), "t": 0.4, "color": "yellow"}],
        "secs": 3.0,
    },
    "bandeja": {
        "desc": "Nos tiran un globo estando en la red: bandeja profunda a la esquina para no perder la red.",
        "players": [
            (0, _m(POS_A_NET, POS_B_BACK)),
            (0.2, _m(POS_A_NET, POS_B_BACK)),
            (0.45, {"A1": (2.8, 15.0)}),
            (0.9, {"A1": (L, A_NET)}),
        ],
        "ball": [(0.05, L, 1.9, 0.8), (0.48, 2.8, 15.2, 2.8, 4.5), (0.72, 8.8, 1.6, 0.0, 0.8), (0.82, 9.4, 0.3, 1.2, 0.4)],
        "zones": [{"poly": [(6.5, 0), (10, 0), (10, 3.05), (6.5, 3.05)], "color": "green", "t": 0.45}],
        "arrows": [{"from": (2.8, 15.0), "to": (L, A_NET), "t": 0.7}],
        "labels": [{"text": "BANDEJA", "at": (2.8, 16.6), "t": 0.45, "color": "yellow"}],
        "secs": 3.0,
    },
    "chiquita": {
        "desc": "Desde el fondo, bola lenta y baja a los pies del rival que está en la red, y avanzamos.",
        "players": [
            (0, _m({"A1": (L, 17.6), "A2": (R, 17.6)}, POS_B_NET)),
            (0.45, _m({"A1": (L, 17.6), "A2": (R, 17.6)})),
            (0.9, {"A1": (L, 14.4), "A2": (R, 14.4), "B1": (L, 7.8)}),
        ],
        "ball": [(0.0, L, 7.4, 1.0), (0.2, 3.0, 15.6, 0.0, 0.6), (0.34, 2.8, 17.3, 0.6, 0.4),
                 (0.72, 4.2, 8.4, 0.0, 0.8), (0.82, 4.0, 7.9, 0.2, 0.1)],
        "zones": [{"poly": [(1.5, 7.0), (6.5, 7.0), (6.5, 9.6), (1.5, 9.6)], "color": "green", "t": 0.5}],
        "arrows": [{"from": (L, 17.6), "to": (L, 14.4), "t": 0.6}, {"from": (R, 17.6), "to": (R, 14.4), "t": 0.6}],
        "labels": [{"text": "A LOS PIES", "at": (4.0, 5.6), "t": 0.6, "color": "green"}],
        "secs": 3.0,
    },
    "zonas_pareja": {
        "desc": "Cada jugador cubre su zona: la bola que va a tu lado es tuya; no le quites la bola a tu compañero.",
        "players": [
            (0, _m(POS_A_BACK, POS_B_NET)),
            (0.35, _m(POS_A_BACK, POS_B_NET)),
            (0.6, {"A1": (3.0, 17.4)}),
        ],
        "ball": [(0.05, R, 7.4, 1.1), (0.4, 3.2, 15.4, 0.0, 0.7), (0.58, 3.0, 17.2, 0.8, 0.4), (0.9, 5.0, 2.2, 0.0, 4.0)],
        "zones": [
            {"poly": [(0, 10.5), (4.8, 10.5), (4.8, 20), (0, 20)], "color": "green", "t": 0.05},
            {"poly": [(5.2, 10.5), (10, 10.5), (10, 20), (5.2, 20)], "color": "red", "t": 0.05},
        ],
        "labels": [{"text": "TU ZONA", "at": (2.4, 14.0), "t": 0.1, "color": "green"},
                   {"text": "SU ZONA", "at": (7.6, 14.0), "t": 0.1, "color": "red"}],
        "secs": 3.0,
    },
})

SECS = {"neutral_red": 2.6, "neutral_fondo": 2.6, "globo_y_subir": 3.2, "subir_juntos": 2.4,
        "subir_separados": 3.0, "globo_rival_bajar": 3.4, "cambio_de_lado": 3.4, "bajada_pared": 2.8,
        "bajada_pared_pies": 2.8, "bajada_pared_globo": 3.2, "globo_defensivo": 3.4, "globo_corto": 3.0,
        "volea_profunda": 2.4, "por_el_centro": 2.6}
for _k, _v in SECS.items():
    PLAYS[_k].setdefault("secs", _v)


def mirror_play(play):
    """Devuelve la jugada reflejada izquierda/derecha (para variar)."""
    def mx(p):
        return (10 - p[0], p[1])

    out = dict(play)
    out["players"] = [(t, {k: mx(v) for k, v in pos.items()}) for t, pos in play["players"]]
    out["ball"] = [(k[0], 10 - k[1]) + tuple(k[2:]) for k in play.get("ball", [])]
    out["arrows"] = [dict(a, **{"from": mx(a["from"]), "to": mx(a["to"])}) for a in play.get("arrows", [])]
    out["zones"] = [dict(z, poly=[mx(p) for p in z["poly"]]) for z in play.get("zones", [])]
    out["labels"] = [dict(lb, at=mx(lb["at"])) for lb in play.get("labels", [])]
    return out
