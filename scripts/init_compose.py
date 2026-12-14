"""Generate local-only Compose secrets without reading or overwriting other files."""
from pathlib import Path
from secrets import token_hex


def main():
    path = Path(__file__).resolve().parents[1] / ".env.compose"
    try:
        with path.open("x", encoding="ascii", newline="\n") as output:
            output.write(f"SC_DB_PASSWORD={token_hex(32)}\n")
            output.write(f"SC_SECRET_KEY={token_hex(48)}\n")
            output.write("SC_DB_NAME=smartcommerce_local\nSC_WEB_PORT=8080\n")
    except FileExistsError:
        raise SystemExit("Existing .env.compose left unchanged") from None
    print("Created .env.compose for local use only")


if __name__ == "__main__":
    main()
