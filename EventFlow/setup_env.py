"""Create local secrets without overwriting existing configuration."""
from pathlib import Path
from secrets import token_hex

if __name__ == "__main__":
    target = Path(__file__).with_name(".env")
    if not target.exists():
        with target.open("x", encoding="utf-8") as out:
            print("DB_PASSWORD=" + token_hex(24), file=out)
            print("JWT_SECRET=" + token_hex(32), file=out)
        print("Created local .env")
    else:
        print("Keeping existing .env")
