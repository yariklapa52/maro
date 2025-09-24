import pygame
import sys
import random
import os

# Инициализация Pygame
pygame.init()

# Константы
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 400
FPS = 60
GRAVITY = 0.8
JUMP_STRENGTH = -16
PLAYER_SPEED = 5
SCROLL_THRESHOLD = 200
SHOW_LABELS = False

# Цвета
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 120, 255)
BROWN = (139, 69, 19)
SKY_BLUE = (135, 206, 235)
YELLOW = (255, 255, 0)
DARK_RED = (180, 0, 0)
LIGHT_GREEN = (100, 255, 100)
DARK_GREEN = (0, 150, 0)

# Создание экрана
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Гриб против Марио - Кастомные спрайты")
clock = pygame.time.Clock()

# Создаем папку для спрайтов если её нет
if not os.path.exists('sprites'):
    os.makedirs('sprites')

# Функция загрузки изображений с fallback
def load_image(filename, default_size=(40, 40), default_color=RED):
    try:
        image = pygame.image.load(f'sprites/{filename}').convert_alpha()
        return image
    except:
        print(f"Файл 'sprites/{filename}' не найден. Создаю placeholder.")
        # Создаем placeholder изображение
        surface = pygame.Surface(default_size, pygame.SRCALPHA)
        if default_color:
            surface.fill(default_color)
        # Без отладочного текста на плейсхолдере
        return surface

