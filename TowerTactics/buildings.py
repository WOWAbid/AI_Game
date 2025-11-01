import pygame
import random
from typing import List, Optional, TYPE_CHECKING
from enum import Enum

class Team(Enum):
    PLAYER = 0  # Green team (Human)
    AI = 1      # Red team (AI)

class BuildingType(Enum):
    PALACE = "palace"
    TENT = "tent"
    ARCHER_TOWER = "archer"
    CANNON_TOWER = "cannon"

class Building:
    """Base class for all buildings in the game"""
    def __init__(self, grid_x: int, grid_y: int, team: 'Team', image: pygame.Surface):
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.team = team
        self.image = image
        self.width = 2  # Default width in grid cells
        self.height = 2  # Default height in grid cells
        self.health = 100
        self.max_health = 100
        self.conquest_progress = 0  # For tracking conquest progress
        self.conquest_required = 100  # Default conquest points required
        self.conquerors = set()  # Units currently conquering this building
        
    @property
    def rect(self) -> pygame.Rect:
        """Get the building's rectangle in pixels"""
        return pygame.Rect(
            self.grid_x * 40,  # Assuming GRID_SIZE is 40
            self.grid_y * 40,
            self.width * 40,
            self.height * 40
        )
    
    def blocks_movement(self) -> bool:
        """Check if this building blocks unit movement"""
        # Most buildings don't block movement (units can walk through them)
        return False
    
    def update(self, game: 'TowerTacticsGame') -> None:
        """Update building state"""
        self.handle_conquest(game)
    
    def handle_conquest(self, game: 'TowerTacticsGame') -> None:
        """Handle building conquest logic"""
        if not self.conquerors:
            # If no conquerors, slowly revert conquest progress
            if self.conquest_progress > 0:
                self.conquest_progress = max(0, self.conquest_progress - 0.5)
            return
        
        # Count opposing team units
        enemy_units = [u for u in self.conquerors if u.team != self.team]
        friendly_units = [u for u in self.conquerors if u.team == self.team]
        
        if enemy_units:
            # Enemy is trying to conquer
            self.conquest_progress += len(enemy_units)
            
            if self.conquest_progress >= self.conquest_required:
                self.conquer(game, enemy_units[0].team)
        
        # Friendly units can defend against conquest
        if friendly_units and self.conquest_progress > 0:
            self.conquest_progress = max(0, self.conquest_progress - len(friendly_units) * 0.5)
    
    def conquer(self, game: 'TowerTacticsGame', new_team: 'Team') -> None:
        """Change ownership of this building"""
        old_team = self.team
        self.team = new_team
        self.conquest_progress = 0
        self.conquerors.clear()
        
        # TODO: Add visual/audio feedback for conquest
        print(f"Building at ({self.grid_x}, {self.grid_y}) conquered by {new_team}")
        
        # If this was a palace, check for game over
        if isinstance(self, Palace):
            game.check_game_over()
    
    def draw(self, screen: pygame.Surface, grid_size: int) -> None:
        """Draw the building on the screen"""
        # Draw building image
        screen_x = self.grid_x * grid_size
        screen_y = self.grid_y * grid_size
        screen.blit(self.image, (screen_x, screen_y))
        
        # Draw health bar
        bar_width = self.width * grid_size - 10
        bar_height = 5
        health_ratio = self.health / self.max_health
        
        # Background (red)
        pygame.draw.rect(screen, (255, 0, 0), 
                        (screen_x + 5, screen_y - 10, bar_width, bar_height))
        # Health (green)
        pygame.draw.rect(screen, (0, 255, 0), 
                        (screen_x + 5, screen_y - 10, int(bar_width * health_ratio), bar_height))
        
        # Draw conquest progress if being conquered
        if 0 < self.conquest_progress < self.conquest_required:
            conquest_ratio = self.conquest_progress / self.conquest_required
            pygame.draw.rect(screen, (255, 255, 0),
                           (screen_x + 5, screen_y - 20, 
                            int(bar_width * conquest_ratio), 3))

class Palace(Building):
    """The main building that produces troops and determines victory"""
    def __init__(self, grid_x: int, grid_y: int, team: 'Team', image: pygame.Surface):
        super().__init__(grid_x, grid_y, team, image)
        self.width = 4
        self.height = 4
        self.health = 1000
        self.max_health = 1000
        self.production_timer = 0
        self.production_rate = 180  # Frames between producing units
        self.conquest_required = 700  # 7 units * 100 points each
    
    def update(self, game: 'TowerTacticsGame') -> None:
        super().update(game)
        self.produce_units(game)
    
    def produce_units(self, game: 'TowerTacticsGame') -> None:
        """Produce new units at regular intervals"""
        self.production_timer += 1
        if self.production_timer >= self.production_rate:
            self.production_timer = 0
            
            # Find a valid spawn position near the palace
            spawn_x = self.grid_x + random.randint(0, self.width - 1)
            spawn_y = self.grid_y + random.randint(0, self.height - 1)
            
            # Create a new unit
            from units import Yenissary
            # Get the appropriate yenissary animation frames based on team
            frames = game.images['yenissary_green_frames'] if self.team == 0 else game.images['yenissary_red_frames']
            unit = Yenissary(spawn_x, spawn_y, self.team, frames)
            game.units.append(unit)
            
            # TODO: Add visual/audio feedback for unit production

