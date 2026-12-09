"""Export frozen outputs without model inference. Never overwrites an existing review."""
import argparse
from pathlib import Path
from bhasha_bridge.evaluation.review import export_review


def main():
    root=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',type=Path,default=root/'data/evaluation/stage2.v1.json')
    parser.add_argument('--results',type=Path,default=root/'docs/verification/STAGE2_PAIRED_2026-11-22.json')
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    for path in export_review(args.dataset,args.results,args.output_dir):print(path)


if __name__=='__main__':main()
