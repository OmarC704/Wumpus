import pygame

# 1. Inicializar Pygame
pygame.init()

# 2. Configurar la pantalla (Ancho, Alto)
ancho = 800
alto = 600
pantalla = pygame.display.set_mode((ancho, alto))
pygame.display.set_caption("Caza al Wumpus - Prueba de Movimiento")

# Reloj para controlar los cuadros por segundo (FPS)
reloj = pygame.time.Clock()

# 3. Variables de nuestro "monito" (cazador)
cazador_x = 400
cazador_y = 300
cazador_velocidad = 5
cazador_tamaño = 40

# 4. El Bucle Principal del Juego (Game Loop)
corriendo = True
while corriendo:
    
    # A. Revisar eventos (como cerrar la ventana)
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            corriendo = False

    # B. Detectar teclas presionadas
    teclas = pygame.key.get_pressed()
    
    if teclas[pygame.K_LEFT]:
        cazador_x -= cazador_velocidad
    if teclas[pygame.K_RIGHT]:
        cazador_x += cazador_velocidad
    if teclas[pygame.K_UP]:
        cazador_y -= cazador_velocidad
    if teclas[pygame.K_DOWN]:
        cazador_y += cazador_velocidad

    # C. Dibujar los gráficos
    # Primero, pintar el fondo de negro (R, G, B) para borrar el cuadro anterior
    pantalla.fill((0, 0, 0))
    
    # Luego, dibujar al cazador (un cuadrado verde para empezar)
    # (superficie, color_RGB, (pos_x, pos_y, ancho, alto))
    pygame.draw.rect(pantalla, (0, 255, 0), (cazador_x, cazador_y, cazador_tamaño, cazador_tamaño))

    # D. Actualizar la pantalla para mostrar los cambios
    pygame.display.flip()
    
    # Limitar el juego a 60 cuadros por segundo
    reloj.tick(60)

# Salir de Pygame limpiamente al romper el bucle
pygame.quit()