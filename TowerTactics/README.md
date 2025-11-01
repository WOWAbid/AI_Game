# Tower Tactics

A real-time strategy game where you command an army to defeat your opponent by capturing their buildings and destroying their base.

## Features

- Two teams: Player (Green) vs AI (Red)
- Multiple building types with unique abilities
- Resource management and unit production
- Pathfinding and tactical AI
- Simple controls and intuitive gameplay

## Requirements

- Python 3.7+
- Pygame 2.5.2
- NumPy 1.26.0

## Installation

1. Clone this repository
2. Install the required packages:
   ```
   pip install -r requirements.txt
   ```

## How to Play

### Controls

- **Left Click**: Select units or attack
- **Right Click**: Move selected units to a location
- **1**: Spawn a new player unit (Cost: 50 resources)
- **2**: Spawn a new AI unit (Cost: 50 resources)
- **P**: Pause/Resume the game
- **R**: Restart the game
- **ESC**: Quit the game

### Gameplay

1. **Buildings**:
   - **Palace**: Your main building that produces units. If destroyed, you lose the game.
   - **Tent**: Increases your resource generation when connected to your palace.
   - **Archer Tower**: Defensive structure that attacks enemy units from a distance.
   - **Cannon Tower**: Powerful defensive structure that can attack both units and buildings.

2. **Units**:
   - **Yenissary**: Basic combat unit that can attack enemies and capture buildings.

3. **Victory**:
   - Destroy the enemy's Palace to win the game.

## Running the Game

```
python main.py
```

## Project Structure

- `main.py`: Entry point of the game
- `game.py`: Main game class and game loop
- `buildings.py`: Building classes and logic
- `units.py`: Unit classes and combat logic
- `pathfinding.py`: A* pathfinding implementation
- `ai.py`: AI controller for the enemy team

## Assets

All game assets (images, sounds) should be placed in the `assets/` directory.
