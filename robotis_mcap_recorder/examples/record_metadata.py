#!/usr/bin/env python3
"""
Generate MCAP metadata file documenting recording session.

Useful for organizing and searching recordings later.
"""

import json
import os
from pathlib import Path
from datetime import datetime


def create_metadata(mcap_file: str, metadata: dict = None) -> str:
    """Create JSON metadata file for MCAP recording."""
    
    mcap_path = Path(mcap_file)
    metadata_file = mcap_path.parent / f"{mcap_path.stem}_metadata.json"
    
    if metadata is None:
        metadata = {}
    
    # Default metadata
    file_metadata = {
        'timestamp': datetime.now().isoformat(),
        'mcap_file': str(mcap_path),
        'file_size_bytes': mcap_path.stat().st_size if mcap_path.exists() else 0,
        'file_created': datetime.fromtimestamp(mcap_path.stat().st_ctime).isoformat() if mcap_path.exists() else None,
        'task_name': metadata.get('task_name', 'unnamed'),
        'operator': metadata.get('operator', 'unknown'),
        'robot_model': metadata.get('robot_model', 'unknown'),
        'duration_seconds': metadata.get('duration_seconds', None),
        'notes': metadata.get('notes', ''),
        'tags': metadata.get('tags', []),
    }
    
    # Write metadata file
    with open(metadata_file, 'w') as f:
        json.dump(file_metadata, f, indent=2)
    
    return str(metadata_file)


def load_metadata(mcap_file: str) -> dict:
    """Load metadata for a recording."""
    mcap_path = Path(mcap_file)
    metadata_file = mcap_path.parent / f"{mcap_path.stem}_metadata.json"
    
    if metadata_file.exists():
        with open(metadata_file, 'r') as f:
            return json.load(f)
    
    return {}


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python3 record_metadata.py <mcap_file> [task_name] [operator]")
        sys.exit(1)
    
    mcap_file = sys.argv[1]
    task_name = sys.argv[2] if len(sys.argv) > 2 else 'unnamed'
    operator = sys.argv[3] if len(sys.argv) > 3 else 'unknown'
    
    metadata = {
        'task_name': task_name,
        'operator': operator,
        'robot_model': 'sh5',
    }
    
    metadata_file = create_metadata(mcap_file, metadata)
    print(f"Metadata created: {metadata_file}")
