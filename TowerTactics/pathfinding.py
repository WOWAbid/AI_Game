import heapq
from typing import List, Tuple, Dict, Set, Optional

class Node:
    """A node in the pathfinding grid"""
    __slots__ = ['x', 'y', 'g', 'h', 'f', 'parent']
    
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y
        self.g = 0  # Cost from start to current node
        self.h = 0  # Heuristic cost from current node to end
        self.f = 0  # Total cost (g + h)
        self.parent = None  # type: Optional[Node]
    
    def __lt__(self, other: 'Node') -> bool:
        return self.f < other.f
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Node):
            return False
        return self.x == other.x and self.y == other.y
    
    def __hash__(self) -> int:
        return hash((self.x, self.y))

class AStar:
    """A* pathfinding implementation"""
    @staticmethod
    def heuristic(a: Node, b: Node) -> float:
        """Calculate the Manhattan distance between two nodes"""
        return abs(a.x - b.x) + abs(a.y - b.y)
    
    @staticmethod
    def get_neighbors(grid: List[List[Optional[object]]], node: Node) -> List[Node]:
        """Get walkable neighboring nodes"""
        neighbors = []
        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:  # 4-directional movement
            x, y = node.x + dx, node.y + dy
            
            # Check if the neighbor is within grid bounds
            if 0 <= x < len(grid[0]) and 0 <= y < len(grid):
                # Check if the cell is walkable (None or contains a non-blocking object)
                if grid[y][x] is None or not hasattr(grid[y][x], 'blocks_movement') or not grid[y][x].blocks_movement():
                    neighbors.append(Node(x, y))
        
        return neighbors
    
    @staticmethod
    def find_path(grid: List[List[Optional[object]]], 
                 start: Tuple[int, int], 
                 end: Tuple[int, int]) -> Optional[List[Tuple[int, int]]]:
        """
        Find a path from start to end using A* algorithm.
        Returns a list of (x, y) tuples representing the path, or None if no path exists.
        """
        # Create start and end nodes
        start_node = Node(start[0], start[1])
        end_node = Node(end[0], end[1])
        
        # Initialize open and closed sets
        open_set = []
        closed_set = set()
        open_set.append(start_node)
        
        # Dictionary to keep track of nodes in the open set for quick lookup
        open_set_lookup = {start_node}
        
        # Main loop
        while open_set:
            # Get the node with the lowest f score
            current = heapq.heappop(open_set)
            open_set_lookup.remove(current)
            
            # Check if we've reached the end
            if current == end_node:
                path = []
                while current:
                    path.append((current.x, current.y))
                    current = current.parent
                return path[::-1]  # Return reversed path
            
            closed_set.add(current)
            
            # Check neighbors
            for neighbor_pos in [(0, 1), (1, 0), (0, -1), (-1, 0)]:  # 4-directional movement
                neighbor_x = current.x + neighbor_pos[0]
                neighbor_y = current.y + neighbor_pos[1]
                
                # Check if neighbor is within bounds
                if not (0 <= neighbor_x < len(grid[0]) and 0 <= neighbor_y < len(grid)):
                    continue
                
                # Check if neighbor is walkable
                cell = grid[neighbor_y][neighbor_x]
                if cell is not None and hasattr(cell, 'blocks_movement') and cell.blocks_movement():
                    continue
                
                # Create neighbor node
                neighbor = Node(neighbor_x, neighbor_y)
                
                # Skip if neighbor is in closed set
                if neighbor in closed_set:
                    continue
                
                # Calculate new g score
                new_g = current.g + 1
                
                # Check if neighbor is not in open set or we found a better path
                if neighbor not in open_set_lookup or new_g < neighbor.g:
                    neighbor.g = new_g
                    neighbor.h = AStar.heuristic(neighbor, end_node)
                    neighbor.f = neighbor.g + neighbor.h
                    neighbor.parent = current
                    
                    if neighbor not in open_set_lookup:
                        heapq.heappush(open_set, neighbor)
                        open_set_lookup.add(neighbor)
        
        # No path found
        return None

class Pathfinder:
    """High-level pathfinding interface for the game"""
    @staticmethod
    def find_path_to_target(game: 'TowerTacticsGame', 
                          start_x: float, 
                          start_y: float,
                          target_x: float,
                          target_y: float) -> Optional[List[Tuple[int, int]]]:
        """
        Find a path from (start_x, start_y) to (target_x, target_y).
        Returns a list of (x, y) grid coordinates representing the path, or None if no path exists.
        """
        # Convert positions to grid coordinates
        start_grid_x = int(start_x)
        start_grid_y = int(start_y)
        target_grid_x = int(target_x)
        target_grid_y = int(target_y)
        
        # Check if start or end is out of bounds
        if (not (0 <= start_grid_x < len(game.grid[0])) or 
            not (0 <= start_grid_y < len(game.grid)) or
            not (0 <= target_grid_x < len(game.grid[0])) or 
            not (0 <= target_grid_y < len(game.grid))):
            return None
        
        # If start and end are the same, return empty path
        if start_grid_x == target_grid_x and start_grid_y == target_grid_y:
            return []
        
        # Use A* to find a path
        return AStar.find_path(
            game.grid,
            (start_grid_x, start_grid_y),
            (target_grid_x, target_grid_y)
        )
    
    @staticmethod
    def find_path_to_nearest_enemy(game: 'TowerTacticsGame', 
                                 unit_x: float, 
                                 unit_y: float,
                                 team: 'Team') -> Optional[List[Tuple[int, int]]]:
        """
        Find a path from (unit_x, unit_y) to the nearest enemy unit or building.
        Returns a list of (x, y) grid coordinates representing the path, or None if no path exists.
        """
        # Convert positions to grid coordinates
        grid_x = int(unit_x)
        grid_y = int(unit_y)
        
        # Find all enemy units and buildings
        enemy_positions = []
        
        # Check enemy units
        for unit in game.units:
            if unit.team != team and unit.health > 0:
                enemy_positions.append((int(unit.grid_x), int(unit.grid_y)))
        
        # Check enemy buildings
        for building in game.buildings:
            if building.team != team and building.health > 0:
                # Add the center of the building as a target
                enemy_positions.append((building.grid_x + building.width // 2, 
                                       building.grid_y + building.height // 2))
        
        if not enemy_positions:
            return None
        
        # Find the closest enemy using A*
        closest_path = None
        min_distance = float('inf')
        
        for enemy_x, enemy_y in enemy_positions:
            path = AStar.find_path(game.grid, (grid_x, grid_y), (enemy_x, enemy_y))
            if path and len(path) < min_distance:
                min_distance = len(path)
                closest_path = path
        
        return closest_path
