"""Non-mutating local import/replay of an exported synthetic result."""
import argparse
import json
from pathlib import Path

from .guardian import Refused
from .journal import Journal
from .observatory import simulate,_pairs


def replay(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(524289)
    if len(raw)>524288: raise Refused("Export exceeds import bound")
    prior=json.loads(raw.decode("utf-8"),object_pairs_hook=_pairs)
    if type(prior) is not dict: raise Refused("Expected an exported result")
    Journal._identity(prior)
    result=simulate(prior["receipt"]["configuration"])
    return {"classification":"local_synthetic_replay","authority":"none",
            "exact_result_match":result["receipt"]["result_sha256"]==prior["receipt"]["result_sha256"],
            "new_receipt":result["receipt"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("export",type=Path)
    args=p.parse_args()
    try: result=replay(args.export)
    except (OSError,KeyError,ValueError,TypeError,RecursionError):
        p.exit(2,"Refused: invalid or corrupted synthetic export.\n")
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=="__main__": main()
