import math
import random
import pygame
from typing import List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from game import TowerTacticsGame
    from buildings import Building

class Unit:
    """Base class for all units in the game"""
    def __init__(self, grid_x: int, grid_y: int, team: 'Team', frames=None):
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.team = team
        self.frames = frames if frames else []  # List of animation frames
        self.health = 100
        self.max_health = 100
        self.speed = 0.05  # Grid cells per frame
        self.attack_power = 10
        self.attack_range = 1.5  # In grid cells
        self.attack_cooldown = 0
        self.attack_speed = 30  # Frames between attacks
        self.target = None  # type: Optional[Unit | Building]
        self.path = []  # type: List[tuple[int, int]]
        self.conquering_building = None  # type: Optional[Building]
        
        # Animation
        self.animation_frame = 0
        self.animation_timer = 0
        self.animation_speed = 5  # Frames per animation frame
        
    def update(self, game: 'TowerTacticsGame') -> None:
        """Update unit state"""
        # Update animation
        self.animation_timer += 1
        if self.animation_timer >= self.animation_speed:
            self.animation_timer = 0
            self.animation_frame = (self.animation_frame + 1) % len(self.frames) if self.frames else 0
        
        # Handle attack cooldown
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        
        # If we have a target, move towards it or attack
        if self.target:
            self.move_towards_target(game)
            
            # If target is in range, attack it
            if self.is_target_in_range():
                self.attack_target(game)
        
        # Handle building conquest
        self.handle_building_conquest(game)
    
    def move_towards_target(self, game: 'TowerTacticsGame') -> None:
        """Move towards the current target"""
        if not self.target:
            return
            
        # If we have a path, follow it
        if self.path:
            next_x, next_y = self.path[0]
            dx = next_x - self.grid_x
            dy = next_y - self.grid_y
            dist = math.sqrt(dx*dx + dy*dy)
            
            if dist < 0.1:  # Reached the next path node
                self.path.pop(0)
                if not self.path:  # Reached the end of the path
                    return
                next_x, next_y = self.path[0]
                dx = next_x - self.grid_x
                dy = next_y - self.grid_y
                dist = math.sqrt(dx*dx + dy*dy)
            
            if dist > 0:
                # Move towards the next path node
                move_x = (dx / dist) * self.speed
                move_y = (dy / dist) * self.speed
                
                # Check for collisions with other units
                new_x = self.grid_x + move_x
                new_y = self.grid_y + move_y
                
                # Simple collision detection with other units
                can_move = True
                for unit in game.units:
                    if unit == self:
                        continue
                    
                    dist_to_unit = math.sqrt((unit.grid_x - new_x)**2 + (unit.grid_y - new_y)**2)
                    if dist_to_unit < 0.8:  # Collision radius
                        can_move = False
                        break
                
                if can_move:
                    self.grid_x = new_x
                    self.grid_y = new_y
    
    def is_target_in_range(self) -> bool:
        """Check if the current target is in attack range"""
        if not self.target:
            return False
            
        if hasattr(self.target, 'grid_x'):
            # Target is a unit or building with grid coordinates
            dx = (self.target.grid_x + 0.5) - (self.grid_x + 0.5)
            dy = (self.target.grid_y + 0.5) - (self.grid_y + 0.5)
        else:
            # Target has screen coordinates (like a building's center)
            dx = self.target[0] - (self.grid_x + 0.5)
            dy = self.target[1] - (self.grid_y + 0.5)
            
        distance = math.sqrt(dx*dx + dy*dy)
        return distance <= self.attack_range
    
    def attack_target(self, game: 'TowerTacticsGame') -> None:
        """Attack the current target"""
        if not self.target or self.attack_cooldown > 0:
            return
            
        # Reset attack cooldown
        self.attack_cooldown = self.attack_speed
        
        # Deal damage to the target
        if hasattr(self.target, 'health'):
            self.target.health -= self.attack_power
            
            # Check if target is defeated
            if self.target.health <= 0:
                if hasattr(self.target, 'on_defeated'):
                    self.target.on_defeated(game)
                
                # If target was a building we were conquering, stop
                if self.target == self.conquering_building:
                    self.conquering_building = None
                
                self.target = None
    
    def handle_building_conquest(self, game: 'TowerTacticsGame') -> None:
        """Handle building conquest logic"""
        # Check if we're currently conquering a building
        if self.conquering_building:
            # Check if we're still in range of the building
            if not self.is_target_in_range():
                # Left the building, stop conquering
                if self in self.conquering_building.conquerors:
                    self.conquering_building.conquerors.remove(self)
                self.conquering_building = None
            return
        
        # Check if we're on a building that can be conquered
        for building in game.buildings:
            if (self.grid_x >= building.grid_x and 
                self.grid_x < building.grid_x + building.width and
                self.grid_y >= building.grid_y and 
                self.grid_y < building.grid_y + building.height and
                building.team != self.team):
                
                # Start conquering this building
                self.conquering_building = building
                building.conquerors.add(self)
                break
    
    def draw(self, screen: pygame.Surface, grid_size: int) -> None:
        """Draw the unit on the screen"""
        x = int(self.grid_x * grid_size)
        y = int(self.grid_y * grid_size)
        
        # Draw unit with animation frames if available, otherwise draw circle
        if self.frames and len(self.frames) > 0:
            # Use the current animation frame
            current_frame = self.frames[self.animation_frame % len(self.frames)]
            screen.blit(current_frame, (x, y))
        else:
            # Fallback to circle representation
            center_x = int((self.grid_x + 0.5) * grid_size)
            center_y = int((self.grid_y + 0.5) * grid_size)
            radius = int(grid_size * 0.3)
            color = (0, 255, 0) if self.team == 0 else (255, 0, 0)
            pygame.draw.circle(screen, color, (center_x, center_y), radius)
        
        # Draw health bar
        bar_width = grid_size // 2
        bar_height = 4
        health_ratio = self.health / self.max_health
        center_x = int((self.grid_x + 0.5) * grid_size)
        
        # Background (red)
        pygame.draw.rect(screen, (255, 0, 0), 
                        (center_x - bar_width//2, y - 8, 
                         bar_width, bar_height))
        # Health (green)
        pygame.draw.rect(screen, (0, 255, 0), 
                        (center_x - bar_width//2, y - 8, 
                         int(bar_width * health_ratio), bar_height))

