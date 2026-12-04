import pygame
import math 
import random
import os
from itertools import combinations

# Inicializar Pygame
pygame.init()

# Configurar la pantalla
ancho = 1120
alto = 700
pantalla = pygame.display.set_mode((ancho, alto))
pygame.display.set_caption("Caza al Wumpus - IA explicable")

# Fuentes
fuente_grande = pygame.font.SysFont("Arial", 36, bold=True)
fuente_pequeña = pygame.font.SysFont("Arial", 20)
fuente_panel = pygame.font.SysFont("Arial", 14)

# Colores básicos (para textos o círculos cuando no hay imagen)
BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
GRIS = (100, 100, 100)

class Grafo:
    def __init__(self):
        self.nodos = 20
        self.adyacencias = {i: [] for i in range(self.nodos)}
        self.posiciones = {}
        self.crear_dodecaedro()
        self.calcular_posiciones(ancho // 2 - 110, alto // 2 + 20)
        
    def agregar_arista(self, u, v):
        # Es un grafo no dirigido, la arista va en ambas direcciones
        if v not in self.adyacencias[u]:
            self.adyacencias[u].append(v)
        if u not in self.adyacencias[v]:
            self.adyacencias[v].append(u)
            
    def crear_dodecaedro(self):
        # Capa 1
        for i in range(5): self.agregar_arista(i, (i+1)%5)
        # Capa 1 a 2
        for i in range(5): self.agregar_arista(i, 5+i)
        # Capa 2 a 3
        for i in range(5):
            self.agregar_arista(5+i, 10 + i)
            self.agregar_arista(5+i, 10 + (i-1)%5)
        # Capa 3 a 4
        for i in range(5): self.agregar_arista(10+i, 15+i)
        # Capa 4
        for i in range(5): self.agregar_arista(15+i, 15+(i+1)%5)
        
    def calcular_posiciones(self, cx, cy):
        for i in range(5):
            ang = math.radians(-90 + i * 72)
            self.posiciones[i] = (cx + 40 * math.cos(ang), cy + 40 * math.sin(ang))
        for i in range(5):
            ang = math.radians(-90 + i * 72)
            self.posiciones[5+i] = (cx + 100 * math.cos(ang), cy + 100 * math.sin(ang))
        for i in range(5):
            ang = math.radians(-90 + 36 + i * 72)
            self.posiciones[10+i] = (cx + 180 * math.cos(ang), cy + 180 * math.sin(ang))
        for i in range(5):
            ang = math.radians(-90 + 36 + i * 72)
            self.posiciones[15+i] = (cx + 250 * math.cos(ang), cy + 250 * math.sin(ang))

class AgenteCazador:
    """Agente que aprende del olor, la brisa y los aleteos observados."""
    def __init__(self, grafo):
        self.grafo = grafo
        self.visitadas = set()
        self.observaciones = {}
        self.murcielagos_confirmados = set()
        self.wumpus_posibles = set()
        self.pozos_posibles = set()
        self.murcielagos_posibles = set()
        self.configuraciones_pozos = []
        self.configuraciones_murcielagos = []

    def observar(self, sala, pistas):
        self.visitadas.add(sala)
        self.observaciones[sala] = {
            "wumpus": any("Wumpus cerca" in pista for pista in pistas),
            "pozo": any("Pozo cerca" in pista for pista in pistas),
            "murcielago": any("Murciélagos cerca" in pista for pista in pistas),
        }
        self._actualizar_creencias()

    def confirmar_murcielago(self, sala):
        """El traslado del murciélago revela esa sala como su guarida."""
        self.murcielagos_confirmados.add(sala)
        self._actualizar_creencias()

    def _configuraciones_hazard(self, tipo, cantidad, fijos=()):
        fijos = set(fijos)
        bloqueadas = self.murcielagos_confirmados if tipo != "murcielago" else set()
        libres = [
            nodo for nodo in range(self.grafo.nodos)
            if nodo not in self.visitadas and nodo not in fijos and nodo not in bloqueadas
        ]
        restantes = cantidad - len(fijos)
        if restantes < 0 or restantes > len(libres):
            return []

        validas = []
        for seleccion in combinations(libres, restantes):
            ubicaciones = fijos | set(seleccion)
            consistente = True
            for sala, percepcion in self.observaciones.items():
                detecto = bool(set(self.grafo.adyacencias[sala]) & ubicaciones)
                if detecto != percepcion[tipo]:
                    consistente = False
                    break
            if consistente:
                validas.append(ubicaciones)

        # Ante datos incompatibles, conserva todas las posibilidades restantes;
        # así el agente sigue siendo prudente y la bitácora muestra la duda.
        if not validas:
            validas = [fijos | set(seleccion) for seleccion in combinations(libres, restantes)]
        return validas

    def _actualizar_creencias(self):
        disponibles = set(range(self.grafo.nodos)) - self.visitadas - self.murcielagos_confirmados
        posibles_wumpus = set(disponibles)
        for sala, percepcion in self.observaciones.items():
            vecinos = set(self.grafo.adyacencias[sala])
            if percepcion["wumpus"]:
                posibles_wumpus &= vecinos
            else:
                posibles_wumpus -= vecinos
        self.wumpus_posibles = posibles_wumpus

        self.configuraciones_pozos = self._configuraciones_hazard("pozo", 2)
        self.configuraciones_murcielagos = self._configuraciones_hazard(
            "murcielago", 2, self.murcielagos_confirmados
        )
        self.pozos_posibles = set().union(*self.configuraciones_pozos) if self.configuraciones_pozos else set()
        self.murcielagos_posibles = (
            set().union(*self.configuraciones_murcielagos)
            if self.configuraciones_murcielagos else set()
        )

    def riesgo(self, sala):
        if sala in self.visitadas:
            return 0.0
        prob_wumpus = 1 / len(self.wumpus_posibles) if sala in self.wumpus_posibles and self.wumpus_posibles else 0
        prob_pozo = (
            sum(sala in config for config in self.configuraciones_pozos) / len(self.configuraciones_pozos)
            if self.configuraciones_pozos else 0
        )
        prob_murcielago = (
            sum(sala in config for config in self.configuraciones_murcielagos) / len(self.configuraciones_murcielagos)
            if self.configuraciones_murcielagos else 0
        )
        return min(1.0, prob_wumpus + prob_pozo + prob_murcielago)

    def salas_seguras(self):
        no_visitadas = set(range(self.grafo.nodos)) - self.visitadas
        inseguras = self.wumpus_posibles | self.pozos_posibles | self.murcielagos_posibles
        return self.visitadas | (no_visitadas - inseguras)

    def _ruta_hasta(self, inicio, objetivos, transitables):
        objetivos = set(objetivos)
        if inicio in objetivos:
            return []
        pendientes = [inicio]
        anterior = {inicio: None}
        encontrado = None
        while pendientes:
            actual = pendientes.pop(0)
            for vecino in self.grafo.adyacencias[actual]:
                if vecino in anterior or (vecino not in transitables and vecino not in objetivos):
                    continue
                anterior[vecino] = actual
                if vecino in objetivos:
                    encontrado = vecino
                    pendientes.clear()
                    break
                pendientes.append(vecino)
        if encontrado is None:
            return None
        ruta = []
        while encontrado != inicio:
            ruta.append(encontrado)
            encontrado = anterior[encontrado]
        ruta.reverse()
        return ruta

    def _ganancia_olor(self, sala):
        total = len(self.wumpus_posibles)
        if total < 2:
            return 0.0
        vecinos = set(self.grafo.adyacencias[sala])
        positivos = len(self.wumpus_posibles & vecinos)
        negativos = total - positivos
        if positivos == 0 or negativos == 0:
            return 0.0
        p = positivos / total
        return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))

    def decidir(self, posicion):
        seguras = self.salas_seguras()
        vecinos = set(self.grafo.adyacencias[posicion])

        # Solo dispara cuando el olor y las observaciones dejan un único Wumpus.
        if len(self.wumpus_posibles) == 1:
            wumpus = next(iter(self.wumpus_posibles))
            if wumpus in vecinos:
                return {
                    "tipo": "disparar", "objetivo": wumpus, "ruta": [posicion],
                    "razon": f"Las pistas dejan una sola ubicación posible: sala {wumpus}, vecina a la sala actual.",
                }
            posiciones_disparo = set(self.grafo.adyacencias[wumpus]) & seguras
            ruta = self._ruta_hasta(posicion, posiciones_disparo, seguras)
            if ruta:
                return {
                    "tipo": "mover", "objetivo": ruta[-1], "ruta": [posicion] + ruta,
                    "razon": f"El Wumpus queda confirmado en {wumpus}; sigo la ruta segura hasta una sala vecina.",
                }

        # Explora primero una sala que las observaciones prueban segura.
        por_explorar = seguras - self.visitadas
        ruta = self._ruta_hasta(posicion, por_explorar, seguras)
        if ruta:
            return {
                "tipo": "mover", "objetivo": ruta[-1], "ruta": [posicion] + ruta,
                "razon": f"La sala {ruta[-1]} no aparece en ninguna hipótesis de peligro; la exploro sin asumir que conozco el mapa.",
            }

        # Si no quedan salas demostrablemente seguras, elige la frontera de menor riesgo.
        alcanzables = {posicion: []}
        pendientes = [posicion]
        while pendientes:
            actual = pendientes.pop(0)
            for vecino in self.grafo.adyacencias[actual]:
                if vecino in seguras and vecino not in alcanzables:
                    alcanzables[vecino] = alcanzables[actual] + [vecino]
                    pendientes.append(vecino)

        fronteras = []
        for origen, camino in alcanzables.items():
            for vecino in self.grafo.adyacencias[origen]:
                if vecino in seguras or vecino in self.visitadas:
                    continue
                ganancia = self._ganancia_olor(vecino)
                riesgo = self.riesgo(vecino)
                fronteras.append((riesgo - 0.08 * ganancia, len(camino), -ganancia, vecino, camino))

        if fronteras:
            _, _, _, objetivo, camino = min(fronteras)
            if camino:
                siguiente = camino[0]
                ruta_visible = [posicion] + camino + [objetivo]
                return {
                    "tipo": "mover", "objetivo": objetivo, "ruta": ruta_visible,
                    "razon": f"No hay otra sala segura conocida. Exploro {objetivo}: riesgo estimado {self.riesgo(objetivo):.0%}; puede aportar una pista nueva.",
                }
            return {
                "tipo": "mover", "objetivo": objetivo, "ruta": [posicion, objetivo],
                "razon": f"No quedan destinos probadamente seguros. Elijo la frontera {objetivo}, con riesgo estimado {self.riesgo(objetivo):.0%} y valor informativo.",
            }

        candidatos_disparo = self.wumpus_posibles & vecinos
        if candidatos_disparo:
            candidato = min(candidatos_disparo)
            return {
                "tipo": "disparar", "objetivo": candidato, "ruta": [posicion],
                "razon": f"No queda una ruta de exploración; disparo al candidato vecino {candidato} con mayor probabilidad disponible.",
            }
        return {
            "tipo": "esperar", "objetivo": posicion, "ruta": [posicion],
            "razon": "No hay una sala nueva alcanzable con la información actual.",
        }


