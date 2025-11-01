import pygame
import sys
import math
import random

pygame.init()

# --- SETTINGS ---
SCREEN_WIDTH, SCREEN_HEIGHT = 800, 600
FPS = 60
SCALE_FACTOR = 1.0  # Size of Yenissaries
ANIMATION_SPEED = 20  # Animation speed (frames per second)

# --- COLORS ---
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
PURPLE = (128, 0, 128)
GRAY = (128, 128, 128)
BROWN = (139, 69, 19)

# --- LOAD IMAGES ---
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Topkapi Palace Battle")

# Load background
try:
    map_image = pygame.image.load("Map_01.png").convert()
    map_image = pygame.transform.scale(map_image, (SCREEN_WIDTH, SCREEN_HEIGHT))
except:
    print("Map image not found. Using placeholder.")
    map_image = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    map_image.fill((50, 100, 50))
    for x in range(0, SCREEN_WIDTH, 50):
        pygame.draw.line(map_image, (100, 150, 100), (x, 0), (x, SCREEN_HEIGHT))
    for y in range(0, SCREEN_HEIGHT, 50):
        pygame.draw.line(map_image, (100, 150, 100), (0, y), (SCREEN_WIDTH, y))

# Load Topkapi Palace image
def load_palace_image():
    try:
        palace_img = pygame.image.load("topkapi_palace.png").convert_alpha()
        # Scale to appropriate size
        palace_img = pygame.transform.scale(palace_img, (150, 150))
        return palace_img
    except:
        print("Palace image not found. Using placeholder.")
        palace_img = pygame.Surface((150, 150), pygame.SRCALPHA)
        pygame.draw.rect(palace_img, PURPLE, (0, 0, 150, 150))
        pygame.draw.polygon(palace_img, RED, [(75, 0), (0, 50), (150, 50)])
        return palace_img

palace_image = load_palace_image()

