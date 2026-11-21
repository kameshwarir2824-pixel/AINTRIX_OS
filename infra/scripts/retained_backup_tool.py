"""Non-destructive retained backup CLI. Keep all manifests and archives outside Git."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "aintrix_os"))
from aintrix_os.backup_retention import preserve, seal, verify

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("action", choices=["seal", "verify", "preserve"])
parser.add_argument("source", type=Path)
parser.add_argument("destination", nargs="?", type=Path)
args = parser.parse_args()
if args.action == "preserve":
    if args.destination is None:
        parser.error("preserve requires a NEW destination directory")
    result = preserve(args.source, args.destination)
elif args.action == "seal":
    result = seal(args.source)
else:
    result = verify(args.source)
print(f"PASS {args.action}: {len(result['files'])} files; {sum(row['bytes'] for row in result['files'])} bytes; retain-all; no deletion")
