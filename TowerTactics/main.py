import pygame
import sys
import os
from game import TowerTacticsGame

def main():
    # Initialize pygame
    pygame.init()
    
    # Set up the game
    game = TowerTacticsGame()
    
    # Run the game
    game.run()
    
    # Clean up
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