# Load Yenissary sprite sheets
def load_yenissary_frames(owner):
    try:
        sprite_sheet = pygame.image.load("Yenissary_red_png.png").convert_alpha()
        
        # Get the dimensions of the sprite sheet
        sheet_width, sheet_height = sprite_sheet.get_size()
        
        # Adjust frame dimensions based on your actual sprite sheet
        frame_width, frame_height = 64, 64
        
        # Calculate how many frames we can extract (both rows and columns)
        cols = sheet_width // frame_width
        rows = sheet_height // frame_height
        
        frames = []
        
        # Slice sprite sheet into frames (all rows and columns)
        for row in range(rows):
            for col in range(cols):
                try:
                    frame = sprite_sheet.subsurface((col * frame_width, row * frame_height, frame_width, frame_height))
                    # Scale the frame
                    scaled_width = int(frame_width * SCALE_FACTOR)
                    scaled_height = int(frame_height * SCALE_FACTOR)
                    frame = pygame.transform.scale(frame, (scaled_width, scaled_height))
                    
                    # Color the frame based on owner (blue for player, red for AI)
                    if owner == 0:  # Player
                        # Create a blue tint for player units
                        blue_frame = pygame.Surface((scaled_width, scaled_height), pygame.SRCALPHA)
                        blue_frame.fill((0, 0, 255, 50))  # Blue tint with transparency
                        frame.blit(blue_frame, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
                    
                    frames.append(frame)
                except ValueError:
                    break
        
        print(f"Loaded {len(frames)} frames for {'player' if owner == 0 else 'AI'}")
        return frames
    
    except Exception as e:
        print(f"Sprite sheet not found or error: {e}. Using placeholder animation.")
        frames = []
        for i in range(7):  # Create 7 placeholder frames
            frame = pygame.Surface((int(64 * SCALE_FACTOR), int(64 * SCALE_FACTOR)), pygame.SRCALPHA)
            color = BLUE if owner == 0 else RED
            pygame.draw.circle(frame, color, 
                              (int(32 * SCALE_FACTOR), int(32 * SCALE_FACTOR)), 
                              int(15 * SCALE_FACTOR))
            # Draw a simple sword that moves in different positions for each frame
            sword_angle = i * 45  # Different angle for each frame
            sword_length = 25 * SCALE_FACTOR
            end_x = int(32 * SCALE_FACTOR) + int(math.cos(math.radians(sword_angle)) * sword_length)
            end_y = int(32 * SCALE_FACTOR) - int(math.sin(math.radians(sword_angle)) * sword_length)
            pygame.draw.line(frame, (200, 200, 200), 
                            (int(32 * SCALE_FACTOR), int(32 * SCALE_FACTOR)), 
                            (end_x, end_y), 
                            int(3 * SCALE_FACTOR))
            frames.append(frame)
        return frames

# Load frames for both players
player_frames = load_yenissary_frames(0)
ai_frames = load_yenissary_frames(1)

# --- YENISSARY CLASS ---
class Yenissary:
    def __init__(self, x, y, owner, target=None):
        self.x = x
        self.y = y
        self.owner = owner  # 0 for player, 1 for AI
        self.speed = 2
        self.target = target
        self.health = 100
        self.max_health = 100
        self.attack_power = 10
        self.attack_range = 30
        self.attack_cooldown = 0
        self.frames = player_frames if owner == 0 else ai_frames
        self.frame_index = 0
        self.animation_timer = 0
        self.animation_delay = 1000 // ANIMATION_SPEED  # ms between frame changes
        self.color = BLUE if owner == 0 else RED
        self.width = self.frames[0].get_width()
        self.height = self.frames[0].get_height()

    def update(self, enemy_troops, current_time):
        # Update animation
        if current_time - self.animation_timer > self.animation_delay:
            self.frame_index = (self.frame_index + 1) % len(self.frames)
            self.animation_timer = current_time
        
        # If no target, find the closest enemy
        if not self.target or not self.target.health > 0:
            self.find_target(enemy_troops)
        
        # If we have a target, move towards it or attack
        if self.target and self.target.health > 0:
            dx = self.target.x - self.x
            dy = self.target.y - self.y
            distance = math.sqrt(dx*dx + dy*dy)
            
            if distance > self.attack_range:
                # Move towards target
                if distance > 0:
                    dx, dy = dx/distance, dy/distance
                    self.x += dx * self.speed
                    self.y += dy * self.speed
            else:
                # Attack the target
                if self.attack_cooldown <= 0:
                    self.target.health -= self.attack_power
                    self.attack_cooldown = 30  # Cooldown between attacks
                else:
                    self.attack_cooldown -= 1
        
        # Remove dead targets
        if self.target and self.target.health <= 0:
            self.target = None

    def find_target(self, enemy_troops):
        closest_dist = float('inf')
        closest_enemy = None
        
        for enemy in enemy_troops:
            if enemy.health > 0 and enemy.owner != self.owner:
                dist = math.sqrt((enemy.x - self.x)**2 + (enemy.y - self.y)**2)
                if dist < closest_dist:
                    closest_dist = dist
                    closest_enemy = enemy
        
        self.target = closest_enemy

    def draw(self, screen):
        # Draw the current animation frame
        current_frame = self.frames[self.frame_index]
        screen.blit(current_frame, (int(self.x - self.width/2), int(self.y - self.height/2)))
        
        # Draw health bar
        health_width = (self.health / self.max_health) * self.width
        pygame.draw.rect(screen, RED, (self.x - self.width/2, self.y - self.height/2 - 10, self.width, 5))
        pygame.draw.rect(screen, GREEN, (self.x - self.width/2, self.y - self.height/2 - 10, health_width, 5))

# --- PALACE CLASS ---
class Palace:
    def __init__(self, x, y, owner):
        self.x = x
        self.y = y
        self.owner = owner  # 0 for player, 1 for AI
        self.production_rate = 120  # Frames between producing units
        self.production_timer = 0
        self.health = 500
        self.max_health = 500
        self.image = palace_image
        self.width = self.image.get_width()
        self.height = self.image.get_height()

    def update(self):
        self.production_timer += 1

    def produce_unit(self, troops, current_time):
        if self.production_timer >= self.production_rate:
            self.production_timer = 0
            # Spawn a new Yenissary near the palace
            spawn_x = self.x + random.randint(-50, 50)
            spawn_y = self.y + random.randint(-50, 50)
            return Yenissary(spawn_x, spawn_y, self.owner)
        return None

    def draw(self, screen):
        # Draw the palace
        screen.blit(self.image, (int(self.x - self.width/2), int(self.y - self.height/2)))
        
        # Draw health bar
        health_width = (self.health / self.max_health) * self.width
        pygame.draw.rect(screen, RED, (self.x - self.width/2, self.y - self.height/2 - 15, self.width, 8))
        pygame.draw.rect(screen, GREEN, (self.x - self.width/2, self.y - self.height/2 - 15, health_width, 8))
        
        # Draw owner indicator
        owner_color = BLUE if self.owner == 0 else RED
        pygame.draw.circle(screen, owner_color, (self.x, self.y), 5)

# --- GAME CLASS ---
class Game:
    def __init__(self):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 24)
        
        # Create palaces
        self.player_palace = Palace(200, SCREEN_HEIGHT//2, 0)
        self.ai_palace = Palace(SCREEN_WIDTH - 200, SCREEN_HEIGHT//2, 1)
        
        # Create troops lists
        self.player_troops = []
        self.ai_troops = []
        
        # Game state
        self.game_over = False
        self.winner = None
        self.current_time = 0

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Manually produce a unit for player (for testing)
                    self.player_troops.append(Yenissary(
                        self.player_palace.x + random.randint(-50, 50),
                        self.player_palace.y + random.randint(-50, 50),
                        0
                    ))
                elif event.key == pygame.K_r and self.game_over:
                    # Restart game
                    self.__init__()
        return True

    def update(self):
        if self.game_over:
            return
        
        self.current_time = pygame.time.get_ticks()
        
        # Update palaces
        self.player_palace.update()
        self.ai_palace.update()
        
        # Produce units
        player_unit = self.player_palace.produce_unit(self.player_troops, self.current_time)
        if player_unit:
            self.player_troops.append(player_unit)
            
        ai_unit = self.ai_palace.produce_unit(self.ai_troops, self.current_time)
        if ai_unit:
            self.ai_troops.append(ai_unit)
        
        # Update troops
        for troop in self.player_troops[:]:
            troop.update(self.ai_troops, self.current_time)
            if troop.health <= 0:
                self.player_troops.remove(troop)
                
        for troop in self.ai_troops[:]:
            troop.update(self.player_troops, self.current_time)
            if troop.health <= 0:
                self.ai_troops.remove(troop)
        
        # Check for game over
        if self.player_palace.health <= 0:
            self.game_over = True
            self.winner = 1  # AI wins
            
        if self.ai_palace.health <= 0:
            self.game_over = True
            self.winner = 0  # Player wins

    def draw(self):
        # Draw background
        self.screen.blit(map_image, (0, 0))
        
        # Draw palaces
        self.player_palace.draw(self.screen)
        self.ai_palace.draw(self.screen)
        
        # Draw troops
        for troop in self.player_troops + self.ai_troops:
            troop.draw(self.screen)
        
        # Draw UI
        player_count = self.font.render(f"Player Troops: {len(self.player_troops)}", True, BLUE)
        ai_count = self.font.render(f"AI Troops: {len(self.ai_troops)}", True, RED)
        self.screen.blit(player_count, (10, 10))
        self.screen.blit(ai_count, (10, 40))
        
        # Draw game over message
        if self.game_over:
            message = "You Win!" if self.winner == 0 else "AI Wins!"
            text = self.font.render(message, True, WHITE)
            text_bg = pygame.Surface((text.get_width() + 20, text.get_height() + 20))
            text_bg.fill(BLACK)
            text_bg.set_alpha(180)
            self.screen.blit(text_bg, (SCREEN_WIDTH//2 - text_bg.get_width()//2, 
                                      SCREEN_HEIGHT//2 - text_bg.get_height()//2))
            self.screen.blit(text, (SCREEN_WIDTH//2 - text.get_width()//2, 
                                   SCREEN_HEIGHT//2 - text.get_height()//2))
            
            restart_text = self.font.render("Press R to restart", True, WHITE)
            self.screen.blit(restart_text, (SCREEN_WIDTH//2 - restart_text.get_width()//2, 
                                           SCREEN_HEIGHT//2 + 50))

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)

# Run the game
if __name__ == "__main__":
    game = Game()
    game.run()
    pygame.quit()
    sys.exit()