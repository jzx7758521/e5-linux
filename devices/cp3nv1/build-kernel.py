#!/usr/bin/env python3
"""Build the experimental CP3NV1 (Coolpad 大观3 / agn2262SG) Image and module cohort."""
from pathlib import Path
import runpy

if __name__ == '__main__':
    here = Path(__file__).resolve().parent
    runpy.run_path(str(here.parent / 'yuanhang41s/build-kernel.py'))['main'](
        profile='cp3nv1', here=here)
