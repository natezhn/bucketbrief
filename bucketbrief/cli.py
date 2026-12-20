import json
import sys

from .core import compare


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read(8193))
        if type(payload) is not dict or "now" in payload:
            raise ValueError()
        print(json.dumps(compare(**payload), separators=(",", ":")))
    except (ValueError, TypeError, RecursionError):
        sys.exit("Invalid input. Supply one JSON object with workload and date fields.")


if __name__ == "__main__":
    main()
