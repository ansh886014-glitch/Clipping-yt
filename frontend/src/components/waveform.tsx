"use client";

type WaveformProps = {
  bars?: number;
  compact?: boolean;
};

export function Waveform({ bars = 120, compact = false }: WaveformProps) {
  return (
    <div className={compact ? "flex h-16 items-end gap-1" : "flex h-28 items-end gap-1"}>
      {Array.from({ length: bars }, (_, index) => {
        const height = 18 + Math.abs(Math.sin(index * 0.22)) * 66 + ((index * 19) % 24);
        const color =
          index % 31 < 8
            ? "#FF3D86"
            : index % 43 < 14
              ? "#7C3AED"
              : index > bars * 0.58 && index < bars * 0.72
                ? "#FBBF24"
                : "#00E5FF";

        // Stabilize SSR/client output by rounding before string interpolation.
        const maxHeight = compact ? 58 : 104;
        const pctHeight = Math.min(height, maxHeight);
        const stablePct = Number(pctHeight.toFixed(4));

        return (
          <span
            key={index}
            className="min-w-[2px] flex-1 rounded-t-full opacity-90"
            style={{ height: `${stablePct}%`, background: color, boxShadow: `0 0 18px ${color}55` }}
          />
        );
      })}
    </div>
  );
}
