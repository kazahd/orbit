"""Лунный модуль — посадка с численным решением уравнений движения."""
import math
import os
import random
from dataclasses import dataclass

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame as pg

W, H = 960, 660
TOP, GROUND, FOOTER = 94, 535, 574
DT = 1 / 120
GRAVITY, THRUST, DRAG = 107, 222, 0.20
MAX_TILT = 12
INK, MUTED = '#e5f2fa', '#9db6c8'
MINT, AMBER, RED = '#75f5ca', '#ffc977', '#ff899a'
PANEL, LINE = '#101e2e', '#2b485e'


@dataclass(frozen=True)
class Sector:
    start: int
    target: int
    width: int
    fuel: float

    @property
    def edges(self):
        return self.target - self.width // 2, self.target + self.width // 2


SECTORS = (Sector(330, 515, 176, 12), Sector(640, 415, 150, 11), Sector(285, 600, 128, 10))


@dataclass(frozen=True)
class Difficulty:
    name: str
    max_x_speed: int
    max_y_speed: int


DIFFICULTIES = {
    pg.K_1: Difficulty('Лёгкий', 65, 85),
    pg.K_2: Difficulty('Обычный', 45, 55),
    pg.K_3: Difficulty('Сложный', 35, 45),
}


class Flight:
    def __init__(self, sector, state='ready', difficulty=DIFFICULTIES[pg.K_2]):
        self.sector = sector
        self.difficulty = difficulty
        self.position = pg.Vector2(sector.start, 175)
        self.velocity = pg.Vector2()
        self.angle = 0.0
        self.fuel = sector.fuel
        self.state = state
        self.reason = ''
        self.burning = False

    def point(self, x, y):
        return self.position + pg.Vector2(x, y).rotate(self.angle)

    def advance(self, turn, ignite):
        if self.state != 'flight':
            return
        self.angle = max(-75, min(75, self.angle + turn * 105 * DT))
        burn = min(DT, self.fuel) if ignite else 0.0
        self.fuel -= burn
        self.burning = burn > 0
        direction = pg.Vector2(0, -1).rotate(self.angle)

        # Дифференциальное уравнение: r' = v, v' = g + u*T*d - c*v.
        # Полунеявный метод Эйлера: сначала скорость, затем координаты.
        acceleration = pg.Vector2(0, GRAVITY) - DRAG * self.velocity
        self.velocity += acceleration * DT + THRUST * direction * burn
        self.position += self.velocity * DT

        if not 22 <= self.position.x <= W - 22 or self.position.y < TOP + 20:
            self.finish('failed', 'Модуль покинул зону полёта.')
            return
        feet = (self.point(-14, 18), self.point(14, 18))
        depth = max(foot.y for foot in feet) - GROUND
        if depth < 0:
            return
        self.position.y -= depth
        left, right = self.sector.edges
        if not all(left <= foot.x <= right for foot in feet):
            self.finish('failed', 'Направь обе опоры на светящуюся площадку.')
        elif (abs(self.velocity.x) > self.difficulty.max_x_speed
              or abs(self.velocity.y) > self.difficulty.max_y_speed):
            self.finish('failed', 'Слишком высокая скорость. Начни тормозить раньше.')
        elif abs(self.angle) > MAX_TILT:
            self.finish('failed', 'Выровняй модуль перед касанием.')
        else:
            self.finish('landed', 'Скорость и наклон в пределах нормы.')

    def finish(self, state, reason):
        self.state, self.reason = state, reason
        self.burning = False


