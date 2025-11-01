import random
import math
from typing import List, Optional, Tuple, Dict, Set, TYPE_CHECKING
from pathfinding import Pathfinder

if TYPE_CHECKING:
    from game import TowerTacticsGame
    from units import Unit, Yenissary
    from buildings import Building, Palace, Tower

class AIController:
    """Advanced AI controller with strategic decision making"""
    def __init__(self, game: 'TowerTacticsGame'):
        self.game = game
        self.ai_team = 1  # AI team ID
        self.decision_timer = 0
        self.decision_interval = 5  # More frequent decisions for faster response
        
        # AI behavior parameters - tuned for ultra-aggressive play
        self.aggression = 1.0  # Maximum aggression (0-1)
        self.defensiveness = 0.0  # No defense, all offense (0-1)
        self.expansion_aggressiveness = 0.7  # Moderate expansion focus (0-1)
        self.strategic_balance = 1.0  # Maximum focus on offense (0-1)
        
        # Memory of player actions and map state
        self.player_strategy = {
            'aggressive': 0.7,  # Assume player is aggressive by default
            'defensive': 0.3,
            'expansion': 0.5
        }
        self.last_player_actions = []
        self.player_buildings_destroyed = 0
        self.ai_buildings_destroyed = 0
        
        # Enhanced pathfinding and targeting
        self.path_cache = {}
        self.path_cache_ttl = 0
        self.last_path_update = 0
        self.target_priority = {}  # Cache for target priorities
        self.player_palace = None  # Cache for player's main palace
        self.territory_map = None  # For territory control analysis
    
    def update(self) -> None:
        """Update AI state and make decisions with optimized performance"""
        self.decision_timer += 1
        
        # Make strategic decisions less frequently to save CPU
        if self.decision_timer >= self.decision_interval:
            self.decision_timer = 0
            try:
                self.make_strategic_decisions()
                # Update path cache less frequently to save CPU
                if self.last_path_update <= 0:
                    self._update_path_cache()
                    self.last_path_update = 3  # Update cache every 3 strategic updates
                else:
                    self.last_path_update -= 1
            except Exception as e:
                print(f"AI decision error: {e}")
                import traceback
                traceback.print_exc()
        
        # Update units more frequently than making strategic decisions
        self.update_units()
        
        # Update path cache TTL
        if self.path_cache_ttl > 0:
            self.path_cache_ttl -= 1
        
        # Periodically clear the cache to prevent memory leaks
        if random.random() < 0.01:  # 1% chance each update
            self.path_cache = {k: v for k, v in self.path_cache.items() if self.path_cache_ttl > 0}
    
    def update_units(self) -> None:
        """Update all AI-controlled units with advanced targeting"""
        from units import Yenissary
        
        # Group units for coordinated attacks
        units = [u for u in self.game.units if u.team == self.ai_team]
        enemy_units = [u for u in self.game.units if u.team != self.ai_team and u.health > 0]
        
        # Find high-value targets
        high_value_targets = self._find_high_value_targets()
        
        # Assign units to targets
        for unit in units:
            # Skip if unit already has a valid target
            if hasattr(unit, 'target') and unit.target and unit.target.health > 0:
                # Check if current target is still valid
                if self._is_target_still_valid(unit, unit.target):
                    continue
            
            # Assign new target based on strategy
            self._assign_strategic_target(unit, high_value_targets, enemy_units)
    
    def evaluate_game_state(self, game_state: Dict[str, Any]) -> float:
        """Evaluate the current game state from AI's perspective"""
        score = 0.0
        
        # Material advantage (units and buildings)
        ai_units = [u for u in game_state['units'] if u.team == self.ai_team]
        enemy_units = [u for u in game_state['units'] if u.team != self.ai_team]
        ai_buildings = [b for b in game_state['buildings'] if b.team == self.ai_team]
        enemy_buildings = [b for b in game_state['buildings'] if b.team != self.ai_team and b.team is not None]
        
        # Unit and building values
        unit_value = 10
        building_value = 30
        palace_value = 100
        
        # Calculate material score
        score += len(ai_units) * unit_value
        score -= len(enemy_units) * unit_value * 1.2  # Slightly favor reducing enemy units
        score += len(ai_buildings) * building_value
        score -= len(enemy_buildings) * building_value * 1.1
        
        # Check for palaces
        ai_palaces = [b for b in ai_buildings if hasattr(b, 'building_type') and b.building_type == 'palace']
        enemy_palaces = [b for b in enemy_buildings if hasattr(b, 'building_type') and b.building_type == 'palace']
        
        score += len(ai_palaces) * palace_value
        score -= len(enemy_palaces) * palace_value
        
        # Territory control (simplified)
        score += len(ai_buildings) * 5
        
        return score
    
    def get_possible_moves(self, game_state: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate all possible moves from current state"""
        moves = []
        ai_units = [u for u in game_state['units'] if u.team == self.ai_team]
        enemy_units = [u for u in game_state['units'] if u.team != self.ai_team]
        enemy_buildings = [b for b in game_state['buildings'] if b.team != self.ai_team and b.team is not None]
        
        # Generate unit movement/attack actions
        for unit in ai_units:
            # Attack moves
            for target in enemy_units + enemy_buildings:
                moves.append({
                    'type': 'attack',
                    'unit': unit,
                    'target': target
                })
            
            # Movement actions (simplified)
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                moves.append({
                    'type': 'move',
                    'unit': unit,
                    'dx': dx,
                    'dy': dy
                })
        
        return moves
    
    def apply_move(self, game_state: Dict[str, Any], move: Dict[str, Any]) -> Dict[str, Any]:
        """Apply a move to the game state and return new state"""
        # Create deep copy of game state
        new_state = {
            'units': [copy.deepcopy(u) for u in game_state['units']],
            'buildings': [copy.deepcopy(b) for b in game_state['buildings']]
        }
        
        # Apply move
        if move['type'] == 'attack':
            # Find corresponding unit and target in the new state
            unit = next(u for u in new_state['units'] if u.id == move['unit'].id)
            target = next((u for u in new_state['units'] if hasattr(u, 'id') and u.id == getattr(move['target'], 'id', -1)), 
                         next((b for b in new_state['buildings'] if b.id == move['target'].id), None))
            
            if target:
                target.health -= unit.attack_power
                if hasattr(target, 'health') and target.health <= 0:
                    if target in new_state['units']:
                        new_state['units'].remove(target)
                    elif target in new_state['buildings']:
                        new_state['buildings'].remove(target)
        
        elif move['type'] == 'move':
            unit = next(u for u in new_state['units'] if u.id == move['unit'].id)
            unit.x += move['dx'] * unit.speed
            unit.y += move['dy'] * unit.speed
        
        return new_state
    
    def minimax(self, game_state: Dict[str, Any], depth: int, is_maximizing: bool, alpha: float, beta: float) -> float:
        """Minimax algorithm with alpha-beta pruning"""
        if depth == 0 or self.is_terminal_state(game_state):
            return self.evaluate_game_state(game_state)
        
        if is_maximizing:
            max_eval = float('-inf')
            for move in self.get_possible_moves(game_state):
                new_state = self.apply_move(game_state, move)
                eval = self.minimax(new_state, depth - 1, False, alpha, beta)
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha:
                    break  # Beta cutoff
            return max_eval
        else:
            min_eval = float('inf')
            for move in self.get_possible_moves(game_state):
                new_state = self.apply_move(game_state, move)
                eval = self.minimax(new_state, depth - 1, True, alpha, beta)
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha:
                    break  # Alpha cutoff
            return min_eval
    
    def find_best_move(self, game_state: Dict[str, Any]) -> Dict[str, Any]:
        """Find the best move using minimax with alpha-beta pruning"""
        best_move = None
        best_eval = float('-inf')
        alpha = float('-inf')
        beta = float('inf')
        
        for move in self.get_possible_moves(game_state):
            new_state = self.apply_move(game_state, move)
            eval = self.minimax(new_state, self.search_depth - 1, False, alpha, beta)
            
            if eval > best_eval:
                best_eval = eval
                best_move = move
            
            alpha = max(alpha, eval)
            if beta <= alpha:
                break  # Beta cutoff
        
        return best_move
    
    def is_terminal_state(self, game_state: Dict[str, Any]) -> bool:
        """Check if the game is in a terminal state"""
        # Game ends if one side has no palace or units
        ai_has_palace = any(b.team == self.ai_team and hasattr(b, 'building_type') and b.building_type == 'palace' 
                           for b in game_state['buildings'])
        enemy_has_palace = any(b.team != self.ai_team and b.team is not None and hasattr(b, 'building_type') and 
                             b.building_type == 'palace' for b in game_state['buildings'])
        
        return not (ai_has_palace and enemy_has_palace)
    
    def make_strategic_decisions(self) -> None:
        """Make strategic decisions using minimax algorithm"""
        # Create game state dictionary
        game_state = {
            'units': [u for u in self.game.units],
            'buildings': [b for b in self.game.buildings]
        }
        
        # Find best move using minimax
        best_move = self.find_best_move(game_state)
        
        if best_move:
            self.execute_ai_move(best_move)
    
    def execute_ai_move(self, move: Dict[str, Any]) -> None:
        """Execute the chosen move in the actual game"""
        if move['type'] == 'attack':
            # In the actual game, we assign the unit to attack the target
            move['unit'].target = move['target']
        elif move['type'] == 'move':
            # Update unit's movement target
            unit = move['unit']
            unit.grid_x += move['dx']
            unit.grid_y += move['dy']
            # Ensure position stays within bounds
            unit.grid_x = max(0, min(unit.grid_x, self.game.grid_width - 1))
            unit.grid_y = max(0, min(unit.grid_y, self.game.grid_height - 1))
        
        # Get all AI and enemy entities
        ai_units = [u for u in self.game.units if u.team == self.ai_team and u.health > 0]
        ai_buildings = [b for b in self.game.buildings if b.team == self.ai_team and b.health > 0]
        enemy_units = [u for u in self.game.units if u.team != self.ai_team and u.health > 0]
        enemy_buildings = [b for b in self.game.buildings if b.team != self.ai_team and b.health > 0]
        
        # Find high-value targets
        high_value_targets = self._find_high_value_targets()
        
        # Calculate military strength with unit types and positions
        ai_strength = self._calculate_military_strength(ai_units, ai_buildings)
        enemy_strength = self._calculate_military_strength(enemy_units, enemy_buildings)
        
        # More aggressive strategy selection
        if len(ai_units) > len(enemy_units) * 0.7 or ai_strength > enemy_strength * 0.8:
            strategy = 'attack'  # Be more willing to attack
        elif len(ai_buildings) < 3 or len(ai_units) < 5:
            strategy = 'expand'  # Focus on expansion if weak
        else:
            strategy = 'defend'  # Fall back to defense
        
        # Execute strategy
        if strategy == 'attack':
            self._execute_offensive_strategy(ai_units, enemy_buildings, high_value_targets)
            # Even when attacking, keep some units for defense
            if len(ai_units) > 5:
                self._execute_defensive_strategy(ai_units[:len(ai_units)//3], ai_buildings, enemy_units)
        elif strategy == 'defend':
            self._execute_defensive_strategy(ai_units, ai_buildings, enemy_units)
        else:  # expand
            self._execute_expansion_strategy(ai_units, enemy_buildings)
            
        # Update AI behavior based on player's actions
        self._adapt_to_player_strategy()
        
        # Ensure AI has enough resources
        if hasattr(self.game, 'ai_resources'):
            self.game.ai_resources = min(self.game.ai_resources * 1.3, 1000)  # 30% more resources per turn
    
    def _get_connected_buildings(self, building: 'Building', all_buildings: List['Building']) -> List['Building']:
        """Find all buildings connected to the given building"""
        if not hasattr(building, 'building_type') or building.building_type not in ['tent', 'archer', 'cannon']:
            return []
            
        connected = [building]
        queue = [building]
        
        while queue:
            current = queue.pop(0)
            for other in all_buildings:
                if other not in connected and hasattr(other, 'building_type') and other.building_type in ['tent', 'archer', 'cannon']:
                    # Check if buildings are connected (within 200 pixels and same team)
                    dx = current.x - other.x
                    dy = current.y - other.y
                    distance = (dx*dx + dy*dy) ** 0.5
                    
                    if distance < 200 and current.team == other.team:
                        connected.append(other)
                        queue.append(other)
                        
        return connected
        
    def _is_connected_to_palace(self, building: 'Building', palace: 'Building') -> bool:
        """Check if a building is connected to the palace through a chain of connected buildings"""
        if not building or not palace:
            return False
            
        if building == palace:
            return True
            
        visited = set()
        queue = [building]
        
        while queue:
            current = queue.pop(0)
            if current == palace:
                return True
                
            visited.add(current)
            
            # Check all buildings to find connected ones
            for other in self.game.buildings:
                if (other not in visited and hasattr(other, 'building_type') and 
                    other.building_type in ['tent', 'archer', 'cannon', 'palace'] and
                    other.team == building.team):
                    
                    # Check if buildings are connected (within 200 pixels)
                    dx = current.x - other.x
                    dy = current.y - other.y
                    distance = (dx*dx + dy*dy) ** 0.5
                    
                    if distance < 200:
                        queue.append(other)
                        
        return False

    def _execute_offensive_strategy(self, ai_units: List['Unit'], enemy_buildings: List['Building'], 
                                 high_value_targets: List[Tuple[float, 'Building']]) -> None:
        """Execute ultra-aggressive offensive strategy focused on winning by any means necessary"""
        if not enemy_buildings or not ai_units:
            return
            
        # Get player palace if not already set
        player_palace = next((b for b in enemy_buildings if hasattr(b, 'building_type') and 
                            b.building_type == 'palace' and b.team != self.ai_team), None)
        
        # If we have idle units, make sure they're always doing something
        idle_units = [u for u in ai_units if not hasattr(u, 'target') or u.target is None]
        
        # First, assign all idle units to highest priority targets
        if idle_units and high_value_targets:
            for unit in idle_units:
                # Always prioritize player palace if it exists
                if player_palace:
                    self._assign_direct_attack(unit, player_palace)
                else:
                    # Otherwise go for highest value target
                    self._assign_unit_to_target(unit, high_value_targets[0][1])
        
        # Get all player-controlled buildings (including neutral ones near player's territory)
        player_buildings = [b for b in enemy_buildings if b.team != self.ai_team and b.team is not None]
        
        # Group units by their current target for coordinated attacks
        target_groups = {}
        for unit in ai_units:
            if hasattr(unit, 'target') and unit.target is not None:
                if unit.target not in target_groups:
                    target_groups[unit.target] = []
                target_groups[unit.target].append(unit)
        
        # Calculate total units needed for each target
        target_needs = {}
        for target_value, target in high_value_targets:
            if target.building_type == 'palace':
                target_needs[target] = max(5, len(ai_units) // 2)  # At least 5 units for palace
            elif target.building_type in ['archer', 'cannon']:
                target_needs[target] = 3  # 3 units for defensive structures
            else:
                target_needs[target] = 1  # 1 unit for regular tents
        
        # Assign units to high-value targets based on needs
        for target_value, target in high_value_targets:
            if not ai_units:
                break
                
            current_units = target_groups.get(target, [])
            needed = max(0, target_needs.get(target, 1) - len(current_units))
            
            # Assign additional units if needed
            for _ in range(min(needed, len(ai_units))):
                unit = ai_units.pop(0)
                self._assign_direct_attack(unit, target)
        
        # If we still have units left, assign them to the player palace or highest value target
        remaining_targets = []
        if player_palace:
            remaining_targets.append((float('inf'), player_palace))  # Infinite value for palace
        remaining_targets.extend(high_value_targets)
        
        if ai_units and remaining_targets:
            # Sort by value (highest first)
            remaining_targets.sort(key=lambda x: -x[0])
            
            # Distribute remaining units among top targets
            for i, unit in enumerate(ai_units):
                target = remaining_targets[i % len(remaining_targets)][1]
                self._assign_direct_attack(unit, target)
    
    def _assign_direct_attack(self, unit, target):
        """Assign a unit to directly attack a target with no delays"""
        if not unit or not target:
            return
            
        # Clear any existing path or target
        if hasattr(unit, 'path'):
            unit.path = []
        unit.target = target
        
        # Try to find a direct path first
        path = self._get_direct_path(unit, target)
        if path and len(path) > 1:
            next_pos = path[1]  # First step in path
            unit.target = (next_pos[0], next_pos[1])
            unit.path = path[1:]
        else:
            # If no path found, move directly towards target
            dx = target.x - unit.x
            dy = target.y - unit.y
            dist = (dx**2 + dy**2) ** 0.5
            if dist > 0:
                unit.target = (unit.x + (dx/dist) * 100,  # Move 100 pixels towards target
                             unit.y + (dy/dist) * 100)
            
            # Add some randomness to prevent clustering
            unit.target = (unit.target[0] + random.uniform(-30, 30),
                         unit.target[1] + random.uniform(-30, 30))
    
    def _get_direct_path(self, unit, target) -> List[Tuple[int, int]]:
        """Get the most direct path to the target using A* pathfinding"""
        from pathfinding import Pathfinder
        
        # Get unit's current grid position
        start_x, start_y = int(unit.x), int(unit.y)
        
        # Get target's grid position
        target_x, target_y = int(target.x), int(target.y)
        
        # Use A* to find the shortest path
        path = Pathfinder.find_path_to_target(
            self.game,
            start_x, start_y,
            target_x, target_y
        )
        
        return path if path else []
    
    def _can_reach_target(self, target, sample_unit) -> bool:
        """Check if there's a clear path to the target"""
        if not sample_unit:
            return False
            
        # Check if target is already in range of any AI unit
        ai_units = [u for u in self.game.units if u.team == self.ai_team and u.health > 0]
        for unit in ai_units:
            dx = unit.x - target.x
            dy = unit.y - target.y
            if (dx*dx + dy*dy) <= (unit.attack_range * 1.5) ** 2:  # Within 1.5x attack range
                return True
                
        # Otherwise check pathfinding
        path = self._get_cached_path(sample_unit, target)
        return len(path) > 0
    
    def _assign_units_to_targets(self, units: List['Unit'], targets: List[Tuple[float, 'Building']]) -> None:
        """Efficiently assign multiple units to multiple targets"""
        if not units or not targets:
            return
            
        # Sort targets by priority
        sorted_targets = sorted(targets, key=lambda x: -x[0])
        
        # Calculate required force for each target
        target_assignments = []
        for score, target in sorted_targets:
            required = self._calculate_required_force(target)
            target_assignments.append({
                'target': target,
                'required': required,
                'assigned': 0
            })
        
        # Assign units to targets
        for unit in units:
            # Find best target for this unit
            best_target = None
            best_score = -1
            
            for assignment in target_assignments:
                # Skip fully assigned targets
                if assignment['assigned'] >= assignment['required']:
                    continue
                    
                # Calculate score based on target priority and current assignment status
                score = (assignment['target'].x ** 2 + assignment['target'].y ** 2)  # Simple distance heuristic
                score /= (assignment['assigned'] + 1)  # Prefer less assigned targets
                
                if score > best_score:
                    best_score = score
                    best_target = assignment['target']
            
            if best_target:
                self._assign_unit_to_target(unit, best_target)
                # Update assignment count
                for assignment in target_assignments:
                    if assignment['target'] == best_target:
                        assignment['assigned'] += 1
                        break
        
        # Assign remaining units to secondary targets
        for unit in units:
            if high_value_targets:
                # Choose random high-value target
                target = random.choice(high_value_targets)[1]
            else:
                # Fall back to closest enemy building
                target = min(
                    enemy_buildings,
                    key=lambda b: self._distance(unit, b)
                )
            self._assign_unit_to_target(unit, target)
            
        # Special case: If we have a significant advantage, split forces
        if len(ai_units) > 15:
            self._execute_flanking_maneuver(ai_units, enemy_buildings)
    
    def _execute_defensive_strategy(self, ai_units: List['Unit'], ai_buildings: List['Building'], 
                                  enemy_units: List['Unit']) -> None:
        """Execute advanced defensive strategy with layered protection and smart positioning"""
        if not ai_buildings or not ai_units:
            return
            
        # Find AI's main palace and defensive structures
        ai_palace = next((b for b in ai_buildings if hasattr(b, 'building_type') and 
                         b.building_type == 'palace'), None)
        
        if not ai_palace:
            return
            
        # Find defensive structures
        defensive_structures = [b for b in ai_buildings 
                              if hasattr(b, 'building_type') and b.building_type in ['archer', 'cannon']]
        
        # Find units that are idle or not in combat
        available_units = [u for u in ai_units if not hasattr(u, 'in_combat') or not u.in_combat]
        
        # Create defensive positions around palace
        defensive_positions = [
            (ai_palace.x - 100, ai_palace.y - 100),  # Top-left
            (ai_palace.x + 100, ai_palace.y - 100),  # Top-right
            (ai_palace.x - 100, ai_palace.y + 100),  # Bottom-left
            (ai_palace.x + 100, ai_palace.y + 100),  # Bottom-right
            (ai_palace.x, ai_palace.y - 150),        # Top
            (ai_palace.x, ai_palace.y + 150),        # Bottom
            (ai_palace.x - 150, ai_palace.y),        # Left
            (ai_palace.x + 150, ai_palace.y)         # Right
        ]
        
        # Assign units to defensive positions
        for i, unit in enumerate(available_units[:len(defensive_positions)]):
            unit.target = defensive_positions[i % len(defensive_positions)]
            
        # Remaining units will actively defend
        for unit in available_units[len(defensive_positions):]:
            # Find closest enemy unit to our palace
            if enemy_units:
                closest_enemy = min(enemy_units, 
                                  key=lambda e: ((e.x - ai_palace.x)**2 + 
                                               (e.y - ai_palace.y)**2) ** 0.5)
                dist_to_enemy = ((unit.x - closest_enemy.x)**2 + 
                               (unit.y - closest_enemy.y)**2) ** 0.5
                
                if dist_to_enemy < 400:  # Increased engagement range to 400 pixels
                    self._assign_direct_attack(unit, closest_enemy)
                    continue
            
            # Patrol between palace and nearby defensive structures
            if defensive_structures:
                closest_structure = min(defensive_structures,
                                     key=lambda s: ((s.x - unit.x)**2 + (s.y - unit.y)**2) ** 0.5)
                
                # Move between palace and structure
                if random.random() < 0.5:
                    unit.target = (closest_structure.x, closest_structure.y)
                else:
                    unit.target = (ai_palace.x + random.uniform(-50, 50), 
                                 ai_palace.y + random.uniform(-50, 50))
            else:
                # Circle around palace if no structures
                angle = (time.time() * 0.5) % (2 * 3.14159)  # Rotate around palace
                radius = 100 + (unit.id % 3) * 30  # Stagger the radius to prevent stacking
                unit.target = (ai_palace.x + math.cos(angle) * radius,
                             ai_palace.y + math.sin(angle) * radius)
            return
        
        # Fallback to standard defense if no palace found (shouldn't happen)
        threatened_buildings = []
        for building in ai_buildings:
            threat_level = 0
            nearby_enemies = [u for u in enemy_units 
                            if ((u.x - building.x)**2 + (u.y - building.y)**2) < 200**2]  # 200px radius
            
            for enemy in nearby_enemies:
                # Calculate threat based on distance and enemy type
                distance = ((enemy.x - building.x)**2 + (enemy.y - building.y)**2) ** 0.5
                threat = 100 / (distance + 1)  # Closer = higher threat
                if hasattr(enemy, 'damage'):
                    threat *= (1 + enemy.damage * 0.5)  # Higher damage = more threatening
                threat_level += threat
            
            if threat_level > 0:
                # Add building value multiplier (palace is most important)
                value_multiplier = 3.0 if hasattr(building, 'building_type') and building.building_type == 'palace' else 2.0 if hasattr(building, 'building_type') and building.building_type in ['archer', 'cannon'] else 1.0
                threatened_buildings.append((threat_level * value_multiplier, building, nearby_enemies))
        
        # Sort by threat level (highest first)
        threatened_buildings.sort(key=lambda x: -x[0])
        
        # Assign units to defend threatened buildings
        units_assigned = set()
        
        for threat, building, enemies in threatened_buildings:
            if not ai_units:
                break
                
            # Calculate required defenders (more for higher threat)
            required_defenders = min(1 + int(threat / 50), 4)  # 1-4 defenders per building
            
            # Find closest available units
            defenders = []
            for unit in sorted(ai_units, 
                             key=lambda u: (u.x - building.x)**2 + (u.y - building.y)**2):
                if unit not in units_assigned:
                    defenders.append(unit)
                    units_assigned.add(unit)
                    if len(defenders) >= required_defenders:
                        break
            
            if not defenders:
                continue
            
            # Assign defenders to engage nearby enemies or guard positions
            if enemies:
                # Attack nearby enemies
                for i, enemy in enumerate(enemies[:len(defenders)]):
                    self._assign_unit_to_target(defenders[i], enemy)
            else:
                # Take up defensive positions
                positions = self._create_defensive_positions(building, len(defenders))
                for i, pos in enumerate(positions):
                    if i < len(defenders):
                        self._assign_unit_to_target(defenders[i], pos)
        
        # Any remaining units join the attack or patrol
        remaining_units = [u for u in ai_units if u not in units_assigned]
        if remaining_units:
            # If we have a lot of units, send some to attack
            if len(remaining_units) > 5:
                attack_force = remaining_units[:len(remaining_units)//2]
                self._execute_offensive_strategy(
                    attack_force,
                    [b for b in self.game.buildings if b.team not in [self.ai_team, None]],
                    self._find_high_value_targets()
                )
                remaining_units = remaining_units[len(attack_force):]
            
            # Patrol with remaining units
            if remaining_units and ai_buildings:
                self._assign_patrol_duties(remaining_units, ai_buildings)
    
    def _execute_expansion_strategy(self, ai_units: List['Unit'], enemy_buildings: List['Building']) -> None:
        """Execute advanced expansion strategy with intelligent pathfinding and connection building"""
        if not ai_units:
            return
            
        # Find all buildings in the game
        all_buildings = self.game.buildings if hasattr(self, 'game') else []
        
        # Find neutral or enemy buildings to capture, prioritizing strategic positions
        target_buildings = []
        for building in enemy_buildings:
            if building.team != self.ai_team and building.health > 0:
                # Calculate strategic value
                value = 0
            ai_center_x = sum(b.x for b in ai_buildings) / len(ai_buildings)
            ai_center_y = sum(b.y for b in ai_buildings) / len(ai_buildings)
            
            target_buildings.sort(
                key=lambda b: (
                    (b.x - ai_center_x)**2 + (b.y - ai_center_y)**2,  # Distance to AI center
                    -self._building_strategic_value(b)  # Then by strategic value
                )
            )
        
        # Assign units to capture targets
        units_per_target = max(1, len(ai_units) // max(1, len(target_buildings)))
        
        for i, target in enumerate(target_buildings):
            start_idx = i * units_per_target
            end_idx = start_idx + units_per_target
            
            if start_idx >= len(ai_units):
                break
                
            # Assign units to this target
            for unit in ai_units[start_idx:end_idx]:
                if not hasattr(unit, 'target') or not unit.target or unit.target.health <= 0:
                    self._assign_unit_to_target(unit, target)
        
        # Any remaining units can be used for defense or attacking
        remaining_units = [u for u in ai_units if not hasattr(u, 'target') or not u.target]
        if remaining_units and enemy_buildings:
            # Use remaining units to attack enemy buildings
            self._execute_offensive_strategy(remaining_units, enemy_buildings, [])
    
    def _analyze_game_state(self) -> None:
        """Analyze the current game state to adapt AI behavior"""
        # Track player actions and adapt strategy
        # This is a placeholder for more sophisticated analysis
        pass
        
    def _find_high_value_targets(self) -> List[Tuple[float, 'Building']]:
        """Find and rank high-value targets with extreme focus on winning the game"""
        from buildings import Palace
        
        # Find player's main palace if not cached
        if not self.player_palace:
            for building in self.game.buildings:
                if building.team != self.ai_team and building.team is not None and isinstance(building, Palace):
                    self.player_palace = building
                    break
        
        targets = []
        
        # Get all player-controlled buildings (including neutral ones near player's territory)
        player_buildings = [b for b in self.game.buildings 
                          if (b.team != self.ai_team and b.team is not None) or 
                             (b.team is None and self._is_near_player_territory(b))]
        
        # First, add player's palace with highest priority
        if self.player_palace and self.player_palace.health > 0:
            # Start with a very high base value
            palace_value = 100000  # Extremely high base value for palace
            
            # Increase value based on game progress
            game_time = pygame.time.get_ticks() / 1000  # Game time in seconds
            palace_value += min(50000, game_time * 100)  # Increase value over time
            
            # Add to targets with highest priority
            targets.append((palace_value, self.player_palace))
        
        # Then add player's defensive structures with high priority
        for building in player_buildings:
            if not hasattr(building, 'building_type') or building == self.player_palace:
                continue
                
            value = 0
            
            # Very high priority for player-controlled defensive structures
            if building.building_type in ['archer', 'cannon']:
                value = 50000  # Extremely high priority for defensive structures
            elif building.building_type == 'tent':
                value = 10000  # High priority for resource buildings
            
            # Increase value if this building is connected to other player buildings
            connected_buildings = self._get_connected_buildings(building, player_buildings)
            if connected_buildings:
                # The more buildings are connected, the higher the value
                value *= (1 + len(connected_buildings) * 0.75)  # 75% increase per connection
            
            # Check if this building is on the path to the palace
            if self.player_palace and self._is_blocking_path(building, self.player_palace):
                value *= 3  # Triple the value for blocking buildings
            
            # Calculate path distance to this building from AI's main base
            distance = self._get_path_distance_to_building(building)
            if distance > 0:
                # Scale value based on proximity (closer = higher value)
                value = max(5000, value * (5000 / (distance + 100)))
            
            # If this building is near the player's palace, increase its value
            if self.player_palace:
                dist_to_palace = ((building.x - self.player_palace.x)**2 + 
                                (building.y - self.player_palace.y)**2) ** 0.5
                if dist_to_palace < 300:  # Within 300 pixels of palace
                    value *= 2
            
            targets.append((value, building))
        
        # Sort by value (highest first) and return
        return sorted(targets, key=lambda x: -x[0])
    
    def _is_near_player_territory(self, building, max_distance=300):
        """Check if a neutral building is near player-controlled territory"""
        if building.team is not None:
            return False
            
        for b in self.game.buildings:
            if b.team != self.ai_team and b.team is not None:  # Player-controlled building
                dx = building.x - b.x
                dy = building.y - b.y
                distance = (dx*dx + dy*dy) ** 0.5
                if distance < max_distance:
                    return True
        return False
    
    def _building_strategic_value(self, building: 'Building') -> float:
        """Calculate strategic value of a building with focus on path to victory"""
        value = 0
        from buildings import Palace
        
        # Base value based on building type (higher values = higher priority)
        if isinstance(building, Palace):
            value += 10000  # Maximum priority for main palace
        elif hasattr(building, 'building_type'):
            if building.building_type in ['archer', 'cannon']:
                value += 1500  # Very high priority for defensive structures
            elif building.building_type == 'tent':
                value += 600   # High priority for resource buildings
        
        # Increase value if building is on the path to player's palace
        if self.player_palace and self._is_on_path_to_palace(building):
            value *= 1.5
        
        # Consider building's health (weaker buildings are better targets)
        if hasattr(building, 'health') and hasattr(building, 'max_health'):
            health_ratio = building.health / building.max_health
            value *= (1.5 - health_ratio)  # Lower health = higher value (up to 1.5x)
        
        # Adjust value based on distance to nearest AI unit (closer = better)
        ai_units = [u for u in self.game.units if u.team == self.ai_team and u.health > 0]
        if ai_units:
            min_distance = min(
                ((u.x - building.x)**2 + (u.y - building.y)**2) ** 0.5 
                for u in ai_units
            )
            # Closer targets get higher value, but not as dramatically as before
            value = max(100, value * (500 / (min_distance + 200)))
        
        return value
    
    def _calculate_military_strength(self, units: List['Unit'], buildings: List['Building']) -> float:
        """Calculate military strength considering units and buildings"""
        unit_strength = sum(u.health * (1 + u.damage/10) for u in units)
        building_strength = sum(b.health * (2 if b.building_type in ['archer', 'cannon'] else 1) 
                              for b in buildings)
        return unit_strength + building_strength
    
    def _determine_strategy(self, ai_strength: float, enemy_strength: float, 
                           ai_building_count: int, enemy_building_count: int) -> str:
        """Determine the best strategy based on current game state"""
        strength_ratio = ai_strength / (enemy_strength + 0.1)  # Avoid division by zero
        building_ratio = ai_building_count / (enemy_building_count + 0.1)
        
        if strength_ratio > 1.5 and building_ratio > 0.8:
            return 'attack'  # Strong advantage, go on offense
        elif strength_ratio < 0.7 or building_ratio < 0.6:
            return 'defend'  # At a disadvantage, play defensively
        else:
            return 'expand'  # Otherwise, expand territory
    
    def _is_target_still_valid(self, unit: 'Unit', target) -> bool:
        """Check if the current target is still valid"""
        if not target or not hasattr(target, 'health') or target.health <= 0:
            return False
            
        # Check if target is too far away
        max_distance = 300  # pixels
        dx = unit.x - (target.x if hasattr(target, 'x') else target[0])
        dy = unit.y - (target.y if hasattr(target, 'y') else target[1])
        return (dx*dx + dy*dy) <= max_distance*max_distance
    
    def _find_strategic_positions(self) -> List[Tuple[int, int]]:
        """Find strategic positions between AI base and player base for expansion"""
        if not hasattr(self, 'player_palace') or not self.player_palace:
            return []
            
        # Find AI palace
        ai_palace = next((b for b in self.game.buildings 
                         if hasattr(b, 'building_type') and 
                         b.building_type == 'palace' and 
                         b.team == self.ai_team), None)
        
        if not ai_palace:
            return []
            
        # Calculate direction vector from AI palace to player palace
        dx = self.player_palace.x - ai_palace.x
        dy = self.player_palace.y - ai_palace.y
        dist = (dx**2 + dy**2) ** 0.5
        
        # Normalize direction
        if dist > 0:
            dx, dy = dx/dist, dy/dist
        
        # Generate positions along the path
        positions = []
        for i in range(1, 4):  # 3 strategic points
            # Position along the direct path
            x = int(ai_palace.x + (dx * dist * i / 4))
            y = int(ai_palace.y + (dy * dist * i / 4))
            
            # Add some perpendicular offset for each point to create a wider front
            offset = 100 if i % 2 == 0 else -100
            perp_dx = -dy * offset
            perp_dy = dx * offset
            
            positions.append((x + perp_dx, y + perp_dy))
        
        return positions
    
    def _consider_building_defense(self, unit, position):
        """Consider building a defensive structure at the given position"""
        from buildings import ArcherTower, CannonTower  # Assuming these classes exist
        
        # Only build if we have enough resources (you'll need to track resources)
        if not hasattr(self, 'resources') or self.resources < 100:  # Example cost
            return
            
        # Check if there's already a building nearby
        too_close = any(
            (b.x - position[0])**2 + (b.y - position[1])**2 < 2500  # 50px radius
            for b in self.game.buildings
            if hasattr(b, 'building_type') and b.building_type in ['archer', 'cannon']
        )
        
        if not too_close:
            # Alternate between archer and cannon towers
            if len([b for b in self.game.buildings 
                   if hasattr(b, 'building_type') and b.building_type == 'archer']) < 3:  # Max 3 archer towers
                new_tower = ArcherTower(position[0], position[1], self.ai_team)
            else:
                new_tower = CannonTower(position[0], position[1], self.ai_team)
                
            self.game.buildings.append(new_tower)
            self.resources -= 100  # Deduct resources
    
    def _assign_unit_to_target(self, unit: 'Unit', target: 'Building') -> None:
        """Assign a unit to attack a specific target with improved pathfinding and persistence"""
        if not unit or not target:
            return
            
        # Set the target
        unit.target = target
        unit.last_target_time = time.time()  # Track when we set this target
        
        # Clear any existing path that might be stuck
        if hasattr(unit, 'path'):
            # If we've been trying to reach this target for too long, clear the path
            if hasattr(unit, 'last_target_time') and time.time() - unit.last_target_time > 5.0:  # 5 seconds
                unit.path = []
        else:
            unit.path = []
        
        # First try direct line of sight with a wider angle
        if self._has_line_of_sight(unit, target, max_angle=45):  # 45 degree cone
            # Move directly towards target if visible
            unit.target = (target.x, target.y)
            
            # If very close to target, try to path around obstacles
            dist = ((unit.x - target.x)**2 + (unit.y - target.y)**2) ** 0.5
            if dist < 200:  # If within 200 pixels
                # Try to find a path that gets us even closer
                path = self._get_direct_path(unit, target)
                if path and len(path) > 1:
                    unit.path = path[1:]
                    next_pos = unit.path[0]
                    unit.target = (next_pos[0], next_pos[1])
            return
            
        # If no direct line of sight, use A* pathfinding with obstacle avoidance
        path = self._get_direct_path(unit, target)
        if path and len(path) > 1:
            # Set the path (skip the first point which is the current position)
            unit.path = path[1:]
            
            # Set the immediate target to the next point in the path
            if unit.path:
                next_pos = unit.path[0]
                unit.target = (next_pos[0], next_pos[1])
                
                # If we're not making progress, try to find a new path
                if hasattr(unit, 'last_pos') and hasattr(unit, 'last_pos_time'):
                    dist_moved = ((unit.x - unit.last_pos[0])**2 + 
                                (unit.y - unit.last_pos[1])**2) ** 0.5
                    time_elapsed = time.time() - unit.last_pos_time
                    
                    if time_elapsed > 2.0 and dist_moved < 10:  # Stuck for 2 seconds
                        # Try to find a new path with different parameters
                        unit.path = []
                        path = self._get_direct_path(unit, target, avoid_obstacles=True)
                        if path and len(path) > 1:
                            unit.path = path[1:]
                            next_pos = unit.path[0]
                            unit.target = (next_pos[0], next_pos[1])
                
                unit.last_pos = (unit.x, unit.y)
                unit.last_pos_time = time.time()
        else:
            # If no path found, try to move in the general direction with obstacle avoidance
            dx = target.x - unit.x
            dy = target.y - unit.y
            dist = (dx**2 + dy**2) ** 0.5
            
            if dist > 0:
                # Move in the general direction of the target, but try to avoid obstacles
                move_dist = min(100, dist)  # Don't overshoot the target
                target_x = unit.x + (dx/dist) * move_dist
                target_y = unit.y + (dy/dist) * move_dist
                
                # Check for obstacles in the way
                obstacle = self._find_obstacle_in_path(unit, (target_x, target_y))
                if obstacle:
                    # Try to go around the obstacle
                    avoid_x, avoid_y = self._calculate_avoidance(unit, obstacle, (dx, dy))
                    unit.target = (target_x + avoid_x, target_y + avoid_y)
                else:
                    unit.target = (target_x, target_y)
    
    def _has_line_of_sight(self, unit, target, max_angle=30):
        """Check if there's line of sight to the target within a certain angle"""
        # Existing line of sight check
        if not super()._has_line_of_sight(unit, target):
            return False
            
        # Additional angle check
        dx = target.x - unit.x
        dy = target.y - unit.y
        dist = (dx**2 + dy**2) ** 0.5
        
        if dist == 0:
            return True
            
        # Normalize direction
        dx, dy = dx/dist, dy/dist
        
        # Get unit's facing direction (if available)
        if hasattr(unit, 'facing_dx') and hasattr(unit, 'facing_dy'):
            # Calculate angle between facing direction and target
            dot = dx * unit.facing_dx + dy * unit.facing_dy
            angle = math.degrees(math.acos(max(-1, min(1, dot))))
            
            return angle <= max_angle
            
        return True  # If no facing direction, assume we can see it
    
    def _has_line_of_sight(self, unit: 'Unit', target: 'Building') -> bool:
        """Check if there's a clear line of sight between unit and target"""
        # Simple line-of-sight check (can be enhanced with actual collision detection)
        dx = target.x - unit.x
        dy = target.y - unit.y
        distance = (dx**2 + dy**2) ** 0.5
        
        # If target is within a certain distance, consider it in line of sight
        return distance < 200  # 200 pixels is considered within line of sight
    
    def _distance(self, obj1, obj2) -> float:
        """Calculate distance between two game objects"""
        x1 = obj1.x if hasattr(obj1, 'x') else obj1[0]
        y1 = obj1.y if hasattr(obj1, 'y') else obj1[1]
        x2 = obj2.x if hasattr(obj2, 'x') else obj2[0]
        y2 = obj2.y if hasattr(obj2, 'y') else obj2[1]
        return ((x1 - x2)**2 + (y1 - y2)**2) ** 0.5
    
    def _calculate_required_force(self, target: 'Building') -> int:
        """Calculate how many units are needed to take a target"""
        if hasattr(target, 'building_type'):
            if target.building_type == 'palace':
                return 5
            elif target.building_type in ['archer', 'cannon']:
                return 3
            elif target.building_type == 'tent':
                return 2
        return 1
    
    def _create_defensive_positions(self, building: 'Building', count: int) -> List[Tuple[int, int]]:
        """Create defensive positions around a building"""
        positions = []
        radius = 60  # Distance from building center
        
        for i in range(count):
            angle = (i * (2 * 3.14159 / max(1, count)))  # Evenly distribute around the building
            x = building.x + int(radius * math.cos(angle))
            y = building.y + int(radius * math.sin(angle))
            positions.append((x, y))
            
        return positions
    
    def _assign_patrol_duties(self, units: List['Unit'], buildings: List['Building']) -> None:
        """Assign patrol routes to idle units"""
        if not units or not buildings:
            return
            
        # Sort buildings by importance
        important_buildings = sorted(
            buildings,
            key=lambda b: 0 if isinstance(b, Palace) else 1 if b.building_type in ['archer', 'cannon'] else 2
        )
        
        # Assign units to patrol between important buildings
        for i, unit in enumerate(units):
            if not hasattr(unit, 'target') or not unit.target:
                target_building = important_buildings[i % len(important_buildings)]
                self._assign_unit_to_target(unit, target_building)
    
    def _execute_flanking_maneuver(self, ai_units: List['Unit'], enemy_buildings: List['Building']) -> None:
        """Execute a flanking maneuver with available units"""
        if not enemy_buildings or len(ai_units) < 5:
            return
            
        # Split forces into two groups
        group1 = ai_units[:len(ai_units)//2]
        group2 = ai_units[len(ai_units)//2:]
        
        # Find two different targets
        targets = sorted(
            enemy_buildings,
            key=lambda b: self._building_strategic_value(b),
            reverse=True
        )[:2]
        
        if len(targets) >= 2:
            # Attack from two directions
            for unit in group1:
                self._assign_unit_to_target(unit, targets[0])
            for unit in group2:
                self._assign_unit_to_target(unit, targets[1])
        elif targets:
            # Attack single target from two sides
            target = targets[0]
            for i, unit in enumerate(ai_units):
                # Alternate approach angles
                angle = (i % 2) * 3.14159  # 0 or 180 degrees
                offset_x = int(100 * math.cos(angle))
                offset_y = int(100 * math.sin(angle))
                approach_pos = (target.x + offset_x, target.y + offset_y)
                self._assign_unit_to_target(unit, approach_pos)
    
    def _adapt_to_player_strategy(self) -> None:
        """Adjust AI behavior based on player's actions"""
        # This is a simplified version - in a real game, you'd track more player metrics
        ai_buildings = [b for b in self.game.buildings if b.team == self.ai_team]
        player_buildings = [b for b in self.game.buildings if b.team != self.ai_team and b.team is not None]
        
        # If player is being aggressive, become more defensive
        if len(player_buildings) > len(ai_buildings) * 1.5:
            self.defensiveness = min(0.8, self.defensiveness + 0.05)
            self.aggression = max(0.3, self.aggression - 0.03)
        # If player is being defensive, be more aggressive
        elif len(ai_buildings) > len(player_buildings) * 1.5:
            self.aggression = min(0.95, self.aggression + 0.05)
            self.defensiveness = max(0.2, self.defensiveness - 0.03)
