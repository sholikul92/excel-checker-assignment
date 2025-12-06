import os

def delete_files(file_paths):
  for path in file_paths:
    if os.path.exists(path):
      os.remove(path)