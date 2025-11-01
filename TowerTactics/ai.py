import random
from typing import List, Optional, Tuple, Dict, TYPE_CHECKING
from pathfinding import Pathfinder

if TYPE_CHECKING:
    from game import TowerTacticsGame
    from units import Unit
    from buildings import Building

class AIController:
    """Controls AI units and buildings"""
    def __init__(self, game: 'TowerTacticsGame'):
        self.game = game
        self.ai_team = 1  # Assuming 1 is the AI team
        self.decision_timer = 0
        self.decision_interval = 30  # Frames between AI decisions
        
        # AI behavior parameters
        self.aggression = 0.7  # 0 to 1, higher means more aggressive
        self.defensiveness = 0.5  # 0 to 1, higher means more defensive
        self.expansion_aggressiveness = 0.6  # 0 to 1, higher means more likely to expand
    
    def update(self) -> None:
        """Update AI state and make decisions"""
        self.decision_timer += 1
        if self.decision_timer >= self.decision_interval:
            self.decision_timer = 0
            self.make_strategic_decisions()
        
        # Update AI units
        self.update_units()
    
    def update_units(self) -> None:
        """Update all AI-controlled units"""
        from units import Yenissary
        
        for unit in self.game.units:
            if unit.team != self.ai_team:
                continue
                
            # Skip if unit already has a target
            if unit.target and unit.target.health > 0:
                continue
            
            # Find a new target
            self.assign_target(unit)
    
    def assign_target(self, unit: 'Unit') -> None:
        """Assign a target to an AI unit"""
        # Find all potential targets
        potential_targets = []
        
        # Check enemy units
        for target_unit in self.game.units:
            if target_unit.team != self.ai_team and target_unit.health > 0:
                # Calculate distance to target
                dx = target_unit.grid_x - unit.grid_x
                dy = target_unit.grid_y - unit.grid_y
                distance = (dx*dx + dy*dy) ** 0.5
                
                # Add to potential targets with a score based on distance and unit type
                score = 100 / (distance + 1)  # Prefer closer targets
                if isinstance(target_unit, Yenissary):
                    score *= 1.2  # Slight preference for attacking enemy units
                
                potential_targets.append((score, target_unit))
        
        # Check enemy buildings
        for building in self.game.buildings:
            if building.team != self.ai_team and building.health > 0:
                # Calculate distance to building center
                center_x = building.grid_x + building.width / 2
                center_y = building.grid_y + building.height / 2
                dx = center_x - unit.grid_x
                dy = center_y - unit.grid_y
                distance = (dx*dx + dy*dy) ** 0.5
                
                # Add to potential targets with a score based on distance and building type
                score = 80 / (distance + 1)  # Base score for buildings
                
                # Prioritize palaces, then towers, then tents
                if hasattr(building, 'building_type'):
                    if building.building_type == 'palace':
                        score *= 2.0
                    elif building.building_type in ['archer', 'cannon']:
                        score *= 1.5
                
                potential_targets.append((score, building))
        
        # If no targets found, return
        if not potential_targets:
            return
        
        # Sort targets by score (highest first)
        potential_targets.sort(reverse=True, key=lambda x: x[0])
        
        # Select the best target that has a valid path
        for score, target in potential_targets[:5]:  # Check top 5 targets
            # Find a path to the target
            if hasattr(target, 'grid_x'):
                # Target is a unit or building
                path = Pathfinder.find_path_to_target(
                    self.game,
                    unit.grid_x, unit.grid_y,
                    target.grid_x, target.grid_y
                )
            else:
                # Target is a position
                path = Pathfinder.find_path_to_target(
                    self.game,
                    unit.grid_x, unit.grid_y,
                    target[0], target[1]
                )
            
            if path:
                unit.target = target
                unit.path = path[1:]  # Exclude current position
                break
    
    def make_strategic_decisions(self) -> None:
        """Make high-level strategic decisions for the AI"""
        # Count AI units and buildings
        ai_units = [u for u in self.game.units if u.team == self.ai_team]
        ai_buildings = [b for b in self.game.buildings if b.team == self.ai_team]
        
        # Count enemy units and buildings
        enemy_units = [u for u in self.game.units if u.team != self.ai_team]
        enemy_buildings = [b for b in self.game.buildings if b.team != self.ai_team]
        
        # Calculate military strength
        ai_strength = sum(unit.health for unit in ai_units)
        enemy_strength = sum(unit.health for unit in enemy_units)
        
        # Decide whether to attack or defend
        if ai_strength > enemy_strength * (1.5 - self.aggression):
            # Attack!
            self.issue_attack_orders(ai_units, enemy_buildings[0] if enemy_buildings else None)
        else:
            # Defend or expand
            if random.random() < self.defensiveness:
                self.issue_defend_orders(ai_units, ai_buildings[0] if ai_buildings else None)
            else:
                self.issue_expand_orders(ai_units, ai_buildings)
    
    def issue_attack_orders(self, units: List['Unit'], target: Optional['Building']) -> None:
        """Order units to attack enemy structures"""
        if not target:
            return
            
        for unit in units:
            if not unit.target or random.random() < 0.3:  # 30% chance to switch targets
                unit.target = target
                unit.path = Pathfinder.find_path_to_target(
                    self.game,
                    unit.grid_x, unit.grid_y,
                    target.grid_x + target.width//2, 
                    target.grid_y + target.height//2
                ) or []
    
    def issue_defend_orders(self, units: List['Unit'], base: Optional['Building']) -> None:
        """Order units to defend key structures"""
        if not base:
            return
            
        # Position units in a defensive formation around the base
        positions = [
            (base.grid_x - 2, base.grid_y - 2),
            (base.grid_x + base.width + 1, base.grid_y - 2),
            (base.grid_x - 2, base.grid_y + base.height + 1),
            (base.grid_x + base.width + 1, base.grid_y + base.height + 1)
        ]
        
        for i, unit in enumerate(units[:4]):  # Only assign to first 4 units
            if not unit.target or random.random() < 0.2:  # 20% chance to switch positions
                target_pos = positions[i % len(positions)]
                unit.target = target_pos
                unit.path = Pathfinder.find_path_to_target(
                    self.game,
                    unit.grid_x, unit.grid_y,
                    target_pos[0], target_pos[1]
                ) or []
    
    def issue_expand_orders(self, units: List['Unit'], buildings: List['Building']) -> None:
        """Order units to expand to new locations"""
        if not buildings:
            return
            
        # Find a location to expand to (for now, just a random position)
        base = next((b for b in buildings if hasattr(b, 'building_type') and b.building_type == 'palace'), None)
        if not base:
            return
            
        # Find a position away from the base
        direction = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        expand_x = base.grid_x + direction[0] * random.randint(5, 10)
        expand_y = base.grid_y + direction[1] * random.randint(5, 10)
        
        # Make sure the position is within bounds
        expand_x = max(0, min(expand_x, len(self.game.grid[0]) - 1))
        expand_y = max(0, min(expand_y, len(self.game.grid) - 1))
        
        # Send units to the expansion location
        for i, unit in enumerate(units[:3]):  # Only send up to 3 units
            if not unit.target or random.random() < 0.3:  # 30% chance to switch targets
                unit.target = (expand_x + i % 2, expand_y + i // 2)
                unit.path = Pathfinder.find_path_to_target(
                    self.game,
                    unit.grid_x, unit.grid_y,
                    expand_x + i % 2, 
                    expand_y + i // 2
                ) or []
