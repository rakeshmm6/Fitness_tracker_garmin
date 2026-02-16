/**
 * MetricCard
 * ==========
 * Compact card for displaying a single health metric (steps, sleep, HR, etc.)
 */

import React from 'react';
import { StyleSheet, Text, View } from 'react-native';

interface MetricCardProps {
  icon: string;
  title: string;
  value: string;
  subtitle?: string;
  color?: string;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  icon,
  title,
  value,
  subtitle,
  color = '#374151',
}) => {
  return (
    <View style={styles.card}>
      <Text style={styles.icon}>{icon}</Text>
      <Text style={styles.title}>{title}</Text>
      <Text style={[styles.value, { color }]}>{value}</Text>
      {subtitle && <Text style={styles.subtitle}>{subtitle}</Text>}
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    flex: 1,
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    padding: 16,
    marginHorizontal: 4,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.04,
    shadowRadius: 4,
    elevation: 2,
    alignItems: 'center',
  },
  icon: {
    fontSize: 24,
    marginBottom: 6,
  },
  title: {
    fontSize: 12,
    color: '#9CA3AF',
    fontWeight: '500',
  },
  value: {
    fontSize: 20,
    fontWeight: '700',
    marginTop: 4,
  },
  subtitle: {
    fontSize: 11,
    color: '#9CA3AF',
    marginTop: 2,
  },
});
