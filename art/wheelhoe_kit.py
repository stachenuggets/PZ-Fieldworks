"""Rebuild just the Wheel Hoe with the shared push tool exporter."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from push_kits import build

if __name__=='__main__':
    build('WheelHoe')
