import argparse
from .parser import run_file

def main():
    parser = argparse.ArgumentParser(
        prog="python -m ReiOS",
        description="Run a Python script with ReiOS colon-separated syntax."
    )
    parser.add_argument("script", help="Python script containing ReiOS syntax")
    parser.add_argument("args", nargs="*", help="Arguments passed to the script")
    ns = parser.parse_args()
    run_file(ns.script, ns.args)

if __name__ == "__main__":
    main()
