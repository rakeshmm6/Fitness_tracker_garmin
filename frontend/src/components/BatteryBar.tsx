/**
 * BatteryBar
 * ==========
 * Horizontal battery indicator showing current energy level.
 * Animates fill width and color based on charge level.
 */

import React, { useEffect, useRef } from 'react';
import { Animated, StyleSheet, Text, View } from 'react-native';

interface BatteryBarProps {
  level: number;       // 0–100
  label: string;
  recharge: number;
  drain: number;
}

function getBatteryColor(level: number): string {
  if (level >= 75) return '#22C55E';
  if (level >= 50) return '#3B82F6';
  if (level >= 25) return '#F59E0B';
  return '#EF4444';
}

export const BatteryBar: React.FC<BatteryBarProps> = ({
  level,
  label,
  recharge,
  drain,
}) => {
  const animatedWidth = useRef(new Animated.Value(0)).current;
  const color = getBatteryColor(level);

  useEffect(() => {
    Animated.timing(animatedWidth, {
      toValue: level,
      duration: 1000,
      useNativeDriver: false,
    }).start();
  }, [level]);

  const widthInterpolated = animatedWidth.interpolate({
    inputRange: [0, 100],
    outputRange: ['0%', '100%'],
  });

  return (
    <View style={styles.card}>
      <View style={styles.header}>
        <Text style={styles.title}>Body Battery</Text>
        <Text style={[styles.level, { color }]}>{Math.round(level)}%</Text>
      </View>

      {/* Battery bar */}
      <View style={styles.barBackground}>
        <Animated.View
          style={[
            styles.barFill,
            { width: widthInterpolated, backgroundColor: color },
          ]}
        />
      </View>

      {/* Label */}
      <Text style={[styles.label, { color }]}>{label}</Text>

      {/* Recharge / Drain */}
      <View style={styles.statsRow}>
        <View style={styles.statItem}>
          <Text style={styles.statIcon}>⚡</Text>
          <Text style={styles.statValue}>+{recharge.toFixed(1)}</Text>
          <Text style={styles.statLabel}>Recharged</Text>
        </View>
        <View style={styles.statDivider} />
        <View style={styles.statItem}>
          <Text style={styles.statIcon}>🔥</Text>
          <Text style={styles.statValue}>-{drain.toFixed(1)}</Text>
          <Text style={styles.statLabel}>Used</Text>
        </View>
      </View>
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
    marginBottom: 12,
  },
  title: {
    fontSize: 16,
    fontWeight: '600',
    color: '#374151',
  },
  level: {
    fontSize: 20,
    fontWeight: '700',
  },
  barBackground: {
    height: 12,
    backgroundColor: '#F3F4F6',
    borderRadius: 6,
    overflow: 'hidden',
  },
  barFill: {
    height: '100%',
    borderRadius: 6,
  },
  label: {
    fontSize: 14,
    fontWeight: '500',
    marginTop: 8,
  },
  statsRow: {
    flexDirection: 'row',
    marginTop: 16,
    alignItems: 'center',
  },
  statItem: {
    flex: 1,
    alignItems: 'center',
  },
  statDivider: {
    width: 1,
    height: 32,
    backgroundColor: '#E5E7EB',
  },
  statIcon: {
    fontSize: 16,
  },
  statValue: {
    fontSize: 16,
    fontWeight: '600',
    color: '#374151',
    marginTop: 4,
  },
  statLabel: {
    fontSize: 12,
    color: '#9CA3AF',
    marginTop: 2,
  },
});
