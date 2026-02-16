/**
 * ReadinessTrend
 * ==============
 * Simple 7-day line chart for readiness score history.
 * Uses react-native-svg for a lightweight custom chart.
 */

import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Svg, { Line, Circle as SvgCircle, Polyline, Rect, Text as SvgText } from 'react-native-svg';
import { ReadinessScore } from '../types';

interface ReadinessTrendProps {
  history: ReadinessScore[];
  average7d: number | null;
}

export const ReadinessTrend: React.FC<ReadinessTrendProps> = ({
  history,
  average7d,
}) => {
  if (history.length === 0) {
    return (
      <View style={styles.card}>
        <Text style={styles.title}>7-Day Trend</Text>
        <Text style={styles.empty}>Not enough data yet</Text>
      </View>
    );
  }

  // Sort chronologically
  const sorted = [...history].sort(
    (a, b) => new Date(a.date).getTime() - new Date(b.date).getTime(),
  );

  const width = 320;
  const height = 140;
  const padding = { top: 20, right: 20, bottom: 30, left: 35 };
  const chartW = width - padding.left - padding.right;
  const chartH = height - padding.top - padding.bottom;

  // Scale
  const minScore = Math.max(0, Math.min(...sorted.map((d) => d.score)) - 10);
  const maxScore = Math.min(100, Math.max(...sorted.map((d) => d.score)) + 10);
  const range = maxScore - minScore || 1;

  const points = sorted.map((d, i) => {
    const x = padding.left + (i / Math.max(sorted.length - 1, 1)) * chartW;
    const y = padding.top + (1 - (d.score - minScore) / range) * chartH;
    return { x, y, score: d.score, date: d.date, color: d.color };
  });

  const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(' ');

  // Day labels
  const dayLabels = sorted.map((d) => {
    const dt = new Date(d.date);
    return dt.toLocaleDateString('en-US', { weekday: 'short' }).slice(0, 3);
  });

  return (
    <View style={styles.card}>
      <View style={styles.header}>
        <Text style={styles.title}>7-Day Trend</Text>
        {average7d !== null && (
          <Text style={styles.average}>Avg: {Math.round(average7d)}</Text>
        )}
      </View>

      <Svg width={width} height={height}>
        {/* Grid lines */}
        {[25, 50, 75].map((pct) => {
          const val = minScore + (pct / 100) * range;
          const y = padding.top + (1 - pct / 100) * chartH;
          return (
            <React.Fragment key={pct}>
              <Line
                x1={padding.left}
                y1={y}
                x2={width - padding.right}
                y2={y}
                stroke="#F3F4F6"
                strokeWidth={1}
              />
              <SvgText
                x={padding.left - 8}
                y={y + 4}
                fontSize={10}
                fill="#9CA3AF"
                textAnchor="end"
              >
                {Math.round(val)}
              </SvgText>
            </React.Fragment>
          );
        })}

        {/* Line */}
        <Polyline
          points={polylinePoints}
          fill="none"
          stroke="#3B82F6"
          strokeWidth={2.5}
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {/* Dots */}
        {points.map((p, i) => (
          <SvgCircle
            key={i}
            cx={p.x}
            cy={p.y}
            r={4}
            fill={p.color}
            stroke="#FFFFFF"
            strokeWidth={2}
          />
        ))}

        {/* Day labels */}
        {points.map((p, i) => (
          <SvgText
            key={`label-${i}`}
            x={p.x}
            y={height - 8}
            fontSize={10}
            fill="#9CA3AF"
            textAnchor="middle"
          >
            {dayLabels[i]}
          </SvgText>
        ))}
      </Svg>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    padding: 20,
    marginHorizontal: 16,
    marginTop: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 3,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  title: {
    fontSize: 16,
    fontWeight: '600',
    color: '#374151',
  },
  average: {
    fontSize: 14,
    color: '#6B7280',
    fontWeight: '500',
  },
  empty: {
    fontSize: 14,
    color: '#9CA3AF',
    textAlign: 'center',
    paddingVertical: 24,
  },
});