class Tent(Building):
    """Increases troop production when connected to palace"""
    def __init__(self, grid_x: int, grid_y: int, team: 'Team', image: pygame.Surface):
        super().__init__(grid_x, grid_y, team, image)
        self.width = 2
        self.height = 2
        self.health = 300
        self.max_health = 300
        self.conquest_required = 200  # 2 units * 100 points each
        self.production_bonus = 0.1  # 10% faster production
    
    def update(self, game: 'TowerTacticsGame') -> None:
        super().update(game)
        # TODO: Implement connection to palace for production bonus

class Tower(Building):
    """Base class for defensive towers"""
    def __init__(self, grid_x: int, grid_y: int, team: 'Team', 
                 tower_type: str, image: pygame.Surface):
        super().__init__(grid_x, grid_y, team, image)
        self.tower_type = tower_type
        self.attack_range = 5  # In grid cells
        self.attack_speed = 60  # Frames between attacks
        self.attack_timer = 0
        self.damage = 20
        self.health = 400
        self.max_health = 400
        self.conquest_required = 500  # 5 units * 100 points each
        
        # Tower-specific properties
        if tower_type == 'archer':
            self.attack_range = 8
            self.attack_speed = 120  # 2 seconds at 60 FPS
            self.damage = 15
        elif tower_type == 'cannon':
            self.attack_range = 6
            self.attack_speed = 300  # 5 seconds at 60 FPS
            self.damage = 50
    
    def update(self, game: 'TowerTacticsGame') -> None:
        super().update(game)
        self.attack_timer += 1
        
        if self.attack_timer >= self.attack_speed:
            self.attack_timer = 0
            self.attack_enemies(game)
    
    def attack_enemies(self, game: 'TowerTacticsGame') -> None:
        """Find and attack nearby enemies"""
        from units import Projectile
        
        if self.tower_type == 'archer':
            # Archer towers attack enemy units (but not those in tents)
            for unit in game.units:
                if unit.team == self.team:
                    continue  # Don't attack friendly units
                
                # Check if unit is inside a tent (safe from archer towers)
                unit_in_tent = False
                for building in game.buildings:
                    if isinstance(building, Tent):
                        if (unit.grid_x >= building.grid_x and 
                            unit.grid_x < building.grid_x + building.width and
                            unit.grid_y >= building.grid_y and 
                            unit.grid_y < building.grid_y + building.height):
                            unit_in_tent = True
                            break
                
                if unit_in_tent:
                    continue  # Skip units in tents
                    
                # Calculate distance to unit
                dx = (unit.grid_x + 0.5) - (self.grid_x + self.width/2)
                dy = (unit.grid_y + 0.5) - (self.grid_y + self.height/2)
                distance = math.sqrt(dx*dx + dy*dy)
                
                if distance <= self.attack_range:
                    # Create a projectile
                    start_x = (self.grid_x + self.width/2) * 40  # Assuming GRID_SIZE is 40
                    start_y = (self.grid_y + self.height/2) * 40
                    target_x = (unit.grid_x + 0.5) * 40
                    target_y = (unit.grid_y + 0.5) * 40
                    
                    projectile = Projectile(
                        start_x, start_y, 
                        target_x, target_y,
                        self.damage,
                        self.team,
                        self.tower_type,
                        target=unit
                    )
                    game.projectiles.append(projectile)
                    break  # Only attack one target per attack cycle
                    
        elif self.tower_type == 'cannon':
            # Cannon towers attack enemy buildings (but not palaces)
            for building in game.buildings:
                if building.team == self.team:
                    continue  # Don't attack friendly buildings
                
                if isinstance(building, Palace):
                    continue  # Cannot destroy palaces
                    
                # Calculate distance to building
                dx = (building.grid_x + building.width/2) - (self.grid_x + self.width/2)
                dy = (building.grid_y + building.height/2) - (self.grid_y + self.height/2)
                distance = math.sqrt(dx*dx + dy*dy)
                
                if distance <= self.attack_range:
                    # Create a projectile
                    start_x = (self.grid_x + self.width/2) * 40  # Assuming GRID_SIZE is 40
                    start_y = (self.grid_y + self.height/2) * 40
                    target_x = (building.grid_x + building.width/2) * 40
                    target_y = (building.grid_y + building.height/2) * 40
                    
                    projectile = Projectile(
                        start_x, start_y, 
                        target_x, target_y,
                        self.damage,
                        self.team,
                        self.tower_type,
                        target=building
                    )
                    game.projectiles.append(projectile)
                    break  # Only attack one target per attack cycle