# Класс игрока (Гриб)
class MushroomPlayer(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = load_image('mushroom.png', (40, 40), RED)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.velocity_y = 0
        self.on_ground = False
        self.direction = 1
        self.health = 100  # Здоровье игрока
        self.max_health = 100
        self.invincible = False  # Неуязвимость после получения урона
        self.invincible_timer = 0
        self.hurt_timer = 0
        
    def update(self, platforms, camera_x):
        # Гравитация
        self.velocity_y += GRAVITY
        self.rect.y += self.velocity_y
        
        # Проверка столкновений с платформами
        self.on_ground = False
        for platform in platforms:
            if pygame.sprite.collide_rect(self, platform):
                if self.velocity_y > 0:  # Падение вниз
                    self.rect.bottom = platform.rect.top
                    self.on_ground = True
                    self.velocity_y = 0
                elif self.velocity_y < 0:  # Движение вверх
                    self.rect.top = platform.rect.bottom
                    self.velocity_y = 0
        
        # Ограничение выхода за нижнюю границу
        if self.rect.bottom > SCREEN_HEIGHT:
            self.rect.bottom = SCREEN_HEIGHT
            self.on_ground = True
            self.velocity_y = 0
            
        # Обновление таймера неуязвимости
        if self.invincible:
            self.invincible_timer -= 1
            self.hurt_timer -= 1
            if self.invincible_timer <= 0:
                self.invincible = False
                # Восстанавливаем нормальный цвет
                if hasattr(self, 'original_image'):
                    self.image = self.original_image.copy()
    
    def take_damage(self, damage):
        if not self.invincible and self.health > 0:
            self.health -= damage
            self.health = max(0, self.health)
            
            # Активируем неуязвимость
            self.invincible = True
            self.invincible_timer = 60  # 1 секунда неуязвимости (60 FPS)
            self.hurt_timer = 10  # Мигание при получении урона
            
            # Сохраняем оригинальное изображение для эффекта мигания
            if not hasattr(self, 'original_image'):
                self.original_image = self.image.copy()
            
            # Эффект получения урона - красный цвет
            self.image = self.original_image.copy()
            red_overlay = pygame.Surface(self.image.get_size(), pygame.SRCALPHA)
            red_overlay.fill((255, 0, 0, 100))  # Красный с прозрачностью
            self.image.blit(red_overlay, (0, 0))
            
            return True
        return False
    
    def heal(self, amount):
        self.health += amount
        self.health = min(self.health, self.max_health)
        
        # Эффект лечения - зеленый цвет
        if hasattr(self, 'original_image'):
            self.image = self.original_image.copy()
        green_overlay = pygame.Surface(self.image.get_size(), pygame.SRCALPHA)
        green_overlay.fill((0, 255, 0, 80))  # Зеленый с прозрачностью
        self.image.blit(green_overlay, (0, 0))
    
    def jump(self):
        if self.on_ground:
            self.velocity_y = JUMP_STRENGTH
    
    def move(self, dx):
        self.rect.x += dx
        self.direction = 1 if dx > 0 else -1 if dx < 0 else self.direction
        
        # Эффект мигания при неуязвимости
        if self.invincible and self.hurt_timer <= 0:
            self.hurt_timer = 10
            if self.image.get_at((0, 0))[3] > 0:  # Проверяем прозрачность
                # Делаем полупрозрачным
                self.image.set_alpha(100)
            else:
                # Восстанавливаем прозрачность
                self.image.set_alpha(255)

# Класс врага (Марио)
class MarioEnemy(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = load_image('mario.png', (35, 50), RED)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.direction = -1
        self.speed = 2
        self.damage = 20  # Урон от врага
        
    def update(self, camera_x):
        self.rect.x += self.direction * self.speed
        
        # Корректируем отображение для проверки границ
        display_x = self.rect.x - camera_x
        
        # Изменение направления при достижении границ экрана
        if display_x <= 0 or display_x >= SCREEN_WIDTH - self.rect.width:
            self.direction *= -1

# Класс платформы
class Platform(pygame.sprite.Sprite):
    def __init__(self, x, y, width, height):
        super().__init__()
        # Пробуем загрузить текстуру платформы
        self.image = load_image('platform.png', (width, height), BROWN)
        
        # Если используется placeholder, добавляем текстуру
        if self.image.get_size() == (width, height) and self.image.get_at((0, 0))[:3] == BROWN:
            for i in range(0, width, 20):
                for j in range(0, height, 10):
                    pygame.draw.rect(self.image, (120, 50, 10), (i, j, 18, 8), 1)
        
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y

# Класс фона
class Background(pygame.sprite.Sprite):
    def __init__(self, image_file, x, y):
        super().__init__()
        self.image = load_image(image_file, (SCREEN_WIDTH, SCREEN_HEIGHT), SKY_BLUE)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y

# Класс финиша
class FinishFlag(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = load_image('flag.png', (30, 200), YELLOW)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y

# Класс монетки
class Coin(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = load_image('coin.png', (20, 20), YELLOW)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.heal_amount = 10  # Количество здоровья за монетку
        
    def collect(self, player):
        player.heal(self.heal_amount)
        self.kill()
        return True

# Класс сердца для здоровья
class Heart(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = load_image('heart.png', (25, 25), RED)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.heal_amount = 25  # Больше здоровья за сердце
        
    def collect(self, player):
        player.heal(self.heal_amount)
        self.kill()
        return True

# Класс зеленой аптечки
class Medkit(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = load_image('medkit.png', (30, 25), GREEN)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.heal_amount = 50  # Большое количество здоровья за аптечку
        
    def collect(self, player):
        player.heal(self.heal_amount)
        self.kill()
        return True

# Класс для отображения полоски здоровья
class HealthBar:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.border_color = BLACK
        self.background_color = DARK_RED
        self.health_color = GREEN
        self.low_health_color = RED
        
    def draw(self, screen, current_health, max_health):
        # Рисуем фон полоски
        pygame.draw.rect(screen, self.border_color, (self.x-2, self.y-2, self.width+4, self.height+4))
        pygame.draw.rect(screen, self.background_color, (self.x, self.y, self.width, self.height))
        
        # Рисуем текущее здоровье
        health_width = int((current_health / max_health) * self.width)
        if health_width > 0:
            # Меняем цвет при низком здоровье
            color = self.low_health_color if current_health < max_health * 0.3 else self.health_color
            pygame.draw.rect(screen, color, (self.x, self.y, health_width, self.height))
        
        # Текст здоровья скрыт

# Создание мира
def create_world():
    all_sprites = pygame.sprite.Group()
    platforms = pygame.sprite.Group()
    enemies = pygame.sprite.Group()
    coins = pygame.sprite.Group()
    hearts = pygame.sprite.Group()
    medkits = pygame.sprite.Group()  # Группа для аптечек
    finish_flag = pygame.sprite.GroupSingle()
    
    # Фон
    background = Background('background.png', 0, 0)
    all_sprites.add(background)
    
    # Земля
    for i in range(0, 3000, 100):
        platform = Platform(i, SCREEN_HEIGHT - 40, 100, 40)
        all_sprites.add(platform)
        platforms.add(platform)
    
    # Платформы уровня
    platform_positions = [
        (200, 300, 100, 20), (400, 250, 100, 20), (600, 200, 100, 20),
        (800, 250, 100, 20), (1000, 300, 100, 20), (1200, 250, 100, 20),
        (1400, 200, 100, 20), (1600, 250, 100, 20), (1800, 300, 100, 20),
        (2000, 250, 200, 20), (2300, 200, 100, 20), (2500, 150, 100, 20),
        (2700, 100, 100, 20), (2800, SCREEN_HEIGHT - 40, 200, 40)
    ]
    
    for x, y, w, h in platform_positions:
        platform = Platform(x, y, w, h)
        all_sprites.add(platform)
        platforms.add(platform)
    
    # Враги
    enemy_positions = [
        (300, SCREEN_HEIGHT - 90), (700, SCREEN_HEIGHT - 90), (1100, SCREEN_HEIGHT - 90),
        (1500, SCREEN_HEIGHT - 90), (1900, SCREEN_HEIGHT - 90), (2200, 150),
        (2600, 50)
    ]
    
    for x, y in enemy_positions:
        enemy = MarioEnemy(x, y)
        all_sprites.add(enemy)
        enemies.add(enemy)
    
    # Монетки
    coin_positions = [
        (250, 250), (450, 200), (650, 150),
        (850, 200), (1050, 250), (1250, 200),
        (1450, 150), (1650, 200), (1850, 250),
        (2050, 200), (2350, 150), (2550, 100),
        (2750, 50)
    ]
    
    for x, y in coin_positions:
        coin = Coin(x, y)
        all_sprites.add(coin)
        coins.add(coin)
    
    # Сердца для здоровья
    heart_positions = [
        (500, 200), (1500, 150), (2500, 80)
    ]
    
    for x, y in heart_positions:
        heart = Heart(x, y)
        all_sprites.add(heart)
        hearts.add(heart)
    
    # Зеленые аптечки
    medkit_positions = [
        (900, 200), (1700, 200), (2400, 100)
    ]
    
    for x, y in medkit_positions:
        medkit = Medkit(x, y)
        all_sprites.add(medkit)
        medkits.add(medkit)
    
    # Финишный флаг
    flag = FinishFlag(2900, SCREEN_HEIGHT - 240)
    all_sprites.add(flag)
    finish_flag.add(flag)
    
    return all_sprites, platforms, enemies, coins, hearts, medkits, finish_flag

# Основная игра
def main():
    # Создание мира
    all_sprites, platforms, enemies, coins, hearts, medkits, finish_flag = create_world()
    
    # Создание игрока
    player = MushroomPlayer(100, SCREEN_HEIGHT - 100)
    all_sprites.add(player)
    
    # Создание полоски здоровья
    health_bar = HealthBar(10, 80, 200, 20)
    
    # Переменные игры
    camera_x = 0
    score = 0
    coins_collected = 0
    game_over = False
    level_complete = False
    font = pygame.font.Font(None, 36)
    
    # Инструкция (шрифт нужен только если показываем надписи)
    instruction_font = pygame.font.Font(None, 24) if SHOW_LABELS else None
    
    # Игровой цикл
    running = True
    while running:
        # Обработка событий
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and not game_over and not level_complete:
                    player.jump()
                if event.key == pygame.K_r and (game_over or level_complete):
                    # Рестарт игры
                    return main()
        
        if not game_over and not level_complete:
            # Движение игрока
            keys = pygame.key.get_pressed()
            dx = 0
            if keys[pygame.K_LEFT]:
                dx = -PLAYER_SPEED
            if keys[pygame.K_RIGHT]:
                dx = PLAYER_SPEED
            
            player.move(dx)
            
            # Обновление камеры
            if player.rect.right > SCREEN_WIDTH - SCROLL_THRESHOLD and dx > 0:
                camera_x += dx
            elif player.rect.left < SCROLL_THRESHOLD and dx < 0 and camera_x > 0:
                camera_x += dx
            
            # Ограничиваем камеру
            camera_x = max(0, min(camera_x, 3000 - SCREEN_WIDTH))
            
            # Обновление спрайтов
            player.update(platforms, camera_x)
            for enemy in enemies:
                enemy.update(camera_x)
            
            # Сбор монеток
            coin_hits = pygame.sprite.spritecollide(player, coins, False)
            for coin in coin_hits:
                if coin.collect(player):
                    score += 50
                    coins_collected += 1
            
            # Сбор сердец
            heart_hits = pygame.sprite.spritecollide(player, hearts, False)
            for heart in heart_hits:
                if heart.collect(player):
                    score += 100
            
            # Сбор аптечек
            medkit_hits = pygame.sprite.spritecollide(player, medkits, False)
            for medkit in medkit_hits:
                if medkit.collect(player):
                    score += 150  # Больше очков за аптечку
            
            # Проверка столкновений с врагами
            hits = pygame.sprite.spritecollide(player, enemies, False)
            for hit in hits:
                if player.velocity_y > 0 and player.rect.bottom < hit.rect.centery:
                    score += 100
                    enemies.remove(hit)
                    all_sprites.remove(hit)
                    player.velocity_y = JUMP_STRENGTH / 2
                else:
                    if player.take_damage(hit.damage):
                        # Отбрасывание игрока при получении урона
                        player.velocity_y = JUMP_STRENGTH / 1.5
                        player.rect.x += -10 if player.direction == 1 else 10
            
            # Проверка достижения финиша
            if pygame.sprite.collide_rect(player, finish_flag.sprite):
                level_complete = True
                score += 1000
            
            # Проверка смерти игрока
            if player.health <= 0:
                game_over = True
        
        # Рендеринг
        screen.fill(SKY_BLUE)
        
        # Рисуем все спрайты с учетом камеры
        for sprite in all_sprites:
            screen_x = sprite.rect.x - camera_x
            screen_y = sprite.rect.y
            
            # Рисуем только видимые объекты
            if -200 <= screen_x <= SCREEN_WIDTH + 200:
                screen.blit(sprite.image, (screen_x, screen_y))
        
        # Отображение информации (скрыто при SHOW_LABELS=False)
        if SHOW_LABELS:
            score_text = font.render(f"Счет: {score}", True, BLACK)
            screen.blit(score_text, (10, 10))
            
            coins_text = font.render(f"Монеты: {coins_collected}", True, BLACK)
            screen.blit(coins_text, (10, 50))
        
        # Полоска здоровья
        health_bar.draw(screen, player.health, player.max_health)
        
        # Инструкция по добавлению спрайтов
        if SHOW_LABELS and not os.path.exists('sprites'):
            instruction = instruction_font.render("Создана папка 'sprites'. Добавьте свои изображения!", True, BLACK)
            screen.blit(instruction, (SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT - 30))
        
        # Сообщения о состоянии игры
        if SHOW_LABELS and game_over:
            game_over_text = font.render("ИГРА ОКОНЧЕНА! Нажми R для рестарта", True, RED)
            screen.blit(game_over_text, (SCREEN_WIDTH // 2 - 180, SCREEN_HEIGHT // 2))
        
        if SHOW_LABELS and level_complete:
            complete_text = font.render("УРОВЕНЬ ПРОЙДЕН! Нажми R для рестарта", True, GREEN)
            screen.blit(complete_text, (SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2))
        
        # Обновление экрана
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
