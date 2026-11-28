"""subwatch entry point. it only hands off to the CLI."""
"""Entry point. Delegates immediately to the User layer."""

from user.cli import main

if __name__ == "__main__":
    main()
