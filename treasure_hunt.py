from __future__ import annotations

import random
import sys
from dataclasses import dataclass

import pygame


@dataclass
class Settings:
    width: int = 960
    height: int = 640
    fps: int = 60
    starting_oxygen: float = 45.0
    diver_speed: float = 245.0
    title: str = "Treasure Diver"


class Diver:
    SIZE = 30

    def __init__(self, position: tuple[float, float]) -> None:
        self.position = pygame.Vector2(position)
        self.rect = pygame.Rect(0, 0, self.SIZE, self.SIZE)
        self.rect.center = position
        self.invulnerable = 0.0

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper,
               bounds: pygame.Rect, speed: float) -> None:
        direction = pygame.Vector2(
            float(keys[pygame.K_RIGHT] or keys[pygame.K_d])
            - float(keys[pygame.K_LEFT] or keys[pygame.K_a]),
            float(keys[pygame.K_DOWN] or keys[pygame.K_s])
            - float(keys[pygame.K_UP] or keys[pygame.K_w]),
        )

        if direction.length_squared() > 0:
            direction = direction.normalize()
            self.position += direction * speed * dt

        self.position.x = max(bounds.left + self.SIZE / 2,
                              min(bounds.right - self.SIZE / 2, self.position.x))
        self.position.y = max(bounds.top + self.SIZE / 2,
                              min(bounds.bottom - self.SIZE / 2, self.position.y))
        self.rect.center = round(self.position.x), round(self.position.y)
        self.invulnerable = max(0.0, self.invulnerable - dt)

    def draw(self, surface: pygame.Surface) -> None:
        if self.invulnerable > 0 and int(self.invulnerable * 12) % 2 == 0:
            return

        x, y = self.rect.center
        pygame.draw.circle(surface, (246, 191, 111), (x, y), self.SIZE // 2)
        pygame.draw.circle(surface, (27, 36, 55), (x + 6, y - 4), 3)
        pygame.draw.arc(
            surface, (183, 225, 242),
            pygame.Rect(x - 12, y - 15, 24, 20), 0.2, 2.9, 4,
        )
        pygame.draw.line(surface, (246, 191, 111), (x - 5, y + 10),
                         (x - 12, y + 18), 4)
        pygame.draw.line(surface, (246, 191, 111), (x + 5, y + 10),
                         (x + 12, y + 18), 4)


class Treasure:
    def __init__(self, position: tuple[int, int], value: int) -> None:
        self.position = position
        self.value = value
        self.radius = 11

    @property
    def rect(self) -> pygame.Rect:
        x, y = self.position
        return pygame.Rect(x - self.radius, y - self.radius,
                           self.radius * 2, self.radius * 2)

    def draw(self, surface: pygame.Surface) -> None:
        x, y = self.position
        points = [(x, y - 12), (x + 12, y), (x, y + 12), (x - 12, y)]
        pygame.draw.polygon(surface, (255, 214, 74), points)
        pygame.draw.polygon(surface, (255, 244, 179), points, 2)


class Shark:
    SIZE = 34

    def __init__(self, position: tuple[int, int], speed: float,
                 direction: int) -> None:
        self.position = pygame.Vector2(position)
        self.speed = speed
        self.direction = direction
        self.rect = pygame.Rect(0, 0, self.SIZE + 18, self.SIZE)
        self.rect.center = position
        self.phase = random.random() * 6.0

    def update(self, dt: float, bounds: pygame.Rect) -> None:
        self.position.x += self.speed * self.direction * dt
        if self.position.x < bounds.left + 22:
            self.position.x = bounds.left + 22
            self.direction = 1
        elif self.position.x > bounds.right - 22:
            self.position.x = bounds.right - 22
            self.direction = -1

        self.phase += dt * 2.5
        self.position.y += 9 * pygame.math.Vector2(0, 1).y * dt * (
            1 if int(self.phase) % 2 == 0 else -1
        )
        self.position.y = max(bounds.top + 22, min(bounds.bottom - 22,
                                                   self.position.y))
        self.rect.center = round(self.position.x), round(self.position.y)

    def draw(self, surface: pygame.Surface) -> None:
        x, y = self.rect.center
        body = pygame.Rect(x - 19, y - 11, 38, 22)
        pygame.draw.ellipse(surface, (104, 150, 160), body)
        if self.direction > 0:
            tail = [(x - 16, y), (x - 29, y - 10), (x - 29, y + 10)]
            eye_x = x + 12
        else:
            tail = [(x + 16, y), (x + 29, y - 10), (x + 29, y + 10)]
            eye_x = x - 12
        pygame.draw.polygon(surface, (104, 150, 160), tail)
        pygame.draw.polygon(surface, (74, 119, 133),
                            [(x - 5, y - 9), (x + 5, y - 21), (x + 11, y - 8)])
        pygame.draw.circle(surface, (24, 37, 43), (eye_x, y - 3), 2)


class TreasureDiver:
    def __init__(self, settings: Settings) -> None:
        pygame.init()
        pygame.display.set_caption(settings.title)
        self.settings = settings
        self.screen = pygame.display.set_mode((settings.width, settings.height))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 30)
        self.big_font = pygame.font.Font(None, 68)
        self.small_font = pygame.font.Font(None, 23)

        self.world = pygame.Rect(35, 95, settings.width - 70,
                                 settings.height - 130)
        self.state = "menu"
        self.running = True
        self.best_score = 0
        self.background = self.make_background()
        self.reset_game()

    def make_background(self) -> pygame.Surface:
        image = pygame.Surface((self.settings.width, self.settings.height))
        for y in range(self.settings.height):
            t = y / self.settings.height
            color = (
                int(15 + 4 * t),
                int(76 - 38 * t),
                int(117 - 27 * t),
            )
            pygame.draw.line(image, color, (0, y), (self.settings.width, y))

        rng = random.Random(19)
        for _ in range(100):
            x = rng.randrange(self.settings.width)
            y = rng.randrange(self.settings.height)
            radius = rng.randrange(1, 4)
            pygame.draw.circle(image, (100, 183, 197), (x, y), radius)
        return image

    def reset_game(self) -> None:
        self.score = 0
        self.level = 1
        self.oxygen = self.settings.starting_oxygen
        self.diver = Diver(self.world.center)
        self.treasures: list[Treasure] = []
        self.sharks: list[Shark] = []
        self.spawn_level()

    def spawn_level(self) -> None:
        self.treasures.clear()
        self.sharks.clear()

        for _ in range(4 + self.level):
            position = self.random_position()
            self.treasures.append(Treasure(position, random.choice((10, 15, 25))))

        for index in range(min(1 + self.level, 6)):
            position = self.random_position()
            speed = random.uniform(65, 105) + self.level * 9
            direction = random.choice((-1, 1))
            self.sharks.append(Shark(position, speed, direction))

        self.diver.position.update(self.world.center)
        self.diver.rect.center = self.world.center

    def random_position(self) -> tuple[int, int]:
        return (
            random.randint(self.world.left + 35, self.world.right - 35),
            random.randint(self.world.top + 35, self.world.bottom - 35),
        )

    def draw_text(self, text: str, font: pygame.font.Font,
                  color: tuple[int, int, int], center: tuple[int, int]) -> None:
        image = font.render(text, True, color)
        self.screen.blit(image, image.get_rect(center=center))

    def draw_hud(self) -> None:
        self.draw_text(f"Treasure: {self.score}", self.font, (255, 255, 255),
                       (115, 39))
        self.draw_text(f"Level {self.level}", self.font, (255, 255, 255),
                       (self.settings.width // 2, 39))

        bar = pygame.Rect(self.settings.width - 250, 25, 205, 25)
        pygame.draw.rect(self.screen, (15, 35, 49), bar, border_radius=8)
        fraction = max(0.0, self.oxygen / self.settings.starting_oxygen)
        fill = bar.copy()
        fill.width = round(bar.width * fraction)
        color = (91, 225, 173) if fraction > 0.3 else (255, 107, 91)
        pygame.draw.rect(self.screen, color, fill, border_radius=8)
        pygame.draw.rect(self.screen, (227, 243, 248), bar, 2, border_radius=8)
        self.draw_text("OXYGEN", self.small_font, (255, 255, 255),
                       (self.settings.width - 290, 38))

    def draw_overlay(self, title: str, lines: list[str]) -> None:
        shade = pygame.Surface((self.settings.width, self.settings.height),
                               pygame.SRCALPHA)
        shade.fill((4, 18, 31, 190))
        self.screen.blit(shade, (0, 0))
        self.draw_text(title, self.big_font, (255, 229, 153),
                       (self.settings.width // 2, 230))
        for index, line in enumerate(lines):
            self.draw_text(line, self.font, (240, 247, 250),
                           (self.settings.width // 2, 300 + index * 42))

    def update_game(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        self.diver.update(dt, keys, self.world, self.settings.diver_speed)
        self.oxygen -= dt

        for shark in self.sharks:
            shark.update(dt, self.world)
            if self.diver.rect.colliderect(shark.rect) and self.diver.invulnerable <= 0:
                self.oxygen -= 7
                self.diver.invulnerable = 1.4

        collected = [item for item in self.treasures
                     if self.diver.rect.colliderect(item.rect)]
        for item in collected:
            self.score += item.value
            self.treasures.remove(item)

        if self.oxygen <= 0:
            self.oxygen = 0
            self.best_score = max(self.best_score, self.score)
            self.state = "gameover"
        elif not self.treasures:
            self.level += 1
            self.oxygen = min(self.settings.starting_oxygen,
                              self.oxygen + 12)
            self.spawn_level()

    def draw_game(self) -> None:
        self.screen.blit(self.background, (0, 0))
        pygame.draw.rect(self.screen, (14, 53, 72), self.world, 3,
                         border_radius=12)

        for treasure in self.treasures:
            treasure.draw(self.screen)
        for shark in self.sharks:
            shark.draw(self.screen)

        self.diver.draw(self.screen)
        self.draw_hud()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.state == "playing":
                    self.state = "paused"
                elif self.state == "paused":
                    self.state = "playing"
                elif self.state in ("menu", "gameover"):
                    self.running = False

            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.state in ("menu", "gameover"):
                    self.reset_game()
                    self.state = "playing"
                elif self.state == "paused":
                    self.state = "playing"

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(self.settings.fps) / 1000.0, 0.05)

            for event in pygame.event.get():
                self.handle_event(event)

            if self.state == "playing":
                self.update_game(dt)

            self.draw_game()

            if self.state == "menu":
                self.draw_overlay("TREASURE DIVER", [
                    "Collect every treasure before your oxygen runs out.",
                    "Avoid sharks — collisions cost oxygen.",
                    "Move: WASD or arrow keys",
                    "Press ENTER to dive",
                ])
            elif self.state == "paused":
                self.draw_overlay("PAUSED", [
                    "Press ENTER or ESC to resume",
                    "Move with WASD or arrow keys",
                ])
            elif self.state == "gameover":
                self.draw_overlay("DIVE OVER", [
                    f"Final treasure score: {self.score}",
                    f"Best score this session: {self.best_score}",
                    "Press ENTER to dive again",
                    "Press ESC to quit",
                ])

            pygame.display.flip()

        pygame.quit()
        sys.exit()


def main() -> None:
    game = TreasureDiver(Settings())
    game.run()


if __name__ == "__main__":
    main()
