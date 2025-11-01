import pygame
import sys
import math
import random
from typing import List, Tuple, Optional, Set
from dataclasses import dataclass
from enum import Enum

# Initialize pygame
pygame.init()

# Game constants
SCREEN_WIDTH, SCREEN_HEIGHT = 1200, 800
FPS = 60
SCALE_FACTOR = 1.0  # Scale for Yenissary sprites (1.0 = original size)

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 100, 255)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)
DARK_GREEN = (0, 150, 0)
LIGHT_BLUE = (100, 200, 255)

class Team(Enum):
    PLAYER = 0
    AI = 1

@dataclass
class Connection:
    """Represents a connection between two buildings"""
    building_a: 'Building'
    building_b: 'Building'
    team: Team
    spawn_timer: float = 0.0  # Timer for spawning troops
    spawn_rate: float = 0.3  # Spawn a troop every 0.3 seconds
    
    def get_path_points(self, num_points: int = 50) -> List[Tuple[float, float]]:
        """Get interpolated points along the connection path"""
        x1, y1 = self.building_a.x, self.building_a.y
        x2, y2 = self.building_b.x, self.building_b.y
        
        points = []
        for i in range(num_points + 1):
            t = i / num_points
            x = x1 + (x2 - x1) * t
            y = y1 + (y2 - y1) * t
            points.append((x, y))
        return points
    
    def draw(self, screen: pygame.Surface):
        """Draw the connection line"""
        color = GREEN if self.team == Team.PLAYER else RED
        pygame.draw.line(screen, color, 
                        (self.building_a.x, self.building_a.y),
                        (self.building_b.x, self.building_b.y), 3)

class Projectile:
    """Projectile fired by towers"""
    def __init__(self, x: float, y: float, target_x: float, target_y: float, 
                 projectile_type: str, team: Team, damage: int):
        self.x = x
        self.y = y
        self.target_x = target_x
        self.target_y = target_y
        self.projectile_type = projectile_type  # 'arrow' or 'cannonball'
        self.team = team
        self.damage = damage
        self.speed = 300 if projectile_type == 'arrow' else 200  # pixels per second
        self.alive = True
        self.max_distance = 500  # Max travel distance
        self.distance_traveled = 0
    
    def update(self, dt: float):
        """Update projectile position"""
        if not self.alive:
            return
        
        # Calculate direction
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.sqrt(dx*dx + dy*dy)
        
        if dist < 5:  # Reached target
            self.alive = False
            return
        
        # Move towards target
        move_dist = self.speed * dt
        self.distance_traveled += move_dist
        
        if self.distance_traveled > self.max_distance:
            self.alive = False
            return
        
        if move_dist > dist:
            move_dist = dist
        
        self.x += (dx / dist) * move_dist
        self.y += (dy / dist) * move_dist
    
    def draw(self, screen: pygame.Surface):
        """Draw the projectile"""
        if not self.alive:
            return
        
        color = GREEN if self.team == Team.PLAYER else RED
        
        if self.projectile_type == 'arrow':
            # Draw arrow as a line
            dx = self.target_x - self.x
            dy = self.target_y - self.y
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > 0:
                end_x = self.x + (dx / dist) * 10
                end_y = self.y + (dy / dist) * 10
                pygame.draw.line(screen, color, (self.x, self.y), (end_x, end_y), 2)
        else:  # cannonball
            pygame.draw.circle(screen, BLACK, (int(self.x), int(self.y)), 6)
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), 5)

