import os


def write_csv(df, path):
    # Write then swap, so an interrupted save cannot truncate the file
    temp_path = f"{path}.tmp"
    df.to_csv(temp_path, index=False)
    os.replace(temp_path, path)