class View:
    def __init__(self, screen):
        self.screen = screen
        font = pg.font.match_font('segoeui,arial,dejavusans')
        self.fonts = {size: pg.font.Font(font, size) for size in (15, 17, 19, 23, 32, 42)}
        self.sky = pg.Surface((W, H)).convert()
        for y in range(H):
            shade = y * 18 // H
            pg.draw.line(self.sky, (6 + shade // 2, 13 + shade, 28 + shade), (0, y), (W, y))
        for x in range(40, W, 40):
            pg.draw.line(self.sky, '#13293c', (x, TOP), (x, GROUND))
        for y in range(TOP + 40, GROUND, 40):
            pg.draw.line(self.sky, '#13293c', (0, y), (W, y))
        rng = random.Random(24)
        for _ in range(140):
            x, y, tint = rng.randrange(W), rng.randrange(TOP, GROUND), rng.randrange(34, 125)
            pg.draw.circle(self.sky, (tint // 2, tint, tint + 22), (x, y), 1)
        for radius, tint in [(123, '#1c394c'), (92, '#22475b'), (59, '#285164')]:
            pg.draw.circle(self.sky, tint, (810, 251), radius, 1)
        pg.draw.polygon(self.sky, '#152b3d', [(0, 482), (99, 415), (202, 479), (255, 447),
            (344, 501), (484, 456), (643, 505), (775, 428), (865, 463), (960, 420), (960, GROUND), (0, GROUND)])

    def text(self, text, x, y, size=19, color=INK, center=False):
        image = self.fonts[size].render(text, True, color)
        self.screen.blit(image, image.get_rect(midtop=(x, y)) if center else (x, y))

    def draw(self, flight, index, elapsed):
        screen = self.screen
        screen.blit(self.sky, (0, 0))
        left, right = flight.sector.edges
        target = flight.sector.target
        for y in range(GROUND - 13, TOP + 10, -23):
            pg.draw.line(screen, '#2c5e5b', (target, y), (target, y - 7))
        pg.draw.rect(screen, '#1a3343', (0, GROUND, W, FOOTER - GROUND))
        pg.draw.line(screen, '#425f71', (0, GROUND), (W, GROUND), 2)
        pg.draw.rect(screen, '#226058', (left, GROUND, right - left, 11))
        pg.draw.line(screen, MINT, (left, GROUND), (right, GROUND), 3)
        for x in (left, right):
            pg.draw.circle(screen, '#2b685c', (x, GROUND - 4), 8)
            pg.draw.circle(screen, MINT, (x, GROUND - 4), 3)
        self.text('ПОСАДОЧНАЯ ПЛОЩАДКА', target, GROUND + 14, 15, MINT, center=True)
        self.ship(flight, elapsed)
        self.hud(flight, index)
        if flight.state == 'ready':
            self.card('Мягкая посадка', '1  Лёгкий      2  Обычный      3  Сложный',
                      'ENTER   Начать полёт', MINT)
        elif flight.state == 'failed':
            self.card('Посадка не удалась', flight.reason, 'R   Повторить попытку', RED)
        elif flight.state == 'landed':
            if index + 1 == len(SECTORS):
                self.card('Миссия выполнена', 'Все три площадки пройдены.', 'ENTER   В меню', MINT)
            else:
                self.card('Посадка выполнена', flight.reason, 'ENTER   Следующий сектор', MINT)

    def ship(self, flight, elapsed):
        point = flight.point
        if flight.burning:
            flame = 27 + 5 * math.sin(elapsed * 42)
            pg.draw.polygon(self.screen, '#e77543', [point(-8, 8), point(8, 8), point(0, flame + 12)])
            pg.draw.polygon(self.screen, AMBER, [point(-4, 9), point(4, 9), point(0, flame)])
        color = RED if flight.state == 'failed' else INK
        for side in (-1, 1):
            pg.draw.line(self.screen, color, point(8 * side, 5), point(14 * side, 18), 2)
            pg.draw.line(self.screen, color, point(10 * side, 18), point(14 * side, 18), 2)
        hull = [point(x, y) for x, y in [(-12, 10), (-10, -6), (0, -18), (10, -6), (12, 10)]]
        pg.draw.polygon(self.screen, '#254761', hull)
        pg.draw.polygon(self.screen, color, hull, 2)
        pg.draw.circle(self.screen, MINT, point(0, -3), 4)

    def hud(self, flight, index):
        screen = self.screen
        for y, height in [(0, TOP), (FOOTER, H - FOOTER)]:
            pg.draw.rect(screen, PANEL, (0, y, W, height))
        for y in (TOP - 1, FOOTER):
            pg.draw.line(screen, LINE, (0, y), (W, y))
        self.text('ЛУННЫЙ МОДУЛЬ', 25, 13, 32)
        difficulty = flight.difficulty
        max_x = difficulty.max_x_speed / 10
        max_y = difficulty.max_y_speed / 10
        self.text(f'СЕКТОР {index + 1} ИЗ {len(SECTORS)}   ·   {difficulty.name}', 27, 56, 15, MINT)
        for x, label, value, limit, fmt in (
            (354, 'ПО ГОРИЗОНТАЛИ', abs(flight.velocity.x) / 10, max_x, '{:.1f} м/с'),
            (519, 'ПО ВЕРТИКАЛИ', abs(flight.velocity.y) / 10, max_y, '{:.1f} м/с'),
            (673, 'НАКЛОН', abs(flight.angle), MAX_TILT, '{:.0f}°'),
        ):
            self.text(label, x, 20, 15, MUTED)
            self.text(fmt.format(value), x, 44, 23, MINT if value <= limit else AMBER)
        self.text('ТОПЛИВО', 805, 20, 15, MUTED)
        pg.draw.rect(screen, LINE, (805, 47, 126, 9), border_radius=4)
        ratio = flight.fuel / flight.sector.fuel
        if ratio > 0:
            pg.draw.rect(screen, MINT if ratio > .25 else AMBER,
                         (805, 47, max(1, round(126 * ratio)), 9), border_radius=4)
        self.text(f'{flight.fuel:.1f} с тяги', 805, 60, 15)
        self.text('A / D или ← / →   Наклон       W / ПРОБЕЛ   Тяга       R   Заново       ESC   Выход', 26, 587, 17)
        self.text(f'Пределы при касании    |vx| ≤ {max_x:.1f} м/с     |vy| ≤ {max_y:.1f} м/с'
                  f'     |угол| ≤ {MAX_TILT}°', 26, 619, 15, MUTED)

    def card(self, title, body, action, color):
        rect = pg.Rect(192, 224, 576, 180)
        pg.draw.rect(self.screen, '#0b1829', rect, border_radius=13)
        pg.draw.rect(self.screen, LINE, rect, 1, border_radius=13)
        self.text(title, W // 2, 244, 42, center=True)
        self.text(body, W // 2, 308, 19, MUTED, center=True)
        self.text(action, W // 2, 358, 19, color, center=True)


def main():
    pg.display.init()
    pg.font.init()
    try:
        screen = pg.display.set_mode((W, H))
        pg.display.set_caption('Лунный модуль')
        view = View(screen)
        clock = pg.time.Clock()
        index = 0
        flight = Flight(SECTORS[index])
        accumulator = elapsed = 0.0
        while True:
            frame_time = min(clock.tick(60) / 1000, 0.1)
            elapsed += frame_time
            for event in pg.event.get():
                if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE):
                    return
                if event.type != pg.KEYDOWN:
                    continue
                if flight.state == 'ready' and event.key in DIFFICULTIES:
                    flight.difficulty = DIFFICULTIES[event.key]
                elif event.key == pg.K_r:
                    flight = Flight(SECTORS[index], 'flight', flight.difficulty)
                    accumulator = 0.0
                elif event.key == pg.K_RETURN and flight.state == 'ready':
                    flight.state = 'flight'
                    accumulator = 0.0
                elif event.key == pg.K_RETURN and flight.state == 'landed':
                    index = (index + 1) % len(SECTORS)
                    state = 'flight' if index else 'ready'
                    flight = Flight(SECTORS[index], state, flight.difficulty)
                    accumulator = 0.0
            keys = pg.key.get_pressed()
            left = keys[pg.K_LEFT] or keys[pg.K_a]
            right = keys[pg.K_RIGHT] or keys[pg.K_d]
            turn = int(right) - int(left)
            ignite = keys[pg.K_SPACE] or keys[pg.K_w]
            accumulator += frame_time
            while accumulator >= DT:
                flight.advance(turn, ignite)
                accumulator -= DT
            view.draw(flight, index, elapsed)
            pg.display.flip()
    finally:
        pg.quit()


if __name__ == '__main__':
    main()
