#!/usr/bin/env python3
"""
Benchmark runner script

Usage:
    python run_benchmarks.py
    python run_benchmarks.py --quick  # Run quick benchmark
    python run_benchmarks.py --full   # Run full evaluation
"""

import asyncio
import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tests.evaluation.metrics import BenchmarkRunner, EvaluationMetrics


class MockSystem:
    """Mock system for testing"""

    def __init__(self):
        self.version = "2.0.0"
        self.client = None

    def parse_schedule(self, text: str):
        """Mock parse function"""
        # TODO: Implement actual parsing
        return []

    def resolve_conflicts(self, events):
        """Mock conflict resolution"""
        # TODO: Implement actual resolution
        return events


async def run_quick_benchmark():
    """Run quick benchmark (reduced sample size)"""
    print("🚀 Running QUICK benchmark...\n")

    runner = BenchmarkRunner()
    runner.config['num_latency_samples'] = 10
    runner.config['throughput_duration'] = 10

    system = MockSystem()
    metrics = await runner.run_full_evaluation(system)

    return metrics


async def run_full_benchmark():
    """Run full benchmark"""
    print("🚀 Running FULL benchmark...\n")

    runner = BenchmarkRunner()
    system = MockSystem()
    metrics = await runner.run_full_evaluation(system)

    return metrics


def main():
    parser = argparse.ArgumentParser(description="Run LifeAssistantAgent benchmarks")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run quick benchmark with reduced samples"
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Run full benchmark (default)"
    )

    args = parser.parse_args()

    if args.quick:
        metrics = asyncio.run(run_quick_benchmark())
    else:
        metrics = asyncio.run(run_full_benchmark())

    # Print final summary
    print("\n" + "="*60)
    print("🎉 BENCHMARK COMPLETE")
    print("="*60)
    print(f"\nVersion: {metrics.version}")
    print(f"Date: {metrics.test_date}")
    print(f"Sample Size: {metrics.sample_size}")
    print("\nResults saved to: tests/evaluation/reports/")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
