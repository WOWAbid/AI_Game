# Tower Tactics - Gameplay Guide

## 🎮 Game Overview

Tower Tactics is a real-time strategy game inspired by Tower War. You control the GREEN team and must defeat the RED AI by conquering their palace.

## 🏰 Buildings

### Palace (Main Base)
- **Troops Required to Conquer**: 7
- **Production Rate**: 1 troop/second
- **Max Troops**: 50
- **Special**: If conquered, the team loses!

### Tent (Resource Building)
- **Troops Required to Conquer**: 2
- **Production Rate**: 0.5 troops/second
- **Max Troops**: 30
- **Purpose**: Increases troop production

### Archer Tower
- **Troops Required to Conquer**: 5
- **Max Troops**: 20
- **Special**: Defends against enemy troops (not implemented yet)

### Cannon Tower
- **Troops Required to Conquer**: 5
- **Max Troops**: 20
- **Special**: Can destroy buildings (not implemented yet)

## 🎯 How to Play

### Connecting Buildings
1. **Click on one of YOUR buildings** (green team) to select it
2. **Click on another building** to create a connection
3. **Troops will continuously flow** along the connection line
4. **Connections are persistent** - troops keep flowing as long as the connection exists
5. **One troop spawns every 0.3 seconds** from the source building (if it has 2+ troops)

### Sending Troops
- When you connect two buildings, troops automatically move along the path
- Troops are animated sprites that walk along the connection line
- If troops meet enemy troops, they will **fight** with combat animations

### Conquering Buildings
- When your troops reach an enemy building, they attack it
- Each troop reduces the building's troop count by 1
- When a building's troop count reaches 0, it's **conquered**
- The building changes to your team's color (green)

### Combat
- When troops from opposite teams meet on a path, they **fight**
- Combat is animated - troops stop and attack each other
- The surviving troops continue to their destination

## 🎮 Controls

- **Left Click**: Select building / Create connection
- **R**: Restart game
- **ESC**: Quit game

## 🏆 Victory Conditions

- **You Win**: Conquer the enemy's palace (red)
- **You Lose**: Enemy conquers your palace (green)

## 💡 Strategy Tips

1. **Protect Your Palace**: Always keep troops in your palace
2. **Connect Buildings**: Create connections to move troops efficiently
3. **Expand Territory**: Conquer neutral or enemy buildings
4. **Time Your Attacks**: Send troops when enemy buildings are weak
5. **Use Multiple Paths**: Create several connections for coordinated attacks

## 🔧 Technical Features

### Implemented
- ✅ Connection-based troop movement
- ✅ Animated sprite troops (using provided sprite sheets)
- ✅ Combat animations when troops meet
- ✅ Building conquest mechanics
- ✅ Troop production system
- ✅ Simple AI opponent
- ✅ Path-based movement along connections

### To Be Implemented
- ⏳ Archer Tower attacking troops
- ⏳ Cannon Tower destroying buildings
- ⏳ Tent production bonus when connected to palace
- ⏳ Advanced AI with A* pathfinding
- ⏳ Adversarial AI decision making
- ⏳ Sound effects and music
- ⏳ Better visual effects

## 🎨 Visual Elements

- **Green Circle**: Player buildings
- **Red Circle**: Enemy buildings
- **Green Line**: Player connections
- **Red Line**: Enemy connections
- **Animated Sprites**: Troops moving along paths
- **Health Bars**: Show building and troop health
- **Troop Counters**: Show number of troops in each building

## 🐛 Known Issues

1. Troops may overlap when fighting
2. AI is currently very simple (random attacks)
3. Tower special abilities not yet implemented
4. Connection pathfinding could be improved

## 📝 Next Steps

1. Implement tower special abilities
2. Add A* pathfinding for AI
3. Improve combat visuals
4. Add sound effects
5. Implement tent connection bonuses
6. Add more visual polish
