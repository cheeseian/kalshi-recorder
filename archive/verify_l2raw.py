"""Check one downloaded l2-raw artifact zip against the manifest (size and sha256 of every file of the run)."""
import csv, hashlib, os, sys, zipfile

run, zpath, manifest = sys.argv[1:4]
want = {r["file"]: r for r in csv.DictReader(open(manifest), delimiter="\t") if r["run_id"] == run}
with zipfile.ZipFile(zpath) as z:
    got = {os.path.basename(i.filename): i for i in z.infolist() if not i.is_dir()}
    missing = sorted(set(want) - set(got))
    if missing:
        sys.exit(f"{run}: missing {missing}")
    for name, row in sorted(want.items()):
        info = got[name]
        if info.file_size != int(row["bytes"]):
            sys.exit(f"{run}: {name} size {info.file_size} != {row['bytes']}")
        h = hashlib.sha256()
        with z.open(info) as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != row["sha256"]:
            sys.exit(f"{run}: {name} sha256 mismatch")
print(f"{run}: {len(want)} files match the manifest")