def obtener_pistas(grafo, sala, wumpus, pozos, murcielagos):
    """Traduce el entorno a las tres percepciones que recibe el jugador."""
    pistas = []
    for vecino in grafo.adyacencias[sala]:
        if vecino == wumpus:
            pistas.append("Hueles algo terrible. (Wumpus cerca)")
        if vecino in pozos:
            pistas.append("Sientes una brisa fría. (Pozo cerca)")
        if vecino in murcielagos:
            pistas.append("Escuchas aleteos. (Murciélagos cerca)")
    return pistas


def tablero_resoluble_por_percepciones(grafo, inicio, wumpus, pozos, murcielagos):
    """Valida el nivel ejecutando el agente solo con sus percepciones."""
    agente = AgenteCazador(grafo)
    posicion = inicio
    for _ in range(40):
        agente.observar(
            posicion, obtener_pistas(grafo, posicion, wumpus, pozos, murcielagos)
        )
        decision = agente.decidir(posicion)
        if decision["tipo"] == "disparar":
            return decision["objetivo"] == wumpus
        if decision["tipo"] != "mover":
            return False

        siguiente = decision["ruta"][1] if len(decision["ruta"]) > 1 else decision["objetivo"]
        # El nivel se acepta solo si la política puede ganar sin morir ni ser
        # trasladada por murciélagos durante su recorrido planeado.
        if siguiente == wumpus or siguiente in pozos or siguiente in murcielagos:
            return False
        posicion = siguiente
    return False