class Yenissary(Unit):
    """The main unit type in the game"""
    def __init__(self, grid_x: int, grid_y: int, team: 'Team', frames=None):
        super().__init__(grid_x, grid_y, team, frames)
        self.health = 80
        self.max_health = 80
        self.speed = 0.03
        self.attack_power = 8
        self.attack_range = 1.2
        self.attack_speed = 45

class Projectile:
    """Projectiles fired by towers and some units"""
    def __init__(self, x: float, y: float, target_x: float, target_y: float, 
                 damage: int, team: 'Team', projectile_type: str = 'arrow', target=None):
        self.x = x
        self.y = y
        self.target_x = target_x
        self.target_y = target_y
        self.damage = damage
        self.team = team
        self.projectile_type = projectile_type
        self.target = target  # Reference to the actual target object
        self.speed = 8.0
        self.active = True
        self.hit_delivered = False  # Track if damage has been dealt
        
        # Calculate direction
        dx = target_x - x
        dy = target_y - y
        dist = math.sqrt(dx*dx + dy*dy)
        self.vx = (dx / dist) * self.speed if dist > 0 else 0
        self.vy = (dy / dist) * self.speed if dist > 0 else 0
        
        # Set appearance based on type
        self.color = (255, 255, 0)  # Yellow for arrows
        if projectile_type == 'cannon':
            self.color = (200, 0, 0)  # Red for cannonballs
        
        self.radius = 3 if projectile_type == 'arrow' else 5
    
    def update(self) -> None:
        """Update projectile position and check for hits"""
        if not self.active:
            return
            
        # Move towards target
        self.x += self.vx
        self.y += self.vy
        
        # Check if reached target position
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        if dx*dx + dy*dy < 25:  # Within 5 pixels of target
            # Deal damage to target if we have a reference to it
            if self.target and not self.hit_delivered:
                self.hit_delivered = True
                if hasattr(self.target, 'health'):
                    self.target.health -= self.damage
                    print(f"{self.projectile_type} hit! Dealt {self.damage} damage. Target health: {self.target.health}")
            
            self.active = False
    
    def draw(self, screen: pygame.Surface) -> None:
        """Draw the projectile"""
        if not self.active:
            return
            
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
