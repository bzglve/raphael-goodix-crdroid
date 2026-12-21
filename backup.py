"""Read the three Goodix calibration files from one USB-connected raphael."""
from hashlib import sha256
from pathlib import Path
import subprocess
import tarfile

FILES = ("BMatrix.so", "caliParamsInfo.so", "chartbase.so")


def adb(*args):
    return subprocess.check_output(["adb", "-d", *args], timeout=45)


def read(cmd):
    return adb("exec-out", "su -c 'cd /mnt/vendor/persist/goodix && " + cmd + "'")


def backup():
    if adb("shell", "getprop", "ro.product.device").strip() != b"raphael":
        raise RuntimeError("Expected raphael")
    names = " ".join(FILES)
    hashes = read("sha256sum " + names)
    data = read("tar -cf - " + names)
    if hashes != read("sha256sum " + names):
        raise RuntimeError("Files changed. Retry with the scanner idle.")
    folder = Path(__file__).resolve().parent / "private"
    folder.mkdir(mode=0o700, exist_ok=True)
    digest = sha256(data).hexdigest()
    path = folder / ("goodix-" + digest[:12] + ".tar")
    if not path.exists():
        with path.open("xb") as out:
            out.write(data)
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError("Archive mismatch")
    with tarfile.open(path) as archive:
        if sorted(archive.getnames()) != sorted(FILES):
            raise RuntimeError("Incomplete backup")
        for name in FILES:
            member = archive.getmember(name)
            if not member.isfile() or not member.size:
                raise RuntimeError("Missing or empty file: " + name)
            h = sha256(archive.extractfile(member).read()).hexdigest()
            if [h, name] not in [line.split() for line in hashes.decode().splitlines()]:
                raise RuntimeError("Checksum mismatch: " + name)
    print("Verified", digest, path)


if __name__ == "__main__":
    backup()
