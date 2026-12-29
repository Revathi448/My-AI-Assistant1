import json
from pathlib import Path

MEMORY_FILE = Path(__file__).parent / "memory.json"


def get_memories():
    if MEMORY_FILE.exists():
        try:
            with open(
                MEMORY_FILE,
                "r",
                encoding="utf-8"
            ) as file:
                data = json.load(file)

            return data if isinstance(data, list) else []

        except (json.JSONDecodeError, OSError):
            return []

    return []


def save_memory(information):
    memories = get_memories()

    memories.append(information)

    with open(
        MEMORY_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            memories,
            file,
            indent=4
        )
