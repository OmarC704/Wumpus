import pygame
import math 
import random
import os

# Inicializar Pygame
pygame.init()

# Configurar la pantalla
ancho = 800
alto = 600
pantalla = pygame.display.set_mode((ancho, alto))
pygame.display.set_caption("Caza al Wumpus - Grafo No Dirigido")

# Fuentes
fuente_grande = pygame.font.SysFont("Arial", 36, bold=True)
fuente_pequeña = pygame.font.SysFont("Arial", 20)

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
        self.calcular_posiciones(ancho // 2, alto // 2 + 20)
        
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

class Juego:
    def __init__(self):
        self.grafo = Grafo()
        self.reiniciar()
        
    def reiniciar(self):
        self.estado = "jugando" # jugando, victoria, derrota
        self.mensaje = "Explorando la cueva..."
        self.disparos = 1 # Solo 1 disparo
        
        nodos = list(range(20))
        random.shuffle(nodos)
        
        self.jugador = nodos.pop()
        self.wumpus = nodos.pop()
        self.pozos = [nodos.pop(), nodos.pop()]
        self.murcielagos = [nodos.pop(), nodos.pop()]
        
        self.actualizar_pistas()
        
    def actualizar_pistas(self):
        self.pistas = []
        vecinos = self.grafo.adyacencias[self.jugador]
        
        for v in vecinos:
            if v == self.wumpus:
                self.pistas.append("Hueles algo terrible. (Wumpus cerca)")
            if v in self.pozos:
                self.pistas.append("Sientes una brisa fría. (Pozo cerca)")
            if v in self.murcielagos:
                self.pistas.append("Escuchas aleteos. (Murciélagos cerca)")
                
    def mover(self, nodo):
        if self.estado != "jugando": return
        if nodo not in self.grafo.adyacencias[self.jugador]: return
        
        self.jugador = nodo
        self.verificar_habitacion()
        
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
                    
        # --- SECCIÓN DE DIBUJO ---
        pantalla.fill(NEGRO)
        g = juego.grafo
        
        # Dibujar aristas
        for u in range(20):
            for v in g.adyacencias[u]:
                x1, y1 = g.posiciones[u]
                x2, y2 = g.posiciones[v]
                pygame.draw.line(pantalla, GRIS, (x1, y1), (x2, y2), 2)
                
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
                # Resaltamos en amarillo las habitaciones adyacentes a las que nos podemos mover o disparar
                if u in g.adyacencias[juego.jugador]:
                    color = (255, 255, 0)
                    
                pygame.draw.circle(pantalla, color, (int(x), int(y)), 15)
                texto = fuente_pequeña.render(str(u), True, NEGRO)
                pantalla.blit(texto, (int(x - texto.get_width()//2), int(y - texto.get_height()//2)))
                
        # --- INTERFAZ DE USUARIO ---
        # Instrucciones permanentes
        pantalla.blit(fuente_pequeña.render("Instrucciones: Clic Izq para Moverse | Clic Der para Disparar", True, (200, 200, 200)), (20, 10))
        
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

        pygame.display.flip()
        reloj.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()