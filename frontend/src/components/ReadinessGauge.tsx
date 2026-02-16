/**
 * ReadinessGauge
 * ==============
 * Large circular gauge showing the readiness score.
 * Uses react-native-svg for the animated ring.
 *
 * Props:
 *   score: 0–100
 *   label: "Excellent" | "Good" | "Fair" | "Low"
 *   color: hex color for the ring
 */

import React, { useEffect, useRef } from 'react';
import { Animated, StyleSheet, Text, View } from 'react-native';
import Svg, { Circle } from 'react-native-svg';

const AnimatedCircle = Animated.createAnimatedComponent(Circle);

interface ReadinessGaugeProps {
  score: number;
  label: string;
  color: string;
  size?: number;
}

export const ReadinessGauge: React.FC<ReadinessGaugeProps> = ({
  score,
  label,
  color,
  size = 220,
}) => {
  const animatedValue = useRef(new Animated.Value(0)).current;

  const strokeWidth = 14;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = size / 2;

  useEffect(() => {
    Animated.timing(animatedValue, {
      toValue: score / 100,
      duration: 1200,
      useNativeDriver: false,
    }).start();
  }, [score]);

  const strokeDashoffset = animatedValue.interpolate({
    inputRange: [0, 1],
    outputRange: [circumference, 0],
  });

  return (
    <View style={[styles.container, { width: size, height: size }]}>
      <Svg width={size} height={size}>
        {/* Background ring */}
        <Circle
          cx={center}
          cy={center}
          r={radius}
          stroke="#E5E7EB"
          strokeWidth={strokeWidth}
          fill="none"
        />
        {/* Score ring */}
        <AnimatedCircle
          cx={center}
          cy={center}
          r={radius}
          stroke={color}
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          strokeLinecap="round"
          rotation="-90"
          origin={`${center}, ${center}`}
        />
      </Svg>

      {/* Center text */}
      <View style={styles.centerText}>
        <Text style={[styles.score, { color }]}>{Math.round(score)}</Text>
        <Text style={styles.label}>{label}</Text>
        <Text style={styles.subtitle}>Readiness</Text>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  centerText: {
    position: 'absolute',
    alignItems: 'center',
  },
  score: {
    fontSize: 56,
    fontWeight: '700',
    lineHeight: 62,
  },
  label: {
    fontSize: 18,
    fontWeight: '600',
    color: '#374151',
    marginTop: 2,
  },
  subtitle: {
    fontSize: 13,
    color: '#9CA3AF',
    marginTop: 2,
  },
});
