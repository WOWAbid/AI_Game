import pygame
import sys
import os
import math
import random
import heapq
from enum import Enum
from typing import List, Dict, Tuple, Optional, TYPE_CHECKING

# Import game modules
from buildings import Building, Palace, Tent, Tower, Team
from units import Unit, Yenissary, Projectile
from pathfinding import Pathfinder
from ai import AIController

# Game constants
SCREEN_WIDTH, SCREEN_HEIGHT = 1024, 768
FPS = 60
GRID_SIZE = 40  # Size of each grid cell in pixels

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)
BROWN = (139, 69, 19)
PURPLE = (128, 0, 128)

class GamePhase(Enum):
    PLAYER_TURN = 0
    AI_TURN = 1
    GAME_OVER = 2

class TowerTacticsGame:
    def __init__(self):
        # Initialize pygame
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Tower Tactics")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 24)
        
        # Game state
        self.running = True
        self.game_over = False
        self.winner = None
        self.paused = False
        self.current_phase = GamePhase.PLAYER_TURN
        self.turn_timer = 0
        self.turn_duration = 30  # seconds per turn
        
        # Building connections (adjacency-based)
        self.building_connections = {}  # building -> set of connected buildings
        
        # Resources
        self.player_resources = 200
        self.ai_resources = 200
        self.resource_timer = 0
        
        # Load assets
        self.load_assets()
        
        # Initialize game objects
        self.initialize_game()
        
        # Initialize AI
        self.ai_controller = AIController(self)
    
    def load_assets(self):
        """Load all game assets (images, sounds, etc.)"""
        # Create assets directory if it doesn't exist
        if not os.path.exists('assets'):
            os.makedirs('assets')
        
        # Load images
        self.images = {}
        try:
            self.images['palace'] = self.load_image('assets/buildings/topkapi_palace.png', (150, 150))
            self.images['tent'] = self.load_image('assets/buildings/tent.png', (80, 80))
            self.images['bomb_tower'] = self.load_image('assets/buildings/cannon_tower.png', (60, 80))
            self.images['archer_tower'] = self.load_image('assets/buildings/archer_tower.png', (60, 80))
            
            # Load sprite sheets and extract frames
            self.images['yenissary_red_frames'] = self.load_sprite_sheet('assets/units/red_yenissary.png', 10, (40, 40))
            self.images['yenissary_green_frames'] = self.load_sprite_sheet('assets/units/green_yenissary.png', 10, (40, 40))
            
            # Try to load the background image with debug output
            bg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'ui', 'map.png')
            print(f"Looking for background at: {bg_path}")
            
            if not os.path.exists(bg_path):
                print(f"Error: Background image not found at {bg_path}")
                # Create a colored background as fallback
                self.background = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                self.background.fill((100, 149, 237))  # Cornflower blue fallback
                print("Using fallback colored background")
            else:
                print(f"Background image found at: {bg_path}")
                try:
                    # Try loading the image with error handling
                    print("Attempting to load background image...")
                    self.background = pygame.image.load(bg_path).convert()
                    print("Background image loaded successfully!")
                    
                    # Get image dimensions
                    bg_width, bg_height = self.background.get_size()
                    print(f"Original image size: {bg_width}x{bg_height}")
                    
                    # Scale to fit screen while maintaining aspect ratio
                    scale = max(SCREEN_WIDTH / bg_width, SCREEN_HEIGHT / bg_height)
                    new_width = int(bg_width * scale)
                    new_height = int(bg_height * scale)
                    print(f"Scaling to: {new_width}x{new_height}")
                    
                    self.background = pygame.transform.scale(self.background, (new_width, new_height))
                    print("Background image scaled successfully!")
                    
                except Exception as e:
                    print(f"Error loading background image: {e}")
                    # Fallback to colored background
                    self.background = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                    self.background.fill((100, 149, 237))  # Cornflower blue fallback
                    print("Using fallback colored background due to error")
        except Exception as e:
            print(f"Error loading assets: {e}")
            sys.exit(1)
    
    def load_image(self, filename, size=None):
        """Helper function to load and scale an image"""
        try:
            image = pygame.image.load(filename).convert_alpha()
            if size:
                image = pygame.transform.scale(image, size)
            return image
        except pygame.error as e:
            print(f"Error loading image {filename}: {e}")
            # Create a placeholder surface
            surface = pygame.Surface((size if size else (50, 50)))
            surface.fill((random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
            return surface
    
    def load_sprite_sheet(self, filename, frame_count, frame_size, rows=4, cols=3):
        """Load a sprite sheet and extract individual frames from a 2D grid"""
        try:
            sprite_sheet = pygame.image.load(filename).convert_alpha()
            frames = []

            # Calculate frame dimensions
            frame_width = sprite_sheet.get_width() // cols
            frame_height = sprite_sheet.get_height() // rows

            for row in range(rows):
                for col in range(cols):
                    frame_index = row * cols + col
                    if frame_index >= frame_count:
                        break  # Skip empty frames at the end

                    # Extract each frame from the sprite sheet (2D grid)
                    frame = sprite_sheet.subsurface((col * frame_width, row * frame_height, frame_width, frame_height))
                    # Scale to desired size
                    frame = pygame.transform.scale(frame, frame_size)
                    frames.append(frame)

            return frames
        except pygame.error as e:
            print(f"Error loading sprite sheet {filename}: {e}")
            # Create placeholder frames
            frames = []
            for _ in range(frame_count):
                surface = pygame.Surface(frame_size)
                surface.fill((random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
                frames.append(surface)
            return frames
    
    def initialize_game(self):
        """Initialize game objects and state"""
        # Game map (grid-based)
        self.grid_width = SCREEN_WIDTH // GRID_SIZE
        self.grid_height = SCREEN_HEIGHT // GRID_SIZE
        self.grid = [[None for _ in range(self.grid_width)] for _ in range(self.grid_height)]
        
        # Game objects
        self.buildings = []
        self.units = []
        self.projectiles = []
        
    def calculate_building_connections(self):
        """Calculate which buildings are connected to each other (adjacency-based)"""
        self.building_connections = {}
        
        for building in self.buildings:
            self.building_connections[building] = set()
            
            # Check adjacency with other buildings
            for other_building in self.buildings:
                if building == other_building:
                    continue
                    
                # Check if buildings are adjacent (sharing an edge)
                if self.buildings_are_adjacent(building, other_building):
                    self.building_connections[building].add(other_building)
                    self.building_connections[other_building].add(building)
    
    def buildings_are_adjacent(self, building1, building2):
        """Check if two buildings are adjacent (sharing an edge)"""
        # Check all possible adjacent positions
        for dx1 in range(building1.width):
            for dy1 in range(building1.height):
                x1 = building1.grid_x + dx1
                y1 = building1.grid_y + dy1
                
                for dx2 in range(building2.width):
                    for dy2 in range(building2.height):
                        x2 = building2.grid_x + dx2
                        y2 = building2.grid_y + dy2
                        
                        # Check if positions are adjacent (including diagonally for better connectivity)
                        if abs(x1 - x2) <= 1 and abs(y1 - y2) <= 1 and (x1 != x2 or y1 != y2):
                            return True
        return False
    
    def get_connected_buildings(self, start_building, visited=None):
        """Get all buildings connected to the start building using DFS"""
        if visited is None:
            visited = set()
        
        if start_building in visited:
            return set()
            
        visited.add(start_building)
        connected = {start_building}
        
        for connected_building in self.building_connections.get(start_building, set()):
            connected.update(self.get_connected_buildings(connected_building, visited))
            
        return connected
    
    def is_building_connected_to_palace(self, building):
        """Check if a building is connected to its team's palace"""
        # Find the team's palace
        for palace in self.buildings:
            if isinstance(palace, Palace) and palace.team == building.team:
                connected_buildings = self.get_connected_buildings(palace)
                return building in connected_buildings
        return False
    
    def next_turn(self):
        """Switch to the next player's turn"""
        if self.current_phase == GamePhase.PLAYER_TURN:
            self.current_phase = GamePhase.AI_TURN
            self.turn_timer = self.turn_duration
        elif self.current_phase == GamePhase.AI_TURN:
            self.current_phase = GamePhase.PLAYER_TURN
            self.turn_timer = self.turn_duration
            # Generate resources for both teams at turn start
            self.generate_turn_resources()
    
    def place_initial_buildings(self):
        """Place the initial buildings for both teams"""
        from buildings import Palace, Tent, Tower
        
        # Player palace (left side)
        player_palace = Palace(2, self.grid_height // 2, 0, self.images['palace'])
        self.add_building(player_palace)
        
        # AI palace (right side)
        ai_palace = Palace(self.grid_width - 3, self.grid_height // 2, 1, self.images['palace'])
        self.add_building(ai_palace)
        
        # Add some initial tents
        for i in range(2):
            # Player tents
            tent = Tent(4 + i*2, self.grid_height // 2 - 2 + i*3, 0, self.images['tent'])
            self.add_building(tent)
            
            # AI tents
            tent = Tent(self.grid_width - 6 - i*2, self.grid_height // 2 - 2 + i*3, 1, self.images['tent'])
            self.add_building(tent)
        
        # Add some initial towers
        tower1 = Tower(8, 4, 0, 'archer', self.images['archer_tower'])
        tower2 = Tower(8, self.grid_height - 5, 0, 'cannon', self.images['bomb_tower'])
        tower3 = Tower(self.grid_width - 9, 4, 1, 'archer', self.images['archer_tower'])
        tower4 = Tower(self.grid_width - 9, self.grid_height - 5, 1, 'cannon', self.images['bomb_tower'])
        
        for tower in [tower1, tower2, tower3, tower4]:
            self.add_building(tower)
    
    def add_building(self, building):
        """Add a building to the game"""
        self.buildings.append(building)
        # Update grid
        for dy in range(building.height):
            for dx in range(building.width):
                x, y = building.grid_x + dx, building.grid_y + dy
                if 0 <= x < self.grid_width and 0 <= y < self.grid_height:
                    self.grid[y][x] = building
    
    def run(self):
        """Main game loop"""
        while self.running:
            self.handle_events()
            if not self.game_over and not self.paused:
                self.update()
            self.render()
            self.clock.tick(FPS)
    
    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r:  # Reset game
                    self.initialize_game()
                elif event.key == pygame.K_p:  # Pause game
                    self.paused = not self.paused
                elif event.key == pygame.K_1:  # Spawn player unit at palace
                    self.spawn_unit(0)  # 0 for player team
                elif event.key == pygame.K_2:  # Spawn AI unit at palace
                    self.spawn_unit(1)  # 1 for AI team
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    self.handle_click(pygame.mouse.get_pos())
                elif event.button == 3:  # Right click - move selected units
                    self.handle_right_click(pygame.mouse.get_pos())
    
    def handle_click(self, pos):
        """Handle mouse click on the game grid"""
        if self.game_over:
            return
            
        # Convert screen position to grid coordinates
        grid_x, grid_y = pos[0] // GRID_SIZE, pos[1] // GRID_SIZE
        
        # Check if the click is within bounds
        if not (0 <= grid_x < self.grid_width and 0 <= grid_y < self.grid_height):
            return
        
        # TODO: Implement building selection and unit movement
        print(f"Clicked on grid cell: ({grid_x}, {grid_y})")
    
    def update(self):
        """Update game state"""
        if self.current_phase == GamePhase.PLAYER_TURN:
            self.update_player_turn()
        elif self.current_phase == GamePhase.AI_TURN:
            self.update_ai_turn()
        
        # Update turn timer
        if self.current_phase != GamePhase.GAME_OVER:
            self.turn_timer -= 1/FPS
            if self.turn_timer <= 0:
                self.next_turn()
        
        # Check win/lose conditions
        self.check_game_over()
    
    def update_player_turn(self):
        """Update game state during player's turn"""
        # Update all game objects (but only player actions matter)
        for building in self.buildings[:]:
            building.update(self)
            if building.health <= 0:
                self.buildings.remove(building)
        
        for unit in self.units[:]:
            unit.update(self)
            if unit.health <= 0:
                if unit in unit.conquering_building.conquerors if unit.conquering_building else False:
                    unit.conquering_building.conquerors.remove(unit)
                self.units.remove(unit)
        
        for projectile in self.projectiles[:]:
            projectile.update()
            if not projectile.active:
                self.projectiles.remove(projectile)
    
    def update_ai_turn(self):
        """Update game state during AI's turn"""
        # AI makes its moves
        self.ai_controller.update()
        
        # Update all game objects during AI turn too
        for building in self.buildings[:]:
            building.update(self)
            if building.health <= 0:
                self.buildings.remove(building)
        
        for unit in self.units[:]:
            unit.update(self)
            if unit.health <= 0:
                if unit in unit.conquering_building.conquerors if unit.conquering_building else False:
                    unit.conquering_building.conquerors.remove(unit)
                self.units.remove(unit)
        
        for projectile in self.projectiles[:]:
            projectile.update()
            if not projectile.active:
                self.projectiles.remove(projectile)
    
    def check_game_over(self):
        """Check if the game is over"""
        player_palace = next((b for b in self.buildings if isinstance(b, Palace) and b.team == 0), None)
        ai_palace = next((b for b in self.buildings if isinstance(b, Palace) and b.team == 1), None)
        
        if not player_palace or player_palace.health <= 0:
            self.game_over = True
            self.winner = 1  # AI wins
        elif not ai_palace or ai_palace.health <= 0:
            self.game_over = True
            self.winner = 0  # Player wins
    
    def render(self):
        """Render the game"""
        # Clear screen with black first
        self.screen.fill((0, 0, 0))
        
        # Draw the background image
        try:
            # Get the background dimensions
            bg_rect = self.background.get_rect()
            
            # Draw the background image
            self.screen.blit(self.background, (0, 0))
            print(f"Background drawn: {bg_rect.width}x{bg_rect.height} at (0,0)")
            
        except Exception as e:
            print(f"Error drawing background: {e}")
            # If there's an error drawing, fill with a different color
            self.screen.fill((255, 0, 0))  # Red to indicate error
        
        # Draw grid
        self.draw_grid()
        
        # Draw game objects
        for building in self.buildings:
            building.draw(self.screen, GRID_SIZE)
        
        for unit in self.units:
            unit.draw(self.screen, GRID_SIZE)
        
        for projectile in self.projectiles:
            projectile.draw(self.screen)
        
        # Draw UI
        self.draw_ui()
        
        # Draw game over message if needed
        if self.game_over:
            self.draw_game_over()
        
        # Update display
        pygame.display.flip()
    
    def draw_grid(self):
        """Draw the game grid"""
        for x in range(0, SCREEN_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, (100, 150, 100), (x, 0), (x, SCREEN_HEIGHT))
        for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, (100, 150, 100), (0, y), (SCREEN_WIDTH, y))
    
    def update_resources(self):
        """Update resource generation"""
        self.resource_timer += 1
        if self.resource_timer >= 60:  # Every second
            self.resource_timer = 0
            
            # Count tents for each team
            player_tents = sum(1 for b in self.buildings if isinstance(b, Tent) and b.team == 0)
            ai_tents = sum(1 for b in self.buildings if isinstance(b, Tent) and b.team == 1)
            
    def generate_turn_resources(self):
        """Generate resources for both teams at the start of each turn"""
        # Count connected tents for each team
        player_palaces = [b for b in self.buildings if isinstance(b, Palace) and b.team == Team.PLAYER]
        ai_palaces = [b for b in self.buildings if isinstance(b, Palace) and b.team == Team.AI]
        
        player_connected_tents = 0
        ai_connected_tents = 0
        
        if player_palaces:
            player_palace = player_palaces[0]
            connected_buildings = self.get_connected_buildings(player_palace)
            player_connected_tents = sum(1 for b in connected_buildings if isinstance(b, Tent) and b.team == Team.PLAYER)
        
        if ai_palaces:
            ai_palace = ai_palaces[0]
            connected_buildings = self.get_connected_buildings(ai_palace)
            ai_connected_tents = sum(1 for b in connected_buildings if isinstance(b, Tent) and b.team == Team.AI)
        
        # Generate resources (palace + connected tents bonus)
        self.player_resources += 50 + player_connected_tents * 20
        self.ai_resources += 50 + ai_connected_tents * 20
    
    def spawn_unit(self, team: int) -> bool:
        """Spawn a new unit for the specified team"""
        # Find the team's palace
        palace = next((b for b in self.buildings if isinstance(b, Palace) and b.team == team), None)
        if not palace:
            return False
            
        # Check if team has enough resources
        cost = 50
        if (team == 0 and self.player_resources < cost) or (team == 1 and self.ai_resources < cost):
            return False
            
        # Deduct resources
        if team == 0:
            self.player_resources -= cost
        else:
            self.ai_resources -= cost
        
        # Find a valid spawn position near the palace
        for _ in range(10):  # Try up to 10 times to find a valid position
            x = palace.grid_x + random.randint(-2, palace.width + 1)
            y = palace.grid_y + random.randint(-2, palace.height + 1)
            
            # Make sure position is within bounds
            x = max(0, min(x, self.grid_width - 1))
            y = max(0, min(y, self.grid_height - 1))
            
            # Check if position is walkable
            if self.is_position_walkable(x, y):
                # Get the appropriate yenissary animation frames based on team
                frames = self.images['yenissary_green_frames'] if team == 0 else self.images['yenissary_red_frames']
                unit = Yenissary(x, y, team, frames)
                self.units.append(unit)
                return True
                
        return False
    
    def is_position_walkable(self, x: int, y: int) -> bool:
        """Check if a grid position is walkable"""
        # Check if position is within bounds
        if not (0 <= x < self.grid_width and 0 <= y < self.grid_height):
            return False
            
        # Check for blocking buildings
        for building in self.buildings:
            if (building.grid_x <= x < building.grid_x + building.width and
                building.grid_y <= y < building.grid_y + building.height):
                if building.blocks_movement():
                    return False
                    
        # Check for other units
        for unit in self.units:
            if int(unit.grid_x) == x and int(unit.grid_y) == y:
                return False
                
        return True
    
    def handle_right_click(self, pos: Tuple[int, int]):
        """Handle right-click to move selected units"""
        # Convert screen position to grid coordinates
        grid_x, grid_y = pos[0] // GRID_SIZE, pos[1] // GRID_SIZE
        
        # Find selected units (for now, just select all player units)
        player_units = [u for u in self.units if u.team == 0]  # 0 is player team
        
        # Move each unit to the target position with a small offset
        for i, unit in enumerate(player_units):
            # Calculate offset to form a loose formation
            offset_x = (i % 5) - 2  # -2 to 2
            offset_y = (i // 5) * 2  # 0, 0, 0, 0, 0, 2, 2, 2, 2, 2, ...
            
            target_x = grid_x + offset_x
            target_y = grid_y + offset_y
            
            # Make sure target is within bounds
            target_x = max(0, min(target_x, self.grid_width - 1))
            target_y = max(0, min(target_y, self.grid_height - 1))
            
            # Find a path to the target
            path = Pathfinder.find_path_to_target(
                self,
                unit.grid_x, unit.grid_y,
                target_x, target_y
            )
            
            if path:
                unit.target = (target_x, target_y)
                unit.path = path[1:]  # Exclude current position
    
    def draw_ui(self):
        """Draw the user interface"""
        # Draw player resources and info
        player_resources = self.font.render(f"Player: ${self.player_resources}", True, GREEN)
        ai_resources = self.font.render(f"AI: ${self.ai_resources}", True, RED)
        
        self.screen.blit(player_resources, (10, 10))
        self.screen.blit(ai_resources, (SCREEN_WIDTH - 100, 10))
        
        # Draw turn information
        if self.current_phase == GamePhase.PLAYER_TURN:
            turn_text = self.font.render(f"PLAYER TURN - {int(self.turn_timer)}s", True, GREEN)
        elif self.current_phase == GamePhase.AI_TURN:
            turn_text = self.font.render(f"AI TURN - {int(self.turn_timer)}s", True, RED)
        else:
            turn_text = self.font.render("GAME OVER", True, YELLOW)
        
        self.screen.blit(turn_text, (SCREEN_WIDTH // 2 - 80, 10))
        
        # Draw controls help
        controls = [
            "Left Click: Select/Attack",
            "Right Click: Move",
            "1: Spawn Player Unit (Cost: 50)",
            "2: Spawn AI Unit (Cost: 50)",
            "P: Pause Game",
            "R: Restart Game"
        ]
        
        for i, text in enumerate(controls):
            text_surface = self.font.render(text, True, WHITE)
            self.screen.blit(text_surface, (10, SCREEN_HEIGHT - 100 + i * 20))
    
    def draw_game_over(self):
        """Draw the game over screen"""
        if self.winner is None:
            return
            
        winner_text = "Player Wins!" if self.winner == 0 else "AI Wins!"
        text = self.font.render(winner_text, True, WHITE)
        text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
        
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        self.screen.blit(text, text_rect)
        
        # Display restart instructions
        restart_text = self.font.render("Press R to restart", True, WHITE)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 40))
        self.screen.blit(restart_text, restart_rect)

# Run the game
if __name__ == "__main__":
    game = TowerTacticsGame()
    game.run()