class Juego:
    def __init__(self):
        self.grafo = Grafo()
        self.reiniciar()
        
    def reiniciar(self):
        self.estado = "jugando" # jugando, victoria, derrota
        self.mensaje = "Explorando la cueva..."
        self.disparos = 1 # Solo 1 disparo
        self.ia_activa = False
        self.ia_objetivo = None
        self.ia_candidatos = []
        self.ia_pozos_probables = []
        self.ia_murcielagos_probables = []
        self.ia_salas_seguras = set()
        self.ia_ruta_actual = []
        self.ia_decision = "Pulsa A para comenzar a explorar."
        self.ia_razon = "La IA esperará pistas de las salas que visite."
        self.ia_historial = []

        # Se conservan solo mapas que este agente puede resolver usando pistas.
        intentos = 0
        while True:
            nodos = list(range(20))
            random.shuffle(nodos)
            inicio = nodos.pop()
            wumpus = nodos.pop()
            pozos = [nodos.pop(), nodos.pop()]
            murcielagos = [nodos.pop(), nodos.pop()]
            if tablero_resoluble_por_percepciones(
                self.grafo, inicio, wumpus, pozos, murcielagos
            ):
                self.jugador = inicio
                self.wumpus = wumpus
                self.pozos = pozos
                self.murcielagos = murcielagos
                break
            intentos += 1
            if intentos % 50 == 0:
                pygame.event.pump()
                pantalla.fill(NEGRO)
                texto = fuente_pequeña.render(
                    f"Preparando una cueva resoluble... mapas analizados: {intentos}",
                    True, BLANCO
                )
                pantalla.blit(texto, (30, 30))
                pygame.display.flip()
        
        self.actualizar_pistas()
        self.agente = AgenteCazador(self.grafo)
        self.agente.observar(self.jugador, self.pistas)
        self.sincronizar_creencias_ia()

    def sincronizar_creencias_ia(self):
        self.ia_candidatos = sorted(self.agente.wumpus_posibles)
        self.ia_pozos_probables = sorted(self.agente.pozos_posibles)
        self.ia_murcielagos_probables = sorted(self.agente.murcielagos_posibles)
        self.ia_salas_seguras = self.agente.salas_seguras()

    def paso_ia(self):
        """Decide solo con las pistas reunidas en las salas visitadas."""
        if self.estado != "jugando" or not self.ia_activa:
            return

        self.agente.observar(self.jugador, self.pistas)
        decision = self.agente.decidir(self.jugador)
        self.sincronizar_creencias_ia()
        self.ia_objetivo = decision["objetivo"]
        self.ia_ruta_actual = decision["ruta"]
        if decision["tipo"] == "mover":
            siguiente = decision["ruta"][1] if len(decision["ruta"]) > 1 else decision["objetivo"]
            self.ia_decision = f"Mover {self.jugador} → {siguiente}; meta {decision['objetivo']}."
        else:
            self.ia_decision = f"{decision['tipo'].capitalize()}: sala {decision['objetivo']}."
        self.ia_razon = decision["razon"]
        percepcion_actual = self.agente.observaciones.get(self.jugador, {})
        olor = "+" if percepcion_actual.get("wumpus", False) else "−"
        brisa = "+" if percepcion_actual.get("pozo", False) else "−"
        aleteos = "+" if percepcion_actual.get("murcielago", False) else "−"
        wumpus_resumen = ", ".join(map(str, self.ia_candidatos[:5]))
        if len(self.ia_candidatos) > 5:
            wumpus_resumen += ", …"
        accion_corta = self.ia_decision.replace("Mover ", "M ").replace("Disparar: ", "D ")
        self.ia_historial.append(
            f"{accion_corta} | O{olor} B{brisa} A{aleteos} | W: {wumpus_resumen or 'ninguno'}"
        )

        if decision["tipo"] == "disparar":
            self.disparar(decision["objetivo"])
            if self.estado != "jugando":
                self.ia_activa = False
        elif decision["tipo"] == "mover":
            objetivo = decision["objetivo"]
            anterior = self.jugador
            siguiente = decision["ruta"][1] if len(decision["ruta"]) > 1 else objetivo
            self.mover(siguiente)
            if self.estado == "jugando":
                self.mensaje = f"La IA pasó de la sala {anterior} a la {self.jugador}; ahora revisa sus pistas."
            else:
                self.ia_activa = False
        else:
            self.ia_activa = False
            self.mensaje = "La IA se detuvo: no encontró otra decisión con sus pistas actuales."


    def actualizar_pistas(self):
        self.pistas = obtener_pistas(
            self.grafo, self.jugador, self.wumpus, self.pozos, self.murcielagos
        )
                
    def mover(self, nodo):
        if self.estado != "jugando": return
        if nodo not in self.grafo.adyacencias[self.jugador]: return
        
        self.jugador = nodo
        self.verificar_habitacion()
        if self.estado == "jugando" and hasattr(self, "agente"):
            if self.jugador != nodo:
                self.agente.confirmar_murcielago(nodo)
            self.agente.observar(self.jugador, self.pistas)
            self.sincronizar_creencias_ia()
        
    def disparar(self, nodo):
        if self.estado != "jugando": return
        if self.disparos <= 0: return
        if nodo not in self.grafo.adyacencias[self.jugador]: return
        
        self.disparos -= 1
        if nodo == self.wumpus:
            self.estado = "victoria"
            self.mensaje = "¡Le diste al Wumpus! ¡Has ganado!"
        else:
            self.estado = "derrota"
            self.mensaje = "Fallaste. El Wumpus te escuchó. Game Over."
            
        self.actualizar_pistas()
        
    def verificar_habitacion(self):
        if self.jugador == self.wumpus:
            self.estado = "derrota"
            self.mensaje = "¡El Wumpus te ha comido!"
        elif self.jugador in self.pozos:
            self.estado = "derrota"
            self.mensaje = "¡Caíste en un pozo sin fondo!"
        elif self.jugador in self.murcielagos:
            self.mensaje = "¡Un murciélago te ha llevado a otra habitación al azar!"
            self.jugador = random.randint(0, 19)
            self.verificar_habitacion() # Verificamos la nueva sala
        else:
            self.mensaje = "Te moviste a una nueva habitación."
            
        if self.estado == "jugando":
            self.actualizar_pistas()


