import array
import math
import random
import sys
import pygame

# --- Configuración inicial ---
pygame.mixer.pre_init(44100, -16, 1, 512)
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
VERDE_ESCUDO = (40, 200, 90)
ROJO = (255, 60, 80)
AMARILLO = (255, 230, 50)
CIAN = (50, 220, 255)

# Forma de cada búnker (1 = bloque sólido, 0 = vacío)
FORMA_ESCUDO = [
    "0011111100",
    "0111111110",
    "1111111111",
    "1111111111",
    "1110000111",
    "1100000011",
]

# --- Generación de efectos de sonido retro (8 bits) ---
SAMPLE_RATE = 44100


def sonido_disparo(duracion=0.12, volumen=0.25):
    """Onda cuadrada con caída rápida de frecuencia (láser retro)."""
    n_muestras = int(SAMPLE_RATE * duracion)
    muestras = array.array("h")
    fase = 0.0
    for i in range(n_muestras):
        progreso = i / n_muestras
        freq = 900 - 700 * progreso
        fase += 2 * math.pi * freq / SAMPLE_RATE
        onda = 1.0 if math.sin(fase) >= 0 else -1.0
        env = 1.0 - progreso
        muestras.append(int(32767 * volumen * env * onda))
    return pygame.mixer.Sound(buffer=muestras)


def sonido_explosion(duracion=0.25, volumen=0.3):
    """Ruido blanco con decaimiento exponencial."""
    n_muestras = int(SAMPLE_RATE * duracion)
    muestras = array.array("h")
    for i in range(n_muestras):
        progreso = i / n_muestras
        env = (1.0 - progreso) ** 2
        ruido = random.uniform(-1.0, 1.0)
        muestras.append(int(32767 * volumen * env * ruido))
    return pygame.mixer.Sound(buffer=muestras)


def sonido_nuevo_nivel(volumen=0.25):
    """Arpegio ascendente de 4 notas (Do5, Mi5, Sol5, Do6)."""
    notas = [523.25, 659.25, 783.99, 1046.50]
    duracion_nota = 0.09
    muestras = array.array("h")
    for freq in notas:
        n_muestras = int(SAMPLE_RATE * duracion_nota)
        for i in range(n_muestras):
            t = i / SAMPLE_RATE
            onda = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
            env = 1.0 - (i / n_muestras) * 0.4
            muestras.append(int(32767 * volumen * env * onda))
    return pygame.mixer.Sound(buffer=muestras)


SFX_DISPARO = sonido_disparo()
SFX_EXPLOSION = sonido_explosion()
SFX_NIVEL = sonido_nuevo_nivel()


