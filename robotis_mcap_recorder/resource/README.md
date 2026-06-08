# robotis_mcap_recorder - Package Resource Directory

This directory contains resource files for the robotis_mcap_recorder package.

## Contents

Currently empty - add resources here as needed:

- Configuration files (YAML, JSON)
- Robot model definitions
- Parameter presets
- Launch file variations
- Test data
- Example recordings

## Example Structure

```
resource/
├── config/
│   ├── default.yaml
│   ├── performance.yaml
│   └── low_storage.yaml
├── models/
│   ├── sh5_config.json
│   └── sg2_config.json
├── launch_variations/
│   ├── docker.launch.py
│   └── simulation.launch.py
└── test_data/
    └── sample_recording.mcap
```

## Usage

To use resources in your package:

```python
import pkg_resources
config_path = pkg_resources.resource_filename('robotis_mcap_recorder', 'resource/config/default.yaml')
```

Or with importlib (Python 3.7+):

```python
from importlib import resources
config = resources.files('robotis_mcap_recorder').joinpath('resource/config/default.yaml')
```

---

Create resource files as needed for your specific use case.
