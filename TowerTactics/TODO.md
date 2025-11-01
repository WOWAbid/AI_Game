# Tower Tactics - TODO List

## 🚨 Critical Features Still Missing

### 1. **Building Conquest Requirements** (From Memory)
- [ ] **Palace**: Requires exactly 7 troops to conquer (currently not enforced)
- [ ] **Tent**: Requires exactly 2 troops to conquer
- [ ] **Cannon/Archer Tower**: Requires exactly 5 troops to conquer
- [ ] Palace CANNOT be destroyed by Cannon Tower
- [ ] Buildings can be reconquered after being taken

### 2. **Tent Production Bonus**
- [ ] Tents should increase troop production when CONNECTED to palace
- [ ] Need to implement "connection path" detection
- [ ] Only connected tents provide bonus

### 3. **Archer Tower Special Ability**
- [ ] Archer towers should attack enemy troops passing nearby
- [ ] **IMPORTANT**: Troops inside tents are NOT attacked by archer towers
- [ ] Need to detect when troops are in range
- [ ] Implement projectile/attack system for towers

### 4. **Cannon Tower Special Ability**
- [ ] Cannon towers can DESTROY enemy buildings
- [ ] Takes 3 hits to destroy a tent
- [ ] Cannot destroy palaces
- [ ] Need to implement building targeting and destruction

### 5. **AI Improvements**
- [ ] Implement A* pathfinding for AI decision making
- [ ] Implement adversarial algorithms (Minimax, Alpha-Beta pruning)
- [ ] AI should evaluate best moves strategically
- [ ] AI should prioritize conquering strategic buildings
- [ ] AI should defend its own buildings

### 6. **Troop Movement & Combat**
- [ ] Troops should properly fight when meeting on paths
- [ ] Combat animations need to be more visible
- [ ] Troops should deal damage based on attack power
- [ ] Dead troops should be removed properly

### 7. **Connection System**
- [ ] Verify troops are moving correctly along paths
- [ ] Multiple troops should be able to travel on same path
- [ ] Troops should arrive at correct timing
- [ ] Connection lines should be more visible

### 8. **Building Production System**
- [ ] Verify troop production rates are correct
- [ ] Production should only happen for owned buildings
- [ ] Connected tents should boost production
- [ ] Max troop limits should be enforced

### 9. **Visual Improvements**
- [ ] Better sprite rendering (currently might be cut off)
- [ ] Add particle effects for combat
- [ ] Add visual feedback for building conquest
- [ ] Show connection paths more clearly
- [ ] Add health bars for troops
- [ ] Show conquest progress on buildings

### 10. **Sound Effects**
- [ ] Attack sounds
- [ ] Building conquest sounds
- [ ] Troop movement sounds
- [ ] Background music
- [ ] Victory/defeat sounds

### 11. **UI Improvements**
- [ ] Show troop counts more clearly
- [ ] Display building information on hover
- [ ] Show connection strength/troop flow
- [ ] Better turn indicator
- [ ] Show available actions

### 12. **Game Balance**
- [ ] Adjust troop production rates
- [ ] Balance building health values
- [ ] Tune combat damage values
- [ ] Test and adjust conquest requirements

## 📋 Implementation Priority

### Phase 1 (Critical Gameplay)
1. Fix conquest requirements (7 for palace, 2 for tent, 5 for towers)
2. Implement proper troop combat on paths
3. Fix AI turn-based logic
4. Ensure troops conquer buildings correctly

### Phase 2 (Special Abilities)
1. Archer Tower attacks troops
2. Cannon Tower destroys buildings
3. Tent production bonus when connected
4. Troops safe in tents from archer towers

### Phase 3 (AI Intelligence)
1. Implement A* pathfinding
2. Add adversarial algorithms (Minimax)
3. Strategic decision making
4. Defensive behaviors

### Phase 4 (Polish)
1. Visual effects and animations
2. Sound effects
3. UI improvements
4. Game balance

## 🎯 Current Status

### ✅ Completed
- Basic game structure
- Turn-based gameplay
- Building placement (palaces + neutral buildings)
- Connection system
- Troop spawning and movement along paths
- Basic sprite loading (10 frames)
- Team colors (Red AI, Green Player)
- Top/Bottom layout

### ⚠️ Partially Working
- Troop combat (needs improvement)
- Building conquest (needs proper requirements)
- AI decision making (too simple)
- Sprite animations (might be cut off)

### ❌ Not Implemented
- Conquest requirements enforcement
- Tower special abilities
- Tent production bonus
- A* pathfinding for AI
- Adversarial algorithms
- Sound effects
- Advanced visual effects

## 📝 Notes

- The game is playable but missing critical features
- Focus on conquest requirements and combat first
- AI needs major improvements with A* and adversarial algorithms
- Tower abilities are essential for strategy
- Visual polish can come last

## 🔥 Next Steps

1. **Fix conquest requirements** - Make sure buildings require correct number of troops
2. **Improve combat** - Troops should fight properly when meeting
3. **Add tower abilities** - Archer and Cannon towers need their special powers
4. **Implement A* for AI** - AI needs smarter pathfinding
5. **Add adversarial AI** - Minimax or similar for strategic decisions

---

**Remember**: The game requirements specify A* pathfinding and adversarial algorithms are REQUIRED for the AI!