class Building:
    """Base class for all buildings"""
    def __init__(self, x: int, y: int, team: Optional[Team], image: pygame.Surface, building_type: str):
        self.x = x
        self.y = y
        self.team = team  # Can be None for neutral buildings
        self.original_team = team  # Remember original owner
        self.image = image
        self.building_type = building_type
        self.health = 100
        self.max_health = 100
        self.troops = 0  # Number of troops stationed here
        self.max_troops = 20
        self.production_rate = 0  # Troops produced per second
        self.production_timer = 0
        self.connections: List[Connection] = []
        self.conquest_requirement = 5  # Troops needed to conquer
        self.is_neutral = (team is None)  # Track if building is neutral
        
        # Tower-specific properties
        self.attack_cooldown = 0
        self.attack_range = 0
        self.attack_speed = 0  # attacks per second
        self.attack_damage = 0
        
        # Set properties based on building type
        if building_type == "palace":
            self.max_health = 1000
            self.health = 1000
            self.production_rate = 1.0  # 1 troop per second
            self.max_troops = 50
            self.conquest_requirement = 7
        elif building_type == "tent":
            self.max_health = 300
            self.health = 300
            self.production_rate = 0.5
            self.max_troops = 30
            self.conquest_requirement = 2
        elif building_type == "archer":
            self.max_health = 400
            self.health = 400
            self.production_rate = 0
            self.max_troops = 20
            self.conquest_requirement = 5
            self.attack_range = 200  # pixels
            self.attack_speed = 0.5  # 0.5 attacks per second (every 2 seconds)
            self.attack_damage = 100  # One shot kills a yenissary
        elif building_type == "cannon":
            self.attack_range = 250  # pixels
            self.attack_speed = 0.2  # 0.2 attacks per second (every 5 seconds)
            self.attack_damage = 100
    
    def update(self, dt: float, game: 'TowerTacticsGame' = None):
        """Update building state"""
        # Palace production with tent bonus (other buildings don't produce automatically)
        if self.building_type == "palace" and self.production_rate > 0:
            # Get production bonus from connected tents
            tent_bonus = self.get_connected_tent_bonus()
            
            # Update production timer
            self.production_timer += dt
            production_interval = 1.0 / (self.production_rate * tent_bonus)
            
            # Generate new troops based on number of connections
            if self.production_timer >= production_interval and self.connections:
                self.production_timer = 0
                
                # Count valid connections (allies or neutral)
                valid_connections = 0
                for connection in self.connections:
                    target = connection.building_b if connection.building_a == self else connection.building_a
                    if target.team == self.team or target.team is None:
                        valid_connections += 1
                
                # Generate one troop per valid connection
                self.troops += valid_connections
                # Ensure we don't exceed max troops
                self.troops = min(self.troops, self.max_troops)
        
        # Distribute troops to connected buildings (happens every frame for smooth distribution)
        if self.building_type == "palace" and self.troops > 0 and self.connections:
            distribution_interval = 0.3  # Send troops every 0.3 seconds
            if not hasattr(self, 'distribution_timer'):
                self.distribution_timer = 0
            
            self.distribution_timer += dt
            if self.distribution_timer >= distribution_interval:
                self.distribution_timer = 0
                
                # Send one troop to each connected building (if we have enough troops)
                troops_to_send = min(len(self.connections), self.troops)
                
                for _ in range(troops_to_send):
                    if self.troops <= 0:
                        break
                        
                    # Find a random connection to send a troop to
                    valid_connections = []
                    for connection in self.connections:
                        target = connection.building_b if connection.building_a == self else connection.building_a
                        if target.team == self.team or target.team is None:
                            valid_connections.append(connection)
                    
                    if valid_connections:
                        connection = random.choice(valid_connections)
                        target = connection.building_b if connection.building_a == self else connection.building_a
                        self.troops -= 1
                        path_points = connection.get_path_points()
                        frames = game.player_frames if self.team == Team.PLAYER else game.ai_frames
                        troop = Yenissary(self.x, self.y, self.team, target, path_points, frames)
                        game.troops.append(troop)
        
        # Tower attack logic
        if game and self.team is not None:
            self.attack_cooldown -= dt
            
            if self.building_type == "archer" and self.attack_cooldown <= 0:
                # Archer tower attacks enemy troops (but not those in tents)
                target_troop = self.find_nearest_enemy_troop(game.troops, game.buildings)
                if target_troop:
                    self.attack_cooldown = 1.0 / self.attack_speed
                    # Create arrow projectile
                    projectile = Projectile(self.x, self.y, target_troop.x, target_troop.y,
                                          'arrow', self.team, self.attack_damage)
                    game.projectiles.append(projectile)
            
            elif self.building_type == "cannon" and self.attack_cooldown <= 0:
                # Cannon tower attacks enemy buildings (except palaces)
                target_building = self.find_nearest_enemy_building(game.buildings)
                if target_building:
                    self.attack_cooldown = 1.0 / self.attack_speed
                    # Create cannonball projectile
                    projectile = Projectile(self.x, self.y, target_building.x, target_building.y,
                                          'cannonball', self.team, self.attack_damage)
                    game.projectiles.append(projectile)
    
    def find_nearest_enemy_troop(self, troops: List['Yenissary'], buildings: List['Building']) -> Optional['Yenissary']:
        """Find the nearest enemy troop within attack range"""
        nearest = None
        min_dist = self.attack_range
        
        for troop in troops:
            if troop.team != self.team and troop.alive:
                dist = math.sqrt((troop.x - self.x)**2 + (troop.y - self.y)**2)
                if dist <= min_dist:
                    min_dist = dist
                    nearest = troop
        
        return nearest
    
    def find_nearest_enemy_building(self, buildings: List['Building']) -> Optional['Building']:
        """Find the nearest enemy building within attack range (excluding palaces)"""
        nearest = None
        min_dist = self.attack_range
        
        for building in buildings:
            # Only target enemy buildings that are not palaces
            if (building.team != self.team and 
                building.team is not None and 
                building.building_type != "palace"):
                dist = math.sqrt((building.x - self.x)**2 + (building.y - self.y)**2)
                if dist <= min_dist:
                    min_dist = dist
                    nearest = building
        
        return nearest
    
    def send_troops(self, target: 'Building', percentage: float = 0.5):
        """Send troops to another building (legacy method, not used in continuous flow)"""
        num_troops = int(self.troops * percentage)
        if num_troops > 0:
            self.troops -= num_troops
            return num_troops
        return 0
    
    def get_connected_tent_bonus(self) -> float:
        """Calculate bonus from connected tents"""
        if not hasattr(self, 'connections') or self.building_type != "palace":
            return 1.0
        
        tent_bonus = 1.0  # Base 100% production
        for connection in self.connections:
            other = connection.building_b if connection.building_a == self else connection.building_a
            if other.building_type == "tent" and other.team == self.team:
                tent_bonus += 0.1  # 10% bonus per connected tent
        
        return min(tent_bonus, 2.0)  # Cap at 200% bonus
        
    def get_tent_production_bonus(self, game: 'TowerTacticsGame') -> float:
        """Legacy method - use get_connected_tent_bonus instead"""
        return self.get_connected_tent_bonus()
    
    def can_send_troop(self) -> bool:
        """Check if building can send a single troop"""
        # Need at least 2 troops to send one (keep at least 1 for defense)
        return self.troops >= 2
    
    def draw(self, screen: pygame.Surface):
        """Draw the building"""
        # Draw building image
        img_rect = self.image.get_rect(center=(self.x, self.y))
        screen.blit(self.image, img_rect)
        
        # Draw team indicator circle
        if self.team == Team.PLAYER:
            color = GREEN
        elif self.team == Team.AI:
            color = RED
        else:
            color = GRAY  # Neutral buildings
        
        pygame.draw.circle(screen, color, (self.x, self.y), 8, 3)
        
        # Draw troop count
        font = pygame.font.SysFont(None, 24)
        troop_text = font.render(str(self.troops), True, WHITE)
        text_rect = troop_text.get_rect(center=(self.x, self.y + 50))
        
        # Background for text
        bg_rect = text_rect.inflate(10, 5)
        pygame.draw.rect(screen, BLACK, bg_rect)
        pygame.draw.rect(screen, color, bg_rect, 2)
        screen.blit(troop_text, text_rect)
        
        # Draw health bar
        bar_width = 60
        bar_height = 5
        health_ratio = self.health / self.max_health
        
        bar_x = self.x - bar_width // 2
        bar_y = self.y - 60
        
        pygame.draw.rect(screen, RED, (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(screen, GREEN, (bar_x, bar_y, int(bar_width * health_ratio), bar_height))

class Yenissary:
    """Troop unit that moves along connections"""
    def __init__(self, x: float, y: float, team: Team, target: Building, 
                 path_points: List[Tuple[float, float]], frames: List[pygame.Surface]):
        self.x = x
        self.y = y
        self.team = team
        self.target = target
        self.path_points = path_points
        self.path_index = 0
        self.speed = 100  # pixels per second
        self.health = 100
        self.max_health = 100
        self.frames = frames
        self.frame_index = 0
        self.animation_timer = 0
        self.animation_speed = 10  # frames per second
        self.alive = True
        self.fighting = False
        self.fight_target: Optional['Yenissary'] = None
        self.attack_cooldown = 0
        self.attack_speed = 1.0  # attacks per second
        self.damage = 20
    
    def update(self, dt: float, enemy_troops: List['Yenissary']):
        """Update yenissary state"""
        if not self.alive:
            return
        
        # Update animation
        self.animation_timer += dt * self.animation_speed
        if self.animation_timer >= 1.0:
            self.animation_timer = 0
            self.frame_index = (self.frame_index + 1) % len(self.frames)
        
        # Check for nearby enemies to fight
        self.fighting = False
        for enemy in enemy_troops:
            if enemy.team != self.team and enemy.alive:
                dist = math.sqrt((enemy.x - self.x)**2 + (enemy.y - self.y)**2)
                if dist < 30:  # Fight range
                    self.fighting = True
                    self.fight_target = enemy
                    
                    # Attack
                    self.attack_cooldown -= dt
                    if self.attack_cooldown <= 0:
                        self.attack_cooldown = 1.0 / self.attack_speed
                        enemy.health -= self.damage
                        if enemy.health <= 0:
                            enemy.alive = False
                    break
        
        # Move along path if not fighting
        if not self.fighting and self.path_index < len(self.path_points):
            target_x, target_y = self.path_points[self.path_index]
            dx = target_x - self.x
            dy = target_y - self.y
            dist = math.sqrt(dx*dx + dy*dy)
            
            if dist < 5:  # Reached waypoint
                self.path_index += 1
                if self.path_index >= len(self.path_points):
                    # Reached target building
                    self.alive = False
                    return
            else:
                # Move towards waypoint
                move_dist = self.speed * dt
                if move_dist > dist:
                    move_dist = dist
                
                self.x += (dx / dist) * move_dist
                self.y += (dy / dist) * move_dist
    
    def draw(self, screen: pygame.Surface):
        """Draw the yenissary"""
        if not self.alive:
            return
        
        # Draw current animation frame
        frame = self.frames[self.frame_index]
        frame_rect = frame.get_rect(center=(int(self.x), int(self.y)))
        screen.blit(frame, frame_rect)
        
        # Draw health bar
        bar_width = 20
        bar_height = 3
        health_ratio = self.health / self.max_health
        
        bar_x = self.x - bar_width // 2
        bar_y = self.y - 25
        
        pygame.draw.rect(screen, RED, (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(screen, GREEN, (bar_x, bar_y, int(bar_width * health_ratio), bar_height))

class TowerTacticsGame:
    """Main game class"""
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Tower Tactics")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 28)
        
        # Load assets
        self.load_assets()
        
        # Game state
        self.buildings: List[Building] = []
        self.connections: List[Connection] = []
        self.troops: List[Yenissary] = []
        self.projectiles: List[Projectile] = []
        self.selected_building: Optional[Building] = None
        self.connecting_from: Optional[Building] = None
        self.running = True
        self.game_over = False
        self.winner: Optional[Team] = None
        
        # Turn-based gameplay
        self.current_turn = Team.PLAYER  # Player goes first
        self.turn_complete = False
        
        # Initialize game
        self.setup_game()
    
    def load_assets(self):
        """Load game assets"""
        # Load building images
        self.images = {}
        try:
            self.images['palace'] = self.load_image('assets/buildings/topkapi_palace.png', (100, 100))
            self.images['tent'] = self.load_image('assets/buildings/tent.png', (60, 60))
            self.images['archer'] = self.load_image('assets/buildings/archer_tower.png', (50, 70))
            self.images['cannon'] = self.load_image('assets/buildings/cannon_tower.png', (50, 70))
        except Exception as e:
            print(f"Error loading building images: {e}")
            # Create placeholder images
            for key in ['palace', 'tent', 'archer', 'cannon']:
                self.images[key] = pygame.Surface((60, 60))
                self.images[key].fill((random.randint(100, 200), random.randint(100, 200), random.randint(100, 200)))
        
        # Load Yenissary sprite sheets
        self.player_frames = self.load_yenissary_frames('assets/units/green_yenissary.png', Team.PLAYER)
        self.ai_frames = self.load_yenissary_frames('assets/units/red_yenissary.png', Team.AI)
    
    def load_image(self, path: str, size: Tuple[int, int]) -> pygame.Surface:
        """Load and scale an image"""
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, size)
    
    def load_yenissary_frames(self, path: str, team: Team) -> List[pygame.Surface]:
        """Load yenissary animation frames from sprite sheet (720x960 with 240x240 frames)"""
        try:
            sprite_sheet = pygame.image.load(path).convert_alpha()
            sheet_width, sheet_height = sprite_sheet.get_size()
            
            print(f"Sprite sheet size: {sheet_width}x{sheet_height}")
            
            # 720×960 sprite sheet with 3×4 grid of 240×240 frames
            frame_width = 240   # Each frame is 240×240
            frame_height = 240
            
            print(f"Grid layout: 3 columns × 4 rows = 12 cells")
            print(f"Each frame: {frame_width}x{frame_height} pixels")
            
            frames = []
            frame_count = 0
            
            # Extract frames from 3×4 grid (720×960 sheet)
            for row in range(4):  # 4 rows
                for col in range(3):  # 3 columns
                    if frame_count >= 10:  # Only load first 10 frames
                        break
                    
                    x = col * frame_width
                    y = row * frame_height
                    
                    # Make sure we don't go out of bounds
                    if x + frame_width <= sheet_width and y + frame_height <= sheet_height:
                        try:
                            frame = sprite_sheet.subsurface((x, y, frame_width, frame_height))
                            
                            # Scale down for game display (240x240 is too big)
                            scaled_width = 40
                            scaled_height = 40
                            frame = pygame.transform.scale(frame, (scaled_width, scaled_height))
                            
                            frames.append(frame)
                            frame_count += 1
                            print(f"Loaded frame {frame_count} from grid position ({row+1}, {col+1})")
                        except Exception as e:
                            print(f"Error extracting frame at ({x}, {y}): {e}")
                            # Continue with other frames instead of crashing
                    
                if frame_count >= 10:
                    break
            
            print(f"Successfully loaded {len(frames)} frames for {team.name}")
            return frames if frames else self.create_placeholder_frames(team)
        except Exception as e:
            print(f"Error loading sprite sheet {path}: {e}")
            return self.create_placeholder_frames(team)
    
    def create_placeholder_frames(self, team: Team) -> List[pygame.Surface]:
        """Create placeholder animation frames"""
        frames = []
        color = GREEN if team == Team.PLAYER else RED
        for i in range(9):
            frame = pygame.Surface((40, 40), pygame.SRCALPHA)
            pygame.draw.circle(frame, color, (20, 20), 15)
            # Draw a rotating line for animation
            angle = (i * 40) % 360
            end_x = 20 + int(math.cos(math.radians(angle)) * 10)
            end_y = 20 - int(math.sin(math.radians(angle)) * 10)
            pygame.draw.line(frame, WHITE, (20, 20), (end_x, end_y), 2)
            frames.append(frame)
        return frames
    
    def setup_game(self):
        """Setup initial game state"""
        # Create ONLY palaces for each team
        self.buildings.append(Building(600, 100, Team.AI, self.images['palace'], "palace"))
        self.buildings.append(Building(600, 700, Team.PLAYER, self.images['palace'], "palace"))
        
        # Create NEUTRAL buildings (no team ownership)
        # Use a special team value of None for neutral buildings
        neutral_buildings = [
            # 10 Tents - placed in strategic positions between palaces
            # Middle row (between palaces)
            Building(400, 300, None, self.images['tent'], "tent"),  # Left-middle tent
            Building(600, 300, None, self.images['tent'], "tent"),  # Center tent (top)
            Building(800, 300, None, self.images['tent'], "tent"),  # Right-middle tent
            # Upper row
            Building(300, 200, None, self.images['tent'], "tent"),  # Upper-left tent
            Building(900, 200, None, self.images['tent'], "tent"),  # Upper-right tent
            # Lower row
            Building(300, 500, None, self.images['tent'], "tent"),  # Lower-left tent
            Building(500, 500, None, self.images['tent'], "tent"),  # Lower-mid-left tent
            Building(700, 500, None, self.images['tent'], "tent"),  # Lower-mid-right tent
            Building(900, 500, None, self.images['tent'], "tent"),  # Lower-right tent
            # Additional tent near player palace
            Building(500, 600, None, self.images['tent'], "tent"),  # Near player palace
            
            # 5 Archer Towers - positioned to create choke points
            Building(450, 400, None, self.images['archer'], "archer"),  # Left-center archer
            Building(750, 400, None, self.images['archer'], "archer"),  # Right-center archer
            Building(300, 400, None, self.images['archer'], "archer"),  # Far-left archer
            Building(900, 400, None, self.images['archer'], "archer"),  # Far-right archer
            Building(600, 500, None, self.images['archer'], "archer"),  # Bottom-center archer
            
            # 3 Cannon Towers - positioned for maximum area denial
            Building(600, 200, None, self.images['cannon'], "cannon"),  # Top cannon
            Building(400, 600, None, self.images['cannon'], "cannon"),  # Bottom-left cannon
            Building(800, 600, None, self.images['cannon'], "cannon"),  # Bottom-right cannon
        ]
        
        self.buildings.extend(neutral_buildings)
        
        # Give initial troops only to palaces
        for building in self.buildings:
            if building.building_type == "palace":
                building.troops = 10
            else:
                building.troops = 0  # Neutral buildings start with 0 troops
    
    def run(self):
        """Main game loop"""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # Delta time in seconds
            
            self.handle_events()
            if not self.game_over:
                self.update(dt)
            self.render()
        
        pygame.quit()
        sys.exit()
    
    def handle_events(self):
        """Handle user input"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r:
                    self.reset_game()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    self.handle_click(pygame.mouse.get_pos())
            elif event.type == pygame.USEREVENT + 1:
                # AI turn timer
                if self.current_turn == Team.AI:
                    self.update_ai(0)
                    pygame.time.set_timer(pygame.USEREVENT + 1, 0)  # Cancel timer
    
    def handle_click(self, pos: Tuple[int, int]):
        """Handle mouse click"""
        # Only allow player to click during their turn
        if self.current_turn != Team.PLAYER:
            print("Wait for your turn!")
            return
        
        clicked_building = self.get_building_at_pos(pos)
        
        if clicked_building:
            # Can only select buildings owned by the player
            if clicked_building.team == Team.PLAYER:
                if self.connecting_from is None:
                    # Start connection
                    self.connecting_from = clicked_building
                    print(f"Connecting from {clicked_building.building_type}")
                else:
                    # Complete connection - can connect to neutral or enemy buildings
                    if clicked_building != self.connecting_from:
                        self.create_connection(self.connecting_from, clicked_building)
                        # Turn is complete after making a connection
                        self.end_turn()
                    self.connecting_from = None
            # Can also click neutral or enemy buildings as target
            elif self.connecting_from is not None:
                # Complete connection to neutral/enemy building
                self.create_connection(self.connecting_from, clicked_building)
                self.connecting_from = None
                self.end_turn()
            else:
                self.connecting_from = None
        else:
            self.connecting_from = None
    
    def get_building_at_pos(self, pos: Tuple[int, int]) -> Optional[Building]:
        """Get building at mouse position"""
        for building in self.buildings:
            dist = math.sqrt((building.x - pos[0])**2 + (building.y - pos[1])**2)
            if dist < 40:  # Click radius
                return building
        return None
    
    def create_connection(self, building_a: Building, building_b: Building):
        """Create a connection between two buildings"""
        # Check if connection already exists
        for conn in self.connections:
            if ((conn.building_a == building_a and conn.building_b == building_b) or
                (conn.building_a == building_b and conn.building_b == building_a)):
                print(f"Connection already exists!")
                return
        
        # Prevent direct palace-to-palace connections
        if building_a.building_type == "palace" and building_b.building_type == "palace":
            print("Cannot connect two palaces directly!")
            return
        
        # Create new connection - troops will flow continuously
        connection = Connection(building_a, building_b, building_a.team)
        self.connections.append(connection)
        building_a.connections.append(connection)
        building_b.connections.append(connection)
        
        print(f"Created connection: {building_a.building_type} -> {building_b.building_type}")
        print(f"Troops will flow continuously along this connection!")
    
    def spawn_single_troop(self, source: Building, target: Building, connection: Connection):
        """Spawn a single troop to travel along a connection"""
        path_points = connection.get_path_points()
        frames = self.player_frames if source.team == Team.PLAYER else self.ai_frames
        
        # Spawn at source building position
        x, y = path_points[0]
        troop = Yenissary(x, y, source.team, target, path_points, frames)
        self.troops.append(troop)
    
    def update(self, dt: float):
        """Update game state"""
        # Update buildings
        for building in self.buildings:
            building.update(dt, self)
        
        # Update connections - spawn troops continuously
        for connection in self.connections[:]:
            connection.spawn_timer += dt
            
            # Check if it's time to spawn a troop
            if connection.spawn_timer >= connection.spawn_rate:
                connection.spawn_timer = 0
                
                # Determine which building should send troops
                # In Tower Tactics, troops flow from higher count to lower count
                building_a = connection.building_a
                building_b = connection.building_b
                
                # Only send if source building has troops and belongs to the connection team
                if building_a.team == connection.team and building_a.can_send_troop():
                    building_a.troops -= 1
                    self.spawn_single_troop(building_a, building_b, connection)
        
        # Update projectiles
        for projectile in self.projectiles[:]:
            projectile.update(dt)
            
            if not projectile.alive:
                self.projectiles.remove(projectile)
                continue
            
            # Check projectile collisions
            if projectile.projectile_type == 'arrow':
                # Arrow hits troops
                for troop in self.troops:
                    if troop.team != projectile.team and troop.alive:
                        dist = math.sqrt((troop.x - projectile.x)**2 + (troop.y - projectile.y)**2)
                        if dist < 15:  # Hit radius
                            troop.health -= projectile.damage
                            if troop.health <= 0:
                                troop.alive = False
                            projectile.alive = False
                            break
            
            elif projectile.projectile_type == 'cannonball':
                # Cannonball hits buildings - DESTROY them instantly
                for building in self.buildings:
                    if (building.team != projectile.team and 
                        building.team is not None and 
                        building.building_type != "palace"):
                        dist = math.sqrt((building.x - projectile.x)**2 + (building.y - projectile.y)**2)
                        if dist < 40:  # Hit radius
                            # DESTROY building instantly (set health to 0)
                            building.health = 0
                            building.team = None  # Make it neutral
                            projectile.alive = False
                            
                            print(f"{projectile.team.name}'s cannon DESTROYED {building.building_type}!")
                            # Don't remove from connections - keep them for visual track
                            break
        
        # Update troops
        player_troops = [t for t in self.troops if t.team == Team.PLAYER]
        ai_troops = [t for t in self.troops if t.team == Team.AI]
        
        for troop in self.troops[:]:
            enemy_troops = ai_troops if troop.team == Team.PLAYER else player_troops
            troop.update(dt, enemy_troops)
            
            # Check if troop reached target
            if not troop.alive and troop.path_index >= len(troop.path_points):
                # Troop reached building
                if troop.target.team == troop.team:
                    # Reinforce friendly building
                    if troop.target.troops < troop.target.max_troops:
                        troop.target.troops += 1
                else:
                    # Attack enemy building
                    troop.target.troops -= 1
                    if troop.target.troops < 0:
                        # Conquer building
                        old_team = troop.target.team
                        troop.target.team = troop.team
                        troop.target.troops = 1
                        print(f"{troop.team.name} conquered {troop.target.building_type}!")
                        
                        # Update connection team colors to new owner
                        for conn in self.connections[:]:
                            if conn.building_a == troop.target or conn.building_b == troop.target:
                                conn.team = troop.team
                
                self.troops.remove(troop)
            elif not troop.alive:
                # Troop died in combat
                self.troops.remove(troop)
        
        # AI logic - simple for now
        self.update_ai(dt)
        
        # Check win condition
        self.check_game_over()
    
    def end_turn(self):
        """End the current turn and switch to the other player"""
        self.current_turn = Team.AI if self.current_turn == Team.PLAYER else Team.PLAYER
        print(f"Turn switched to: {self.current_turn.name}")
        
        # If it's AI's turn, make AI move after a short delay
        if self.current_turn == Team.AI:
            pygame.time.set_timer(pygame.USEREVENT + 1, 1000)  # AI moves after 1 second
    
    def update_ai(self, dt: float):
        """AI logic for turn-based gameplay"""
        # AI only acts during its turn
        if self.current_turn != Team.AI:
            return
        
        # AI makes one connection per turn
        ai_buildings = [b for b in self.buildings if b.team == Team.AI and b.troops > 3]
        if ai_buildings:
            source = random.choice(ai_buildings)
            
            # Find target (prefer neutral buildings, then player buildings)
            neutral_targets = [b for b in self.buildings if b.team is None]
            player_targets = [b for b in self.buildings if b.team == Team.PLAYER]
            
            targets = neutral_targets if neutral_targets else player_targets
            
            if targets:
                # Choose closest target
                target = min(targets, key=lambda b: math.sqrt((b.x - source.x)**2 + (b.y - source.y)**2))
                self.create_connection(source, target)
                self.end_turn()  # AI turn complete
            else:
                # No valid targets found, end turn anyway
                print("AI: No valid targets, ending turn")
                self.end_turn()
        else:
            # No AI buildings with enough troops, end turn
            print("AI: No buildings with enough troops, ending turn")
            self.end_turn()
    
    def check_game_over(self):
        """Check if game is over"""
        player_palace = next((b for b in self.buildings if b.building_type == "palace" and b.team == Team.PLAYER), None)
        ai_palace = next((b for b in self.buildings if b.building_type == "palace" and b.team == Team.AI), None)
        if not player_palace or player_palace.team != Team.PLAYER:
            self.game_over = True
            self.winner = Team.AI
        elif not ai_palace or ai_palace.team != Team.AI:
            self.game_over = True
            self.winner = Team.PLAYER
    
    def reset_game(self):
        """Reset the game"""
        self.buildings.clear()
        self.connections.clear()
        self.troops.clear()
        self.projectiles.clear()
        self.selected_building = None
        self.connecting_from = None
        self.game_over = False
        self.winner = None
        self.current_turn = Team.PLAYER
        self.turn_complete = False
        pygame.time.set_timer(pygame.USEREVENT + 1, 0)  # Cancel any AI timers
        self.setup_game()
    
    def render(self):
        """Render the game"""
        # Clear screen
        self.screen.fill((150, 150, 150))  # Gray background
        
        # Draw connections
        for connection in self.connections:
            connection.draw(self.screen)
        
        # Draw buildings
        for building in self.buildings:
            building.draw(self.screen)
        
        # Highlight connecting building
        if self.connecting_from:
            pygame.draw.circle(self.screen, YELLOW, 
                             (self.connecting_from.x, self.connecting_from.y), 45, 3)
        
        # Draw projectiles
        for projectile in self.projectiles:
            projectile.draw(self.screen)
        
        # Draw troops
        for troop in self.troops:
            troop.draw(self.screen)
        
        # Draw UI
        self.draw_ui()
        
        # Draw game over
        if self.game_over:
            self.draw_game_over()
        
        pygame.display.flip()
    
    def draw_ui(self):
        """Draw user interface"""
        # Show current turn
        turn_text = f"Current Turn: {self.current_turn.name}"
        turn_color = GREEN if self.current_turn == Team.PLAYER else RED
        turn_surface = self.font.render(turn_text, True, turn_color)
        turn_bg = turn_surface.get_rect(topleft=(10, 10))
        turn_bg.inflate_ip(20, 10)
        pygame.draw.rect(self.screen, BLACK, turn_bg)
        pygame.draw.rect(self.screen, turn_color, turn_bg, 3)
        self.screen.blit(turn_surface, (20, 15))
        
        # Instructions
        instructions = [
            "Click YOUR building (green) to select",
            "Click target to connect and send troops",
            "Conquer neutral buildings first!",
            "Destroy enemy palace to win!",
            "Press R to restart",
            f"Your Turn: {'YES' if self.current_turn == Team.PLAYER else 'NO (AI thinking...)'}"
        ]
        
        y = 60
        for text in instructions:
            surface = self.font.render(text, True, WHITE)
            bg_rect = surface.get_rect(topleft=(10, y))
            bg_rect.inflate_ip(10, 5)
            pygame.draw.rect(self.screen, BLACK, bg_rect)
            self.screen.blit(surface, (10, y))
            y += 25
    
    def draw_game_over(self):
        """Draw game over screen"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        winner_text = f"{self.winner.name} WINS!"
        font = pygame.font.SysFont(None, 72)
        text = font.render(winner_text, True, WHITE)
        text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
        self.screen.blit(text, text_rect)
        
        restart_text = "Press R to restart"
        small_font = pygame.font.SysFont(None, 36)
        restart = small_font.render(restart_text, True, WHITE)
        restart_rect = restart.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 60))
        self.screen.blit(restart, restart_rect)

if __name__ == "__main__":
    game = TowerTacticsGame()
    game.run()
