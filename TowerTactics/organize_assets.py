import os
import shutil

def organize_assets():
    """Organize game assets into appropriate directories"""
    # Create necessary directories
    os.makedirs('assets/buildings', exist_ok=True)
    os.makedirs('assets/units', exist_ok=True)
    os.makedirs('assets/ui', exist_ok=True)
    os.makedirs('assets/sounds', exist_ok=True)
    
    # Define file mappings (source -> destination)
    file_mappings = {
        # Buildings
        'topkapi_palace.png': 'assets/buildings/palace.png',
        'Tent.png': 'assets/buildings/tent.png',
        'Archer_Tower.png': 'assets/buildings/archer_tower.png',
        'BombTower_left.png': 'assets/buildings/cannon_tower.png',
        
        # Units
        'GreenYenissary.png': 'assets/units/green_yenissary.png',
        'RedYenissary.png': 'assets/units/red_yenissary.png',
        
        # Map - Using Map_01.png as the main map
        'Map_01.png': 'assets/ui/map.png',  # This will be the active map
    }
    
    # Move files to their appropriate locations
    for src, dst in file_mappings.items():
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.move(src, dst)
            print(f"Moved {src} -> {dst}")
    
    print("Asset organization complete!")

if __name__ == "__main__":
    organize_assets()
