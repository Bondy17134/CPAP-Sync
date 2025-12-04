"""
Purpose: Terminal color codes for prettier console output

  What it does:
  - Provides ANSI color codes for terminal text formatting
  - Makes console logs easier to read with colors

  Available colors:
  - HEADER - Purple/Magenta
  - OKBLUE - Blue
  - OKCYAN - Cyan
  - OKGREEN - Green (success messages)
  - WARNING - Yellow (warnings)
  - FAIL - Red (errors)
  - BOLD - Bold text
  - UNDERLINE - Underlined text
  - ENDC - Reset to default (always use after color)
"""

class TermColour:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'