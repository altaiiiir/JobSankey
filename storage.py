import json
import os


def _replace(path, write):
    # Write then swap, so an interrupted save cannot truncate the file
    temp_path = f"{path}.tmp"
    write(temp_path)
    os.replace(temp_path, path)


def write_csv(df, path):
    _replace(path, lambda temp_path: df.to_csv(temp_path, index=False))


def write_json(data, path):
    def write(temp_path):
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)

    _replace(path, write)
