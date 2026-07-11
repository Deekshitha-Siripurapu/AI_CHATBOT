import os

files_to_remove = [
    "Dockerfile",
    "docker-compose.yml",
    "static/script.js",
    "static/style.css",
    "templates/base.html"
]

print("Starting cleanup of unwanted Docker and legacy files...")
for file in files_to_remove:
    if os.path.exists(file):
        try:
            os.remove(file)
            print(f"Successfully removed: {file}")
        except Exception as e:
            print(f"Error removing {file}: {e}")
    else:
        print(f"File not found/already removed: {file}")
print("Cleanup complete.")
