#!/usr/bin/env python3
"""MySQL Migration Manager - Silo Mode"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.app import MigrationApp

if __name__ == "__main__":
    app = MigrationApp()
    app.mainloop()