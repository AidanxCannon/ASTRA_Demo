"""CLI interface for ASTRA."""

from __future__ import annotations

import sys

from core.controller import handle_goal

LOGO = r"""
   /\        _____ ____ _____ ____        _            
  /  \  /\  |_   _/ ___|_   _|  _ \  ___ | |_ ___ _ __ 
 / /\ \/  \   | || |     | | | | | |/ _ \| __/ _ \ '__|
/ ____ \/\ \  | || |___  | | | |_| | (_) | ||  __/ |   
/_/    \_\ \/ |_| \____| |_| |____/ \___/ \__\___|_|   
"""


def main() -> None:
    print(LOGO)
    print("ASTRA Terminal — type a goal or command. Ctrl+C to exit.\n")
    try:
        while True:
            goal = input("\033[96mASTRA>\033[0m ").strip()
            if not goal:
                continue
            print("\033[95m[Planning]\033[0m")
            handle_goal(goal)
            print("\033[92m[Done]\033[0m\n")
    except KeyboardInterrupt:
        print("\n🔚 Exiting ASTRA Terminal.")
        sys.exit(0)


if __name__ == "__main__":
    main()
