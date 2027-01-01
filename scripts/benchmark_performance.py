#!/usr/bin/env python3
"""
TiaCAD Performance Benchmark

Measures how long some of the models in examples/language/ take to load and build.
"""

import time
from pathlib import Path
from typing import Dict, List, Tuple
from tiacad_core.loader import load_model


def benchmark_file(filepath: Path, iterations: int = 3) -> Dict[str, float]:
    """
    Benchmark parsing and building a model file.

    Args:
        filepath: Path to the model
        iterations: Number of iterations to average

    Returns:
        Dict with timing results (in milliseconds)
    """
    parse_times = []
    total_times = []

    for _ in range(iterations):
        # Measure total time
        start_total = time.perf_counter()

        # Measure parse time
        start_parse = time.perf_counter()
        try:
            load_model(filepath)
            parse_time = (time.perf_counter() - start_parse) * 1000
            parse_times.append(parse_time)

            total_time = (time.perf_counter() - start_total) * 1000
            total_times.append(total_time)
        except Exception as e:
            print(f"  Error parsing {filepath.name}: {e}")
            return None

    return {
        "parse_avg": sum(parse_times) / len(parse_times),
        "parse_min": min(parse_times),
        "parse_max": max(parse_times),
        "total_avg": sum(total_times) / len(total_times),
        "total_min": min(total_times),
        "total_max": max(total_times),
    }


def run_benchmarks(examples_dir: Path = Path("examples/language")) -> List[Tuple[str, Dict]]:
    """
    Run benchmarks on all example files.

    Args:
        examples_dir: Directory containing the models

    Returns:
        List of (filename, results) tuples
    """
    results = []

    # Categories of examples to benchmark
    categories = {
        "Joining and placing": ["pcb_assembly.tiacad", "guitar_hanger.tiacad"],
        "Patterns": ["bolt_circle_plate.tiacad", "fan_guard.tiacad"],
        "Rounding": ["pipe_flange.tiacad", "window_box.tiacad"],
        "Profiles": ["bent_pipe.tiacad", "square_to_round.tiacad", "duck_call.tiacad", "bud_vase.tiacad"],
    }

    print("=" * 80)
    print("TiaCAD Performance Benchmark")
    print("=" * 80)
    print()

    for category, files in categories.items():
        print(f"\n{category}")
        print("-" * 80)

        for filename in files:
            filepath = examples_dir / filename
            if not filepath.exists():
                print(f"  ⚠️  {filename:40s} [MISSING]")
                continue

            print(f"  {filename:40s} ", end="", flush=True)
            result = benchmark_file(filepath, iterations=3)

            if result:
                results.append((filename, result))
                print(f"Parse: {result['parse_avg']:6.2f}ms  Total: {result['total_avg']:6.2f}ms")
            else:
                print("[FAILED]")

    return results


def print_summary(results: List[Tuple[str, Dict]]):
    """Print benchmark summary statistics."""
    if not results:
        print("\nNo results to summarize")
        return

    print("\n" + "=" * 80)
    print("Summary Statistics")
    print("=" * 80)

    parse_times = [r['parse_avg'] for _, r in results]
    total_times = [r['total_avg'] for _, r in results]

    print(f"\nTotal files benchmarked: {len(results)}")
    print("\nParse times:")
    print(f"  Average: {sum(parse_times) / len(parse_times):.2f}ms")
    print(f"  Min:     {min(parse_times):.2f}ms")
    print(f"  Max:     {max(parse_times):.2f}ms")

    print("\nTotal times:")
    print(f"  Average: {sum(total_times) / len(total_times):.2f}ms")
    print(f"  Min:     {min(total_times):.2f}ms")
    print(f"  Max:     {max(total_times):.2f}ms")

    # Find slowest files
    print("\nSlowest 5 files (parse time):")
    sorted_results = sorted(results, key=lambda x: x[1]['parse_avg'], reverse=True)
    for filename, result in sorted_results[:5]:
        print(f"  {filename:40s} {result['parse_avg']:6.2f}ms")

    print()


def main():
    """Run performance benchmarks."""
    try:
        results = run_benchmarks()
        print_summary(results)

        print("=" * 80)
        print("✓ Performance benchmark complete")
        print("=" * 80)

    except KeyboardInterrupt:
        print("\n\nBenchmark interrupted by user")
    except Exception as e:
        print(f"\n\nError running benchmarks: {e}")
        raise


if __name__ == "__main__":
    main()