# --- Clases del juego ---
class Jugador(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((50, 30), pygame.SRCALPHA)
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


class BloqueEscudo(pygame.sprite.Sprite):
    def __init__(self, x, y, tamano=10):
        super().__init__()
        self.image = pygame.Surface((tamano, tamano))
        self.image.fill(VERDE_ESCUDO)
        self.rect = self.image.get_rect(topleft=(x, y))


def crear_escudos():
    grupo = pygame.sprite.Group()
    tamano_bloque = 10
    ancho_escudo = len(FORMA_ESCUDO[0]) * tamano_bloque
    cantidad = 4
    espacio = (ANCHO - cantidad * ancho_escudo) // (cantidad + 1)
    y_base = ALTO - 140

    for i in range(cantidad):
        x_base = espacio + i * (ancho_escudo + espacio)
        for fila_idx, fila in enumerate(FORMA_ESCUDO):
            for col_idx, celda in enumerate(fila):
                if celda == "1":
                    bx = x_base + col_idx * tamano_bloque
                    by = y_base + fila_idx * tamano_bloque
                    grupo.add(BloqueEscudo(bx, by, tamano_bloque))
    return grupo


def crear_oleada(nivel):
    grupo = pygame.sprite.Group()
    colores = [ROJO, AMARILLO, CIAN, CIAN]
    y_inicio = min(55 + (nivel - 1) * 15, 145)
    for fila in range(4):
        for col in range(9):
            x = 80 + col * 70
            y = y_inicio + fila * 50
            grupo.add(Enemigo(x, y, colores[fila]))
    return grupo


def jugar():
    jugador = Jugador()
    nivel = 1
    puntuacion = 0
    vidas = 3

    enemigos = crear_oleada(nivel)
    escudos = crear_escudos()
    balas_jugador = pygame.sprite.Group()
    balas_enemigo = pygame.sprite.Group()

    direccion_enemigos = 1
    velocidad_base = 2.0
    velocidad_enemigos = velocidad_base
    ultimo_disparo = 0

    juego_terminado = False
    pausa_nivel_hasta = 0

    while True:
        ahora = pygame.time.get_ticks()
        en_transicion = ahora < pausa_nivel_hasta

        # 1. Eventos
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE and not juego_terminado and not en_transicion:
                    if ahora - ultimo_disparo > 300:
                        bala = Bala(jugador.rect.centerx, jugador.rect.top, -9, BLANCO)
                        balas_jugador.add(bala)
                        SFX_DISPARO.play()
                        ultimo_disparo = ahora
                if evento.key == pygame.K_r and juego_terminado:
                    return

        if not juego_terminado and not en_transicion:
            # 2. Actualizar jugador y balas
            jugador.update()
            balas_jugador.update()
            balas_enemigo.update()

# 3. Movimiento de enemigos en bloque
            cambiar_direccion = False
            paso = round(velocidad_enemigos)
            for enemigo in enemigos:
                enemigo.rect.x += direccion_enemigos * paso
                if direccion_enemigos == 1 and enemigo.rect.right >= ANCHO - 10:
                    cambiar_direccion = True
                elif direccion_enemigos == -1 and enemigo.rect.left <= 10:
                    cambiar_direccion = True

            if cambiar_direccion:
                direccion_enemigos *= -1
                for enemigo in enemigos:
                    enemigo.rect.y += 20
            # 4. Colisiones con escudos
            pygame.sprite.groupcollide(balas_jugador, escudos, True, True)
            pygame.sprite.groupcollide(balas_enemigo, escudos, True, True)
            pygame.sprite.groupcollide(enemigos, escudos, False, True)

            # 5. Colisiones con enemigos y jugador
            impactos = pygame.sprite.groupcollide(balas_jugador, enemigos, True, True)
            if impactos:
                SFX_EXPLOSION.play()
                puntuacion += 10 * sum(len(v) for v in impactos.values())
                velocidad_enemigos = velocidad_base + (36 - len(enemigos)) * 0.1

            if pygame.sprite.spritecollide(jugador, balas_enemigo, True):
                SFX_EXPLOSION.play()
                vidas -= 1
                if vidas <= 0:
                    juego_terminado = True

            for enemigo in enemigos:
                if enemigo.rect.bottom >= jugador.rect.top:
                    SFX_EXPLOSION.play()
                    juego_terminado = True
                    break

            # 6. Pasar al siguiente nivel
            if not enemigos:
                SFX_NIVEL.play()
                nivel += 1
                puntuacion += 100
                balas_jugador.empty()
                balas_enemigo.empty()
                enemigos = crear_oleada(nivel)
                escudos = crear_escudos()
                direccion_enemigos = 1
                velocidad_base = 2.0 + (nivel - 1) * 0.6
                velocidad_enemigos = velocidad_base
                pausa_nivel_hasta = ahora + 1500

        # 7. Dibujar en pantalla
        PANTALLA.fill(NEGRO)
        escudos.draw(PANTALLA)
        enemigos.draw(PANTALLA)
        balas_jugador.draw(PANTALLA)
        balas_enemigo.draw(PANTALLA)
        PANTALLA.blit(jugador.image, jugador.rect)

        texto_hud = FUENTE.render(
            f"Puntos: {puntuacion}   Vidas: {vidas}   Nivel: {nivel}", True, BLANCO
        )
        PANTALLA.blit(texto_hud, (15, 15))

        if en_transicion and not juego_terminado:
            t_nivel = FUENTE_GRANDE.render(f"NIVEL {nivel}", True, AMARILLO)
            PANTALLA.blit(t_nivel, t_nivel.get_rect(center=(ANCHO // 2, ALTO // 2)))

        if juego_terminado:
            t1 = FUENTE_GRANDE.render("GAME OVER", True, ROJO)
            t2 = FUENTE.render(
                f"Puntuación final: {puntuacion} (Nivel {nivel})", True, BLANCO
            )
            t3 = FUENTE.render("Presiona R para jugar de nuevo", True, VERDE)
            PANTALLA.blit(t1, t1.get_rect(center=(ANCHO // 2, ALTO // 2 - 40)))
            PANTALLA.blit(t2, t2.get_rect(center=(ANCHO // 2, ALTO // 2 + 10)))
            PANTALLA.blit(t3, t3.get_rect(center=(ANCHO // 2, ALTO // 2 + 50)))

        pygame.display.flip()
        RELOJ.tick(60)


if __name__ == "__main__":
    while True:
        jugar()