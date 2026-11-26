"""CLI executable to run PathGraph Recommendation Quality Benchmarks."""

import argparse
import logging
import sys
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from pathgraph_ai.benchmarks.runner import BenchmarkRunner
from pathgraph_ai.recommenders.path_engine import OrderingStrategy


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("serving", "legacy_experiment"), default="serving")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--strategy", type=OrderingStrategy, choices=list(OrderingStrategy))
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    print("=" * 76)
    print("  PATHGRAPH AI - RECOMMENDATION QUALITY BENCHMARKS")
    print("=" * 76)
    runner = BenchmarkRunner(mode=args.mode, strategy=args.strategy, output_dir=args.output_dir)
    report = runner.run_all()

    print("\nBenchmark Evaluation Completed Successfully!")
    print(f" * Personas Evaluated: {len(report.personas_evaluated)}")
    print(f" * Mean Precision@5:   {report.mean_precision_at_5:.4f}")
    print(f" * Mean Missing-essential Recall@5: {report.mean_recall_at_5:.4f}")
    print(f" * Mean Relevant-skill Recall@5:    {report.mean_relevant_recall_at_5:.4f}")
    print(f" * Mean NDCG@5:        {report.mean_ndcg_at_5:.4f}")
    print(f" * Mean MAP:           {report.mean_map:.4f}")
    print(f" * Active graph violations / checked edges: "
          f"{report.graph_prerequisite_violations_count}/{report.graph_prerequisites_checked_count}")
    print(f" * Mean Bloat Ratio:   {report.mean_curriculum_bloat_ratio:.2f}x")
    print(f" * Negative Leakage:   {report.mean_leakage_rate*100:.1f}%")
    print(f"\nReports written to:")
    print(f" - JSON:     {runner.output_dir / 'recommendation_quality_report.json'}")
    print(f" - Markdown: {runner.output_dir / 'recommendation_quality_report.md'}")
    print("=" * 76)
    return 0


if __name__ == "__main__":
    sys.exit(main())
