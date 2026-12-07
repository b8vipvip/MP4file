#!/usr/bin/env python3
"""Generate a short, original lunar ambience bed using only Python's standard library."""
import argparse
import math
import random
import struct
import wave
from pathlib import Path


def synthesize(path: Path, duration: float = 5.0, sample_rate: int = 48000) -> None:
    rng = random.Random(20261207)
    frame_count = int(duration * sample_rate)
    noise_state = 0.0
    path.parent.mkdir(parents=True, exist_ok=True)

    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)

        for index in range(frame_count):
            t = index / sample_rate
            fade_in = min(1.0, t / 0.42)
            fade_out = min(1.0, max(0.0, (duration - t) / 0.58))
            envelope = max(0.0, min(fade_in, fade_out))
            slow_breath = 0.88 + 0.12 * math.sin(2.0 * math.pi * 0.17 * t)

            drone = (
                0.060 * math.sin(2.0 * math.pi * 43.65 * t)
                + 0.034 * math.sin(2.0 * math.pi * 65.41 * t + 0.4)
                + 0.018 * math.sin(2.0 * math.pi * 87.31 * t + 1.1)
            )
            noise_state = noise_state * 0.992 + rng.uniform(-1.0, 1.0) * 0.008
            airy = 0.11 * noise_state
            shimmer = 0.006 * math.sin(2.0 * math.pi * 220.0 * t) * math.sin(2.0 * math.pi * 0.31 * t)
            mono = (drone + airy + shimmer) * envelope * slow_breath

            left = max(-0.92, min(0.92, mono * 0.98))
            right = max(-0.92, min(0.92, mono * (1.02 + 0.015 * math.sin(2.0 * math.pi * 0.11 * t))))
            output.writeframesraw(struct.pack("<hh", int(left * 32767), int(right * 32767)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="output/moon_ambience.wav", help="WAV output path")
    parser.add_argument("--duration", type=float, default=5.0, help="Audio duration in seconds")
    parser.add_argument("--sample-rate", type=int, default=48000, help="Audio sample rate")
    args = parser.parse_args()
    if args.duration <= 0 or args.sample_rate < 8000:
        parser.error("duration must be positive and sample-rate must be at least 8000")
    target = Path(args.output)
    synthesize(target, args.duration, args.sample_rate)
    print("Generated original ambience: %s (%.3f seconds)" % (target, args.duration))


if __name__ == "__main__":
    main()
