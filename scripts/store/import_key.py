"""Moves a key file from the NUC (ACCESS_KEY_ID= / SECRET_ACCESS_KEY=, Windows line ends allowed) into this
checkout's gitignored .env as FORGE_S3_[RO_]ACCESS_KEY_ID / ..._SECRET_ACCESS_KEY, then deletes the file.
Prints the key ID only, never the secret.

    python3 scripts/store/import_key.py [~/forge.env] [--readonly] [--keep]
    ... | python3 scripts/store/import_key.py - [--readonly]     # the key file's text on stdin (nothing written to disk but .env)
"""
import os, sys
args = [a for a in sys.argv[1:] if not a.startswith("--")]
src = os.path.expanduser(args[0] if args else "~/forge.env")
text = sys.stdin.read() if src == "-" else open(src, encoding="utf-8").read()
prefix = "FORGE_S3_RO_" if "--readonly" in sys.argv else "FORGE_S3_"
vals = {}
for line in text.splitlines():
    line = line.strip().replace("\r", "")
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        vals[k.strip().removeprefix("export ").strip()] = v.strip().strip("'\"")
kid, secret = vals.get("ACCESS_KEY_ID"), vals.get("SECRET_ACCESS_KEY")
if not kid or not secret:
    raise SystemExit("the file has no ACCESS_KEY_ID= and SECRET_ACCESS_KEY= lines")
env = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")
lines = [l for l in (open(env, encoding="utf-8").read().splitlines() if os.path.exists(env) else [])
         if not l.split("=", 1)[0].strip().removeprefix("export ").strip() in (prefix + "ACCESS_KEY_ID", prefix + "SECRET_ACCESS_KEY")]
if not any(l.startswith("FORGE_S3_ENDPOINT=") for l in lines):
    lines += ["FORGE_S3_ENDPOINT=http://nuc:3900", "FORGE_S3_REGION=garage"]
lines += [f"{prefix}ACCESS_KEY_ID={kid}", f"{prefix}SECRET_ACCESS_KEY={secret}"]
with open(env, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
os.chmod(env, 0o600)
if src != "-" and "--keep" not in sys.argv:
    os.remove(src)
print(f"imported key {kid} into .env as {prefix}*" + ("" if src == "-" or "--keep" in sys.argv else f"; deleted {src}"))
