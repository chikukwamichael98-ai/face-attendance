"""Test that embeddings path resolution works correctly."""

import sys
import os

# Add face-attendance directory to path
face_attendance_dir = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, face_attendance_dir)

def resolve_embeddings_path(embeddings_arg):
    """Resolve embeddings path to work from any working directory."""
    # If absolute path, use as-is
    if os.path.isabs(embeddings_arg):
        return embeddings_arg
    
    # Try relative to current working directory
    if os.path.exists(embeddings_arg):
        return embeddings_arg
    
    # Try relative to project root (parent of face-attendance)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path_from_root = os.path.join(project_root, embeddings_arg)
    if os.path.exists(path_from_root):
        return path_from_root
    
    # Try with face-attendance prefix stripped
    if embeddings_arg.startswith('face-attendance/'):
        path_without_prefix = embeddings_arg[len('face-attendance/'):]
        path_from_fa = os.path.join(face_attendance_dir, path_without_prefix)
        if os.path.exists(path_from_fa):
            return path_from_fa
    
    # Return original - will fail with informative error if missing
    return embeddings_arg


print("="*70)
print("EMBEDDINGS PATH RESOLUTION TEST")
print("="*70)

current_dir = os.getcwd()
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

print(f"\nCurrent working directory: {current_dir}")
print(f"Script directory: {script_dir}")
print(f"Project root: {project_root}")
print(f"Face-attendance dir: {face_attendance_dir}")

# Test different path inputs
test_paths = [
    'runs/facenet/embeddings.json',
    'face-attendance/runs/facenet/embeddings.json',
    os.path.join(project_root, 'face-attendance/runs/facenet/embeddings.json'),
]

print("\n--- Path Resolution Results ---\n")
for test_path in test_paths:
    resolved = resolve_embeddings_path(test_path)
    exists = os.path.exists(resolved)
    print(f"Input:    {test_path}")
    print(f"Resolved: {resolved}")
    print(f"Exists:   {exists}")
    print()

print("="*70)
