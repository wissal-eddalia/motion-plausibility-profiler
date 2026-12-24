import subprocess
import sys
import venv
from pathlib import Path

ENV_DIR = Path(".venv")
REQUIREMENTS = Path("requirements.txt")

# pip package name -> import name (they differ for some libraries)
IMPORT_NAMES = {
    "scikit-learn": "sklearn",
    "pyinaturalist": "pyinaturalist",
    "jupyter": "jupyter",
}


def venv_python() -> Path:
    if sys.platform == "win32":
        return ENV_DIR / "Scripts" / "python.exe"
    return ENV_DIR / "bin" / "python"


def create_env():
    if ENV_DIR.exists():
        print(f"[ok] Environment already exists: {ENV_DIR}")
    else:
        print(f"[..] Creating environment in {ENV_DIR} ...")
        venv.create(ENV_DIR, with_pip=True)
        print("[ok] Environment created")


def read_requirements():
    lines = REQUIREMENTS.read_text().splitlines()
    return [l.strip() for l in lines if l.strip() and not l.startswith("#")]


def is_installed(package: str) -> bool:
    module = IMPORT_NAMES.get(package, package.replace("-", "_"))
    result = subprocess.run(
        [str(venv_python()), "-c",
         f"import importlib.util, sys; "
         f"sys.exit(0 if importlib.util.find_spec('{module}') else 1)"],
        capture_output=True,
    )
    return result.returncode == 0


def install(package: str):
    print(f"[..] Installing {package} ...")
    subprocess.check_call([str(venv_python()), "-m", "pip", "install", package])


def main():
    if not REQUIREMENTS.exists():
        sys.exit("requirements.txt not found")

    create_env()
    subprocess.check_call(
        [str(venv_python()), "-m", "pip", "install", "--upgrade", "pip"],
        stdout=subprocess.DEVNULL,
    )

    for package in read_requirements():
        if is_installed(package):
            print(f"[ok] {package} already installed")
        else:
            install(package)

    print("\nDone. Activate the environment with:")
    if sys.platform == "win32":
        print("  .venv\\Scripts\\activate")
    else:
        print("  source .venv/bin/activate")


if __name__ == "__main__":
    main()
