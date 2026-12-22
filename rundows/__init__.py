"""RunDows application package.

Single source of truth for the application version. All runtime modules live
under this package; ``main.py`` at the repository root remains the process
entry point and re-exports :data:`APP_VERSION` from here.
"""

APP_VERSION = "0.9.31"