def dibujar_texto_envuelto(superficie, texto, fuente, color, x, y, ancho_maximo, alto_linea):
    """Dibuja texto en varias líneas y devuelve la siguiente coordenada Y."""
    palabras = texto.split()
    linea = ""
    for palabra in palabras:
        propuesta = f"{linea} {palabra}".strip()
        if linea and fuente.size(propuesta)[0] > ancho_maximo:
            superficie.blit(fuente.render(linea, True, color), (x, y))
            y += alto_linea
            linea = palabra
        else:
            linea = propuesta
    if linea:
        superficie.blit(fuente.render(linea, True, color), (x, y))
        y += alto_linea
    return y


def dibujar_panel_ia(superficie, juego):
    """Muestra las hipótesis y el registro de decisiones observacionales."""
    x, y, ancho_panel, alto_panel = 735, 70, 370, 610
    pygame.draw.rect(superficie, (18, 24, 32), (x, y, ancho_panel, alto_panel))
    pygame.draw.rect(superficie, (90, 110, 130), (x, y, ancho_panel, alto_panel), 2)

    margen = 14
    x_texto = x + margen
    ancho_texto = ancho_panel - margen * 2
    y_texto = y + 12
    y_texto = dibujar_texto_envuelto(
        superficie, "BITÁCORA DE DECISIONES", fuente_pequeña,
        (120, 210, 255), x_texto, y_texto, ancho_texto, 24
    )
    y_texto += 3

    percepcion = juego.agente.observaciones.get(juego.jugador, {})
    si_no = lambda valor: "sí" if valor else "no"

    def resumir(nodos):
        nodos = sorted(nodos)
        muestra = ", ".join(map(str, nodos[:8]))
        if len(nodos) > 8:
            muestra += f", … (+{len(nodos) - 8})"
        return muestra or "ninguna"

    lineas = [
        ("Cómo decide", (255, 220, 130)),
        ("El generador valida mapas ganables; en juego solo recibe pistas.", BLANCO),
        ("Olor filtra Wumpus; brisa y aleteos filtran pares de peligros.", BLANCO),
        ("BFS explora salas seguras; frontera: riesgo e información.", BLANCO),
        ("Dispara con un Wumpus único vecino o al agotar opciones.", BLANCO),
        ("Relleno verde=segura; línea verde=ruta; anillos=peligros posibles.", (180, 210, 255)),
        ("Estado actual", (255, 220, 130)),
        (f"Modo: {'activo' if juego.ia_activa else 'en espera'} | Sala: {juego.jugador}", BLANCO),
        (f"Salas visitadas: {len(juego.agente.visitadas)}", BLANCO),
        (f"Olor: {si_no(percepcion.get('wumpus', False))} | Brisa: {si_no(percepcion.get('pozo', False))}", BLANCO),
        (f"Aleteos: {si_no(percepcion.get('murcielago', False))}", BLANCO),
        (f"Wumpus posibles ({len(juego.ia_candidatos)}): {resumir(juego.ia_candidatos)}", (255, 150, 220)),
        (f"Pozos posibles: {resumir(juego.ia_pozos_probables)}", (110, 180, 255)),
        (f"Murciélagos posibles: {resumir(juego.ia_murcielagos_probables)}", (255, 180, 100)),
    ]

    for texto, color in lineas:
        y_texto = dibujar_texto_envuelto(
            superficie, texto, fuente_panel, color,
            x_texto, y_texto, ancho_texto, 16
        )
        if texto in ("Cómo decide", "Estado actual"):
            y_texto += 2

    destino = "—" if juego.ia_objetivo is None else str(juego.ia_objetivo)
    ruta = " → ".join(map(str, juego.ia_ruta_actual)) or "—"
    detalles = [
        (f"Objetivo de este paso: sala {destino}", (180, 235, 180)),
        (f"Ruta planeada: {ruta}", BLANCO),
        (f"Decisión: {juego.ia_decision}", (120, 210, 255)),
        (f"Motivo: {juego.ia_razon}", BLANCO),
        ("Acciones recientes", (255, 220, 130)),
    ]
    for texto, color in detalles:
        y_texto = dibujar_texto_envuelto(
            superficie, texto, fuente_panel, color,
            x_texto, y_texto, ancho_texto, 16
        )
        if texto == "Acciones recientes":
            y_texto += 2

    historial_visible = juego.ia_historial[-5:]
    if len(juego.ia_historial) > len(historial_visible):
        y_texto = dibujar_texto_envuelto(
            superficie, "…", fuente_panel, BLANCO,
            x_texto, y_texto, ancho_texto, 16
        )
    for accion in historial_visible:
        y_texto = dibujar_texto_envuelto(
            superficie, f"• {accion}", fuente_panel, (205, 215, 225),
            x_texto, y_texto, ancho_texto, 16
        )

