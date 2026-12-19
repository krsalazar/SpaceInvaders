import pygame
import random
import sys

# --- Configuración inicial ---
pygame.init()
ANCHO, ALTO = 800, 600
PANTALLA = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Space Invaders en Python")
RELOJ = pygame.time.Clock()
FUENTE = pygame.font.SysFont("consolas", 24)
FUENTE_GRANDE = pygame.font.SysFont("consolas", 48, bold=True)

# Colores
NEGRO = (10, 10, 20)
BLANCO = (255, 255, 255)
VERDE = (50, 255, 100)
ROJO = (255, 60, 80)
AMARILLO = (255, 230, 50)
CIAN = (50, 220, 255)


class Jugador(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((50, 30), pygame.SRCALPHA)
        # Dibujar nave simple
        pygame.draw.polygon(self.image, VERDE, [(25, 0), (0, 30), (50, 30)])
        self.rect = self.image.get_rect(midbottom=(ANCHO // 2, ALTO - 20))
        self.velocidad = 6

    def update(self):
        teclas = pygame.key.get_pressed()
        if (teclas[pygame.K_LEFT] or teclas[pygame.K_a]) and self.rect.left > 0:
            self.rect.x -= self.velocidad
        if (teclas[pygame.K_RIGHT] or teclas[pygame.K_d]) and self.rect.right < ANCHO:
            self.rect.x += self.velocidad


class Enemigo(pygame.sprite.Sprite):
    def __init__(self, x, y, color):
        super().__init__()
        self.image = pygame.Surface((40, 30))
        self.image.fill(color)
        # "Ojos" del invasor para darle estilo retro
        pygame.draw.rect(self.image, NEGRO, (8, 8, 8, 8))
        pygame.draw.rect(self.image, NEGRO, (24, 8, 8, 8))
        self.rect = self.image.get_rect(topleft=(x, y))


class Bala(pygame.sprite.Sprite):
    def __init__(self, x, y, velocidad, color):
        super().__init__()
        self.image = pygame.Surface((5, 15))
        self.image.fill(color)
        self.rect = self.image.get_rect(center=(x, y))
        self.velocidad = velocidad

    def update(self):
        self.rect.y += self.velocidad
        if self.rect.bottom < 0 or self.rect.top > ALTO:
            self.kill()


def crear_oleada():
    grupo = pygame.sprite.Group()
    colores = [ROJO, AMARILLO, CIAN, CIAN]
    for fila in range(4):
        for col in range(9):
            x = 80 + col * 70
            y = 60 + fila * 55
            grupo.add(Enemigo(x, y, colores[fila]))
    return grupo


def jugar():
    jugador = Jugador()
    todos_sprites = pygame.sprite.Group(jugador)
    enemigos = crear_oleada()
    balas_jugador = pygame.sprite.Group()
    balas_enemigo = pygame.sprite.Group()
    todos_sprites.add(enemigos)

    direccion_enemigos = 1
    velocidad_enemigos = 2
    puntuacion = 0
    vidas = 3
    ultimo_disparo = 0
    juego_terminado = False
    victoria = False

    while True:
        ahora = pygame.time.get_ticks()

        # 1. Eventos
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE and not juego_terminado:
                    if ahora - ultimo_disparo > 300:  # Enfriamiento de disparo (ms)
                        bala = Bala(jugador.rect.centerx, jugador.rect.top, -9, BLANCO)
                        balas_jugador.add(bala)
                        todos_sprites.add(bala)
                        ultimo_disparo = ahora
                if evento.key == pygame.K_r and juego_terminado:
                    return  # Reinicia llamando de nuevo a jugar()

        if not juego_terminado:
            # 2. Actualizar jugador y balas
            jugador.update()
            balas_jugador.update()
            balas_enemigo.update()

            # 3. Movimiento de enemigos en bloque
            cambiar_direccion = False
            for enemigo in enemigos:
                enemigo.rect.x += direccion_enemigos * velocidad_enemigos
                if enemigo.rect.right >= ANCHO - 10 or enemigo.rect.left <= 10:
                    cambiar_direccion = True

            if cambiar_direccion:
                direccion_enemigos *= -1
                for enemigo in enemigos:
                    enemigo.rect.y += 20

            # Disparo aleatorio de enemigos
            if enemigos and random.random() < 0.02:
                tirador = random.choice(enemigos.sprites())
                bala_e = Bala(tirador.rect.centerx, tirador.rect.bottom, 5, ROJO)
                balas_enemigo.add(bala_e)
                todos_sprites.add(bala_e)

            # 4. Colisiones
            impactos = pygame.sprite.groupcollide(balas_jugador, enemigos, True, True)
            if impactos:
                puntuacion += 10 * sum(len(v) for v in impactos.values())
                # Aumentar ligeramente la velocidad conforme quedan menos enemigos
                velocidad_enemigos = 2 + (36 - len(enemigos)) * 0.1

            if pygame.sprite.spritecollide(jugador, balas_enemigo, True):
                vidas -= 1
                if vidas <= 0:
                    juego_terminado = True

            for enemigo in enemigos:
                if enemigo.rect.bottom >= jugador.rect.top:
                    juego_terminado = True

            if not enemigos:
                victoria = True
                juego_terminado = True

        # 5. Dibujar en pantalla
        PANTALLA.fill(NEGRO)
        todos_sprites.draw(PANTALLA)

        texto_hud = FUENTE.render(f"Puntos: {puntuacion}   Vidas: {vidas}", True, BLANCO)
        PANTALLA.blit(texto_hud, (15, 15))

        if juego_terminado:
            msg = "¡VICTORIA!" if victoria else "GAME OVER"
            color_msg = VERDE if victoria else ROJO
            t1 = FUENTE_GRANDE.render(msg, True, color_msg)
            t2 = FUENTE.render("Presiona R para jugar de nuevo", True, BLANCO)
            PANTALLA.blit(t1, t1.get_rect(center=(ANCHO // 2, ALTO // 2 - 20)))
            PANTALLA.blit(t2, t2.get_rect(center=(ANCHO // 2, ALTO // 2 + 30)))

        pygame.display.flip()
        RELOJ.tick(60)


if __name__ == "__main__":
    while True:
        jugar()