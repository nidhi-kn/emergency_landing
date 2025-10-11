"""
Build precomputed runway summaries for a list of major countries.
Usage:
  python scripts/build_major_summaries.py
Optionally pass ISO country codes to override default list:
  python scripts/build_major_summaries.py US GB DE FR CA AU AE SG JP IN
"""
import sys
import subprocess

DEFAULT = [
    "US","GB","DE","FR","CA","AU","AE","SG","JP","IN","BR","ZA","CN","ES","IT"
]

countries = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT

for cc in countries:
    print(f"=== Building summary for {cc} ===")
    res = subprocess.run([sys.executable, "scripts/build_runways_summary.py", cc])
    if res.returncode != 0:
        print(f"Failed to build {cc}")
