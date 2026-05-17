import pygame
import sys

# Initialize Pygame
pygame.init()

# Screen settings
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dragon Controlled by Keyboard")

# Load dragon image
dragon = pygame.image.load("dragon.png")
dragon = pygame.transform.scale(dragon, (150, 100))  # Resize if needed
dragon_x = WIDTH // 2
dragon_y = HEIGHT // 2

# Speed
speed = 5
# Main loop
clock = pygame.time.Clock()
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Get pressed keys
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        dragon_x -= speed
    if keys[pygame.K_RIGHT]:
        dragon_x += speed
    if keys[pygame.K_UP]:
        dragon_y -= speed
    if keys[pygame.K_DOWN]:
        dragon_y += speed

    # Prevent dragon from going outside the screen
    dragon_x = max(0, min(WIDTH - dragon.get_width(), dragon_x))
    dragon_y = max(0, min(HEIGHT - dragon.get_height(), dragon_y))

    # Draw everything
    screen.fill((135, 206, 235))  # Sky blue background
    screen.blit(dragon, (dragon_x, dragon_y))
    pygame.display.update()
    clock.tick(60)  # 60 FPS

pygame.quit()
sys.exit()
