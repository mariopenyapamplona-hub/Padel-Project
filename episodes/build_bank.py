"""Fuente de los guiones. Ejecuta `python episodes/build_bank.py` para regenerar bank.json.

Series:
  P   = "Empieza en pádel"   (10 tips para principiantes)
  I   = "Nivel intermedio"   (10 tips)
  PRO = "Juega como un pro"  (lo que hacen los profesionales, aplicado a tu partido)

En "hook" y "headline", lo que va entre *asteriscos* sale resaltado en verde.
"""
import json
from pathlib import Path


def seg(play, text, headline="", mirror=False, labels=None):
    s = {"play": play, "text": text}
    if headline:
        s["headline"] = headline
    if mirror:
        s["mirror"] = True
    if labels:
        s["labels"] = labels
    return s


P = "Empieza en pádel"
I = "Nivel intermedio"
PRO = "Juega como un pro"

EPISODES = {
    # ------------------------------------------------------------ PRINCIPIANTE
    "P1": dict(series=P, slug="tip1-juega-al-centro", title="Tip 1 para empezar: juega al centro",
               hook="El tiro *más seguro* del pádel", description="Por qué el centro es tu mejor tiro",
               hashtags=["#padelprincipiantes", "#tipspadel"], segments=[
        seg("neutral_red", "¡Empezamos serie! Diez tips para principiantes, súper prácticos para tu partido de esta semana."),
        seg("por_el_centro", "Tip número uno: si no sabes dónde tirar, ¡al centro! Entre los dos rivales.", "Al *centro*"),
        seg("por_el_centro", "Aparece la duda: ¿mía o tuya? Y de la duda sale el error del rival.", "Provoca la *duda*", True),
        seg("por_el_centro", "Además, lejos de las paredes laterales, es casi imposible que la mandes fuera. ¡Pruébalo el próximo día!", "Menos *riesgo*"),
    ]),
    "P2": dict(series=P, slug="tip2-deja-pasar-la-bola", title="Tip 2 para empezar: deja que la bola pase a la pared",
               hook="Deja de *pelearte* con la pared", description="La pared es tu aliada, no tu enemiga",
               hashtags=["#padelprincipiantes", "#pared"], segments=[
        seg("neutral_fondo", "¿Te pones nervioso cuando la bola va hacia el cristal? Tip dos, y te va a cambiar el juego."),
        seg("bajada_pared_globo", "Déjala pasar. La pared te devuelve la bola más lenta y te da tiempo.", "Déjala *pasar*"),
        seg("bajada_pared_globo", "Colócate a un metro y medio del cristal, espera a que salga y devuelve con calma.", "A 1,5 m del *cristal*", True),
        seg("globo_y_subir", "Y si te sale un buen globo, ¡aprovecha y sube a la red con tu pareja!", "Y luego, *globo*"),
    ]),
    "P3": dict(series=P, slug="tip3-el-saque", title="Tip 3 para empezar: el saque",
               hook="El saque que *nunca* falla", description="Saque seguro y a la red",
               hashtags=["#padelprincipiantes", "#saque"], segments=[
        seg("saque", "Tip tres: el saque. No busques un saque potente, busca uno que entre siempre.", "Saque *seguro*"),
        seg("saque", "Cruzado, con efecto, y a la pared del rival. Así le cuesta atacarte.", "*Cruzado*", True),
        seg("saque", "Y en cuanto saques, sube a la red. Tu compañero ya te está esperando allí.", "Saca y *sube*"),
        seg("neutral_red", "Saque seguro y los dos en la red: empiezas el punto mandando tú.", "Tú *mandas*"),
    ]),
    "P4": dict(series=P, slug="tip4-subid-juntos", title="Tip 4 para empezar: subid y bajad juntos",
               hook="El error que *más puntos* regala", description="Nunca uno arriba y otro abajo",
               hashtags=["#padelprincipiantes", "#parejapadel"], segments=[
        seg("subir_separados", "Tip cuatro, y es el error más típico de los partidos de nivel inicial: uno arriba y otro abajo."),
        seg("subir_separados", "Se abre un hueco en diagonal y el rival solo tiene que meter la bola ahí.", "El *hueco*", True),
        seg("subir_juntos", "Imagina una cuerda que os une. Si uno sube, sube el otro. Si uno baja, baja el otro.", "Como con una *cuerda*"),
        seg("neutral_red", "Los dos o ninguno. Apúntatelo para tu próximo partido.", "Los dos o *ninguno*"),
    ]),
    "P5": dict(series=P, slug="tip5-tu-zona", title="Tip 5 para empezar: cada uno su zona",
               hook="¿Le *quitas* bolas a tu pareja?", description="Respeta tu zona y la de tu compañero",
               hashtags=["#padelprincipiantes", "#parejapadel"], segments=[
        seg("zonas_pareja", "Tip cinco. ¿Te lanzas a por todas las bolas, aunque vayan al lado de tu compañero?"),
        seg("zonas_pareja", "Cada uno tiene su zona. La bola que va a tu lado es tuya, la del otro lado es suya.", "*Tu* zona"),
        seg("zonas_pareja", "Si le quitas la bola, dejas tu lado vacío y desordenas a la pareja.", "No dejes tu lado *vacío*", True),
        seg("por_el_centro", "¿Y las del centro? Normalmente, para quien tenga el drive en el centro. Habladlo antes del partido.", "El centro, *pactadlo*"),
    ]),
    "P6": dict(series=P, slug="tip6-el-globo", title="Tip 6 para empezar: el globo",
               hook="Tu *mejor amigo* en la pista", description="El globo te saca de cualquier apuro",
               hashtags=["#padelprincipiantes", "#globo"], segments=[
        seg("neutral_fondo", "Tip seis. Si los rivales están en la red y tú en el fondo, ¿qué haces?"),
        seg("globo_y_subir", "¡Globo! Por encima de ellos, alto y profundo. Les obliga a darse la vuelta.", "*Globo*"),
        seg("globo_y_subir", "Y mientras corren hacia atrás, vosotros subís juntos a la red.", "Y *subís*", True),
        seg("globo_defensivo", "Cuando estés en apuros, un globo alto te da tiempo para colocarte. Es tu salvavidas.", "Tu *salvavidas*"),
    ]),
    "P7": dict(series=P, slug="tip7-volea-profunda", title="Tip 7 para empezar: la volea profunda",
               hook="Cómo *no perder* la red", description="Volea al fondo y quédate arriba",
               hashtags=["#padelprincipiantes", "#volea"], segments=[
        seg("neutral_red", "Tip siete. Ya estás en la red, ¡bien! Ahora no la regales."),
        seg("volea_profunda", "La volea, al fondo de la pista rival. Así no pueden dar ni un paso adelante.", "Volea *profunda*"),
        seg("volea_profunda", "No busques ganar el punto con cada volea. Busca que la siguiente bola sea más fácil.", "*Construye* el punto", True),
        seg("por_el_centro", "Y si dudas, profunda y al centro. Combinación ganadora.", "Profunda y al *centro*"),
    ]),
    "P8": dict(series=P, slug="tip8-habla-con-tu-pareja", title="Tip 8 para empezar: habla con tu pareja",
               hook="Las *3 palabras* que ganan puntos", description="Mía, tuya y cambio",
               hashtags=["#padelprincipiantes", "#comunicacion"], segments=[
        seg("por_el_centro", "Tip ocho. ¿Cuántas veces os habéis quedado mirando una bola que pasa entre los dos?"),
        seg("por_el_centro", "Primera palabra: ¡mía! Segunda: ¡tuya! Dilas antes de que llegue la bola.", "*Mía* / *tuya*", True),
        seg("cambio_de_lado", "Tercera: ¡cambio! Cuando os pasan con un globo y cruzáis de lado.", "*¡Cambio!*"),
        seg("neutral_red", "Tres palabras y cero choques. Pruébalo en tu próximo partido.", "Cero *choques*"),
    ]),
    "P9": dict(series=P, slug="tip9-paciencia", title="Tip 9 para empezar: la paciencia",
               hook="Deja de *pegarle fuerte* a todo", description="La paciencia gana partidos",
               hashtags=["#padelprincipiantes", "#errorespadel"], segments=[
        seg("globo_corto", "Tip nueve. Si le pegas fuerte a todo desde el fondo, la bola vuelve más rápida... o te rematan."),
        seg("neutral_fondo", "Desde el fondo no se gana el punto, se prepara. Bolas tranquilas y seguras.", "El fondo *prepara*"),
        seg("globo_defensivo", "Espera a tener una bola cómoda y entonces juega un buen globo.", "Espera tu *momento*", True),
        seg("globo_y_subir", "Y con ese globo, a la red. Ahí es donde se ganan los puntos.", "Y a la *red*"),
    ]),
    "P10": dict(series=P, slug="tip10-resumen", title="Tip 10 para empezar: el resumen final",
                hook="*10 tips* en 30 segundos", description="Resumen de los 10 tips para empezar",
                hashtags=["#padelprincipiantes", "#resumen"], segments=[
        seg("neutral_red", "Último de la serie: los diez tips en treinta segundos. ¡Guárdalo!"),
        seg("por_el_centro", "Al centro, deja pasar la bola a la pared y saque seguro.", "Centro · pared · *saque*"),
        seg("subir_juntos", "Subid y bajad juntos, respeta tu zona y usa el globo.", "Juntos · zona · *globo*"),
        seg("volea_profunda", "Volea profunda, habla con tu pareja y paciencia. ¡Ya estás listo para el nivel intermedio!", "Volea · habla · *paciencia*"),
    ]),
    # ------------------------------------------------------------ INTERMEDIO
    "I1": dict(series=I, slug="intermedio1-resto-con-globo", title="Tip 1 de nivel intermedio: el resto con globo",
               hook="El resto que *descoloca* al rival", description="Resta con globo y gana la red",
               hashtags=["#padelintermedio", "#resto"], segments=[
        seg("neutral_red", "¡Nueva serie! Diez tips de nivel intermedio. Prácticos, para aplicar ya."),
        seg("resto_globo", "Tip uno: al resto, el rival que saca quiere subir a la red. No le pegues fuerte.", "No le pegues *fuerte*"),
        seg("resto_globo", "Juega un globo por encima del que está en la red. Les rompes el plan.", "Resto con *globo*", True),
        seg("resto_globo", "Si el globo es bueno, avanzáis vosotros. El punto acaba de cambiar de dueño.", "Cambia de *dueño*"),
    ]),
    "I2": dict(series=I, slug="intermedio2-bandeja", title="Tip 2 de nivel intermedio: la bandeja",
               hook="Deja de *rematar* todos los globos", description="La bandeja te mantiene en la red",
               hashtags=["#padelintermedio", "#bandeja"], segments=[
        seg("bandeja", "Tip dos. Te tiran un globo y lo rematas con todo... y la bola vuelve. ¿Te suena?"),
        seg("bandeja", "Si el globo no es fácil, juega una bandeja: controlada y profunda, a la esquina.", "*Bandeja* a la esquina"),
        seg("bandeja", "No buscas ganar el punto, buscas seguir en la red. Y en el pádel, quien tiene la red, manda.", "Sigue en la *red*", True),
        seg("neutral_red", "Remata solo los globos cortos. El resto, bandeja.", "Remate solo si es *corto*"),
    ]),
    "I3": dict(series=I, slug="intermedio3-bajada-a-los-pies", title="Tip 3 de nivel intermedio: bajada de pared a los pies",
               hook="La bajada de pared que *sí* funciona", description="Dirección antes que potencia",
               hashtags=["#padelintermedio", "#bajadadepared"], segments=[
        seg("bajada_pared", "Tip tres. Haces una bajada de pared potentísima y el rival te la volea sin despeinarse."),
        seg("bajada_pared_pies", "La dirección importa más que la fuerza. Busca los pies del rival de la red.", "A los *pies*"),
        seg("bajada_pared_pies", "Una bola baja le obliga a levantarla, y esa bola levantada es tuya.", "Le obligas a *subirla*", True),
        seg("subir_juntos", "Y cuando la levante, aprovecha para subir a la red con tu pareja.", "Y *subís*"),
    ]),
    "I4": dict(series=I, slug="intermedio4-bajada-o-globo", title="Tip 4 de nivel intermedio: bajada o globo",
               hook="¿Atacar o *defender*? Así se decide", description="No todas las bolas de pared se atacan",
               hashtags=["#padelintermedio", "#bajadadepared", "#globo"], segments=[
        seg("bajada_pared_globo", "Tip cuatro. No todas las bolas que salen de la pared se pueden atacar."),
        seg("bajada_pared", "Si sale alta, por encima del hombro: bajada de pared.", "Alta: *ataca*"),
        seg("bajada_pared_globo", "Si sale baja o pegada al cristal, no la fuerces. Globo y a otra cosa.", "Baja: *globo*", True),
        seg("globo_y_subir", "Elegir bien este golpe te ahorra muchísimos errores no forzados.", "Elige *bien*"),
    ]),
    "I5": dict(series=I, slug="intermedio5-la-chiquita", title="Tip 5 de nivel intermedio: la chiquita",
               hook="El golpe *lento* que te da la red", description="La chiquita: bola lenta a los pies",
               hashtags=["#padelintermedio", "#chiquita"], segments=[
        seg("neutral_fondo", "Tip cinco. Los rivales están en la red y no hay manera de sacarlos. Toca la chiquita."),
        seg("chiquita", "Una bola lenta y baja, que caiga a los pies del rival de la red.", "*Chiquita*"),
        seg("chiquita", "Tiene que golpear hacia arriba, sin fuerza. Y vosotros avanzáis.", "Y *avanzáis*", True),
        seg("subir_juntos", "Lenta no significa fácil para el rival. Muchas veces es lo contrario.", "Lenta pero *letal*"),
    ]),
    "I6": dict(series=I, slug="intermedio6-cambio-de-lado", title="Tip 6 de nivel intermedio: el cambio de lado",
               hook="Te pasan con un globo: *¿quién va?*", description="El compañero cruza, tú cambias de lado",
               hashtags=["#padelintermedio", "#parejapadel"], segments=[
        seg("neutral_red", "Tip seis. Te pasan con un globo por encima y estás de espaldas a la bola."),
        seg("cambio_de_lado", "Va tu compañero, que la ve de frente. Cruza en diagonal a por ella.", "Cruza el *compañero*"),
        seg("cambio_de_lado", "Y tú cambias de lado para cubrir su hueco. ¡Gritad cambio!", "*¡Cambio!*", True),
        seg("globo_rival_bajar", "Así nunca dejáis media pista vacía.", "Sin *huecos*"),
    ]),
    "I7": dict(series=I, slug="intermedio7-globo-perfecto", title="Tip 7 de nivel intermedio: el globo perfecto",
               hook="Por qué tus globos *no funcionan*", description="Profundo y, en la duda, cruzado",
               hashtags=["#padelintermedio", "#globo"], segments=[
        seg("globo_corto", "Tip siete. Un globo corto es un regalo: el rival remata sin moverse."),
        seg("globo_y_subir", "Que bote cerca del fondo, a uno o dos metros del cristal.", "*Profundo*"),
        seg("globo_y_subir", "Si dudas, cruzado: recorre más pista y tienes más margen.", "En la duda, *cruzado*", True),
        seg("neutral_red", "Y si pasa al rival, ya sabes: subid juntos.", "Y *subid*"),
    ]),
    "I8": dict(series=I, slug="intermedio8-bajar-de-la-red", title="Tip 8 de nivel intermedio: bajar de la red",
               hook="Bajar de la red *también* se entrena", description="Cuándo y cómo bajar",
               hashtags=["#padelintermedio", "#red"], segments=[
        seg("neutral_red", "Tip ocho. Estás en la red y el rival te pasa con un buen globo."),
        seg("globo_rival_bajar", "No te empeñes en quedarte. Bajad los dos juntos al fondo.", "Bajad *juntos*"),
        seg("globo_rival_bajar", "Deja botar, espera la pared y devuelve con calma.", "Deja *botar*", True),
        seg("globo_y_subir", "Con el siguiente buen globo, volvéis a subir. El pádel es subir y bajar.", "Subir y *bajar*"),
    ]),
    "I9": dict(series=I, slug="intermedio9-castiga-la-diagonal", title="Tip 9 de nivel intermedio: castiga la diagonal",
               hook="Los rivales se *separan*: castígalo", description="Ataca el hueco diagonal",
               hashtags=["#padelintermedio", "#tacticas"], segments=[
        seg("subir_separados", "Tip nueve. Fíjate en los rivales: muchas veces uno sube y el otro se queda atrás."),
        seg("subir_separados", "Entre los dos queda un hueco en diagonal. Esa es tu bola.", "El hueco *diagonal*", True),
        seg("subir_separados", "Ni al de la red ni al del fondo: justo en medio, donde no llega ninguno.", "Justo en *medio*"),
        seg("subir_juntos", "Y vosotros, siempre juntos, para que no os lo hagan a vosotros.", "Vosotros, *juntos*"),
    ]),
    "I10": dict(series=I, slug="intermedio10-resumen", title="Tip 10 de nivel intermedio: el resumen",
                hook="*Nivel intermedio* en 30 segundos", description="Resumen de los 10 tips de nivel intermedio",
                hashtags=["#padelintermedio", "#resumen"], segments=[
        seg("neutral_red", "Resumen de la serie de nivel intermedio. ¡Guárdalo para tu próximo partido!"),
        seg("resto_globo", "Resto con globo, bandeja para seguir en la red y bajada de pared a los pies.", "Resto · bandeja · *pared*"),
        seg("chiquita", "Chiquita para avanzar, cambio de lado y globos profundos.", "Chiquita · cambio · *globo*"),
        seg("subir_separados", "Bajad juntos y castigad la diagonal del rival. ¡A por el siguiente nivel!", "Juntos · *diagonal*"),
    ]),
    # ------------------------------------------------------------ PROS
    "PRO1": dict(series=PRO, slug="pro-defender-como-tapia", title="Juega como un pro: defender con globos",
                 hook="Defiende como *Agustín Tapia*", description="La defensa con globo de los profesionales",
                 hashtags=["#juegacomounpro", "#agustintapia", "#globo"], segments=[
        seg("neutral_fondo", "¿Has visto defender a Agustín Tapia? Saca bolas imposibles. Pero el secreto es muy simple."),
        seg("globo_defensivo", "Cuando le atacan, no se precipita: globo alto para volver a empezar el punto.", "Globo *alto*"),
        seg("globo_defensivo", "Ese globo obliga al rival a retroceder, y él aprovecha para colocarse.", "Gana *tiempo*", True),
        seg("globo_y_subir", "Tú no necesitas sus reflejos. Con el globo alto ya defiendes mucho mejor.", "Tú también *puedes*"),
    ]),
    "PRO2": dict(series=PRO, slug="pro-bandeja-como-coello", title="Juega como un pro: la bandeja",
                 hook="Lo que *Arturo Coello* no hace con cada globo", description="Hasta los que más rematan juegan bandeja",
                 hashtags=["#juegacomounpro", "#arturocoello", "#bandeja"], segments=[
        seg("bandeja", "Arturo Coello remata fortísimo. Y aun así, no remata todos los globos."),
        seg("bandeja", "Muchas veces elige una bandeja controlada, para no perder la red.", "*Bandeja*"),
        seg("bandeja", "Si hasta los profesionales se controlan, imagínate lo útil que es para ti.", "Control > *fuerza*", True),
        seg("volea_profunda", "Bandeja profunda, volea profunda, y el punto llega solo.", "Profundidad"),
    ]),
    "PRO3": dict(series=PRO, slug="pro-paciencia-como-chingotto", title="Juega como un pro: la paciencia",
                 hook="La *paciencia* de Fede Chingotto", description="Defender con paciencia como los pros",
                 hashtags=["#juegacomounpro", "#chingotto", "#defensa"], segments=[
        seg("neutral_fondo", "Fede Chingotto no es de los más altos del circuito, y gana muchísimos puntos desde el fondo."),
        seg("bajada_pared_globo", "¿Cómo? Paciencia. Deja pasar la bola, usa la pared y devuelve una más.", "Una *más*"),
        seg("globo_defensivo", "Espera el error del rival o una bola cómoda para atacar.", "Espera tu *bola*", True),
        seg("bajada_pared", "Y cuando llega la bola alta, entonces sí: ¡a atacar!", "Entonces, *ataca*"),
    ]),
    "PRO4": dict(series=PRO, slug="pro-ataque-como-lebron", title="Juega como un pro: atacar la bola alta",
                 hook="La mentalidad de *Juan Lebrón*", description="Cada bola alta es una oportunidad",
                 hashtags=["#juegacomounpro", "#juanlebron", "#bajadadepared"], segments=[
        seg("neutral_fondo", "Juan Lebrón es famoso por su agresividad. Cada bola alta es una oportunidad para atacar."),
        seg("bajada_pared", "Desde el fondo, esa bola alta que sale de la pared se ataca: bajada de pared.", "Bola alta: *ataca*"),
        seg("bajada_pared_pies", "Pero fíjate: ataca con dirección. A los pies o al centro.", "Con *dirección*", True),
        seg("subir_juntos", "Ataque con cabeza y, después, a la red con tu compañero.", "Y a la *red*"),
    ]),
    "PRO5": dict(series=PRO, slug="pro-subir-como-galan", title="Juega como un pro: subir juntos a la red",
                 hook="Míralos subir: *siempre a la vez*", description="Las parejas profesionales se mueven juntas",
                 hashtags=["#juegacomounpro", "#alegalan", "#red"], segments=[
        seg("subir_juntos", "Fíjate en Ale Galán y su compañero en cualquier partido: suben y bajan a la vez."),
        seg("subir_juntos", "Nunca uno arriba y otro abajo. Se mueven como si fueran un solo jugador.", "*Un solo* jugador"),
        seg("subir_separados", "Si en tu partido uno se queda atrás, el hueco en diagonal os va a costar puntos.", "Si no, *hueco*", True),
        seg("neutral_red", "Copia esto el próximo día. Es gratis y funciona.", "*Cópialo*"),
    ]),
    "PRO6": dict(series=PRO, slug="pro-comunicacion", title="Juega como un pro: la comunicación",
                 hook="Lo que hacen *todos* los profesionales", description="Hablar en cada punto",
                 hashtags=["#juegacomounpro", "#comunicacion"], segments=[
        seg("por_el_centro", "Pon cualquier partido del circuito profesional y fíjate en una cosa: hablan en cada punto."),
        seg("por_el_centro", "Mía, tuya, cambio, sube, baja. Todo el rato.", "Hablan *siempre*", True),
        seg("cambio_de_lado", "Por eso casi nunca se chocan ni se quedan mirando una bola.", "Cero *dudas*"),
        seg("neutral_red", "Hablar no cuesta nada. Y en tu partido de esta semana, puede darte el set.", "Gana el *set*"),
    ]),
}

ORDER = ["P1", "I1", "P2", "PRO1", "I2", "P3", "I3", "PRO2", "P4", "I4", "P5", "PRO3", "I5",
         "P6", "I6", "PRO4", "P7", "I7", "P8", "PRO5", "I8", "P9", "I9", "PRO6", "P10", "I10"]


def build():
    out = []
    for key in ORDER:
        ep = dict(EPISODES[key])
        if key.startswith("PRO"):
            ep["part"] = f"#{key[3:]}"
        else:
            ep["part"] = f"Tip {key[1:]}/10"
        out.append(ep)
    assert len(out) == len(set(e["slug"] for e in out))
    path = Path(__file__).with_name("bank.json")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out)} episodios -> {path}")


if __name__ == "__main__":
    build()