def main():
    # Cargar y escalar las imágenes
    ruta_img = os.path.join(os.path.dirname(__file__), "img")
    tam_img = (40, 40)
    
    img_wumpus = pygame.transform.scale(pygame.image.load(os.path.join(ruta_img, "wumpus.png")), tam_img)
    img_hoyo = pygame.transform.scale(pygame.image.load(os.path.join(ruta_img, "hoyo.png")), tam_img)
    img_murcielago = pygame.transform.scale(pygame.image.load(os.path.join(ruta_img, "murcielago.png")), tam_img)
    img_cazador = pygame.transform.scale(pygame.image.load(os.path.join(ruta_img, "cazador.png")), tam_img)

    juego = Juego()
    reloj = pygame.time.Clock()
    corriendo = True
    proximo_paso_ia = pygame.time.get_ticks() + 450

    while corriendo:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
                
            if evento.type == pygame.MOUSEBUTTONDOWN:
                mx, my = evento.pos
                vecinos = juego.grafo.adyacencias[juego.jugador]
                for v in vecinos:
                    nx, ny = juego.grafo.posiciones[v]
                    distancia = math.hypot(nx - mx, ny - my)
                    if distancia <= 20:
                        if evento.button == 1: # Clic izquierdo
                            juego.mover(v)
                        elif evento.button == 3: # Clic derecho
                            juego.disparar(v)
                            
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_r:
                    juego.reiniciar()
                elif evento.key == pygame.K_a and juego.estado == "jugando":
                    juego.ia_activa = not juego.ia_activa
                    if juego.ia_activa:
                        juego.mensaje = "IA activada: analizando las pistas reunidas..."
                    else:
                        juego.mensaje = "IA pausada. Puedes continuar manualmente."

        # Separa las acciones para que se pueda ver el recorrido de la IA.
        if juego.ia_activa and pygame.time.get_ticks() >= proximo_paso_ia:
            juego.paso_ia()
            proximo_paso_ia = pygame.time.get_ticks() + 450
                    
        # --- SECCIÓN DE DIBUJO ---
        pantalla.fill(NEGRO)
        g = juego.grafo
        aristas_ruta = {
            (min(a, b), max(a, b))
            for a, b in zip(juego.ia_ruta_actual, juego.ia_ruta_actual[1:])
        }
        
        # Dibujar aristas
        for u in range(20):
            for v in g.adyacencias[u]:
                x1, y1 = g.posiciones[u]
                x2, y2 = g.posiciones[v]
                arista = (min(u, v), max(u, v))
                esta_en_ruta = arista in aristas_ruta
                color_arista = (0, 190, 100) if esta_en_ruta else GRIS
                pygame.draw.line(
                    pantalla, color_arista, (x1, y1), (x2, y2),
                    4 if esta_en_ruta else 2
                )
                
        # Dibujar nodos e imágenes
        for u in range(20):
            x, y = g.posiciones[u]
            x_img = int(x - 20)
            y_img = int(y - 20)
            
            # El jugador siempre ve su propio ícono
            if u == juego.jugador:
                pantalla.blit(img_cazador, (x_img, y_img))
            # Si el juego ya terminó, revelamos todos los peligros
            elif juego.estado != "jugando":
                if u == juego.wumpus:
                    pantalla.blit(img_wumpus, (x_img, y_img))
                elif u in juego.pozos:
                    pantalla.blit(img_hoyo, (x_img, y_img))
                elif u in juego.murcielagos:
                    pantalla.blit(img_murcielago, (x_img, y_img))
                else:
                    pygame.draw.circle(pantalla, BLANCO, (int(x), int(y)), 15)
                    texto = fuente_pequeña.render(str(u), True, NEGRO)
                    pantalla.blit(texto, (int(x - texto.get_width()//2), int(y - texto.get_height()//2)))
            # Mientras jugamos, ocultamos las trampas
            else:
                color = BLANCO
                # El relleno verde indica seguridad deducida; amarillo, vecino disponible.
                if u in g.adyacencias[juego.jugador]:
                    color = (255, 255, 0)
                if u in juego.ia_salas_seguras:
                    color = (105, 190, 115)
                    
                pygame.draw.circle(pantalla, color, (int(x), int(y)), 15)
                if u in juego.ia_candidatos:
                    pygame.draw.circle(pantalla, (255, 100, 210), (int(x), int(y)), 18, 2)
                if u in juego.ia_pozos_probables:
                    pygame.draw.circle(pantalla, (80, 160, 255), (int(x), int(y)), 12, 2)
                if u in juego.ia_murcielagos_probables:
                    pygame.draw.circle(pantalla, (255, 160, 70), (int(x), int(y)), 8, 2)
                if u == juego.ia_objetivo:
                    pygame.draw.circle(pantalla, (255, 255, 0), (int(x), int(y)), 20, 2)
                texto = fuente_pequeña.render(str(u), True, NEGRO)
                pantalla.blit(texto, (int(x - texto.get_width()//2), int(y - texto.get_height()//2)))
                
        # --- INTERFAZ DE USUARIO ---
        # Instrucciones permanentes
        pantalla.blit(fuente_pequeña.render("Clic izq: moverse | Clic der: disparar | A: activar/pausar IA", True, (200, 200, 200)), (20, 10))
        pantalla.blit(fuente_pequeña.render("R: reiniciar", True, (200, 200, 200)), (20, 34))
        if juego.ia_activa:
            pantalla.blit(fuente_pequeña.render("IA ACTIVA", True, (0, 255, 0)), (ancho - 120, 40))
        
        color_msg = BLANCO
        if juego.estado == "victoria": color_msg = (0, 255, 0)
        elif juego.estado == "derrota": color_msg = (255, 0, 0)
        
        # Mensaje de estado
        txt_msg = fuente_pequeña.render(juego.mensaje, True, color_msg)
        pantalla.blit(txt_msg, (20, 40))
        
        # Disparos restantes
        txt_disparos = fuente_pequeña.render(f"Disparo: {juego.disparos}", True, BLANCO)
        pantalla.blit(txt_disparos, (ancho - 150, 10))
        
        # Pistas
        if juego.estado == "jugando":
            for i, pista in enumerate(juego.pistas):
                txt_pista = fuente_pequeña.render(pista, True, BLANCO)
                pantalla.blit(txt_pista, (20, 80 + i * 25))
                
        # Mensaje de reinicio
        if juego.estado != "jugando":
            txt_reiniciar = fuente_pequeña.render("Presiona 'R' para jugar de nuevo", True, BLANCO)
            pantalla.blit(txt_reiniciar, (20, 80))

        dibujar_panel_ia(pantalla, juego)

        pygame.display.flip()
        reloj.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
