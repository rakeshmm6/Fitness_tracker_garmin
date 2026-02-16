/**
 * HistoryScreen
 * =============
 * Shows readiness score history with selectable time range
 * and detailed day-by-day breakdown.
 */

import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { api } from '../services/api';
import { ReadinessScore } from '../types';

const TIME_RANGES = [
  { label: '7d', days: 7 },
  { label: '14d', days: 14 },
  { label: '30d', days: 30 },
];

export const HistoryScreen: React.FC = () => {
  const [selectedRange, setSelectedRange] = useState(7);
  const [history, setHistory] = useState<ReadinessScore[]>([]);
  const [average, setAverage] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchHistory();
  }, [selectedRange]);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const data = await api.getReadinessHistory(selectedRange);
      setHistory(data.days);
      setAverage(data.average_7d);
    } catch (err) {
      console.error('Failed to fetch history:', err);
    } finally {
      setLoading(false);
    }
  };

  const renderDay = ({ item }: { item: ReadinessScore }) => {
    const dayDate = new Date(item.date);
    const dayStr = dayDate.toLocaleDateString('en-US', {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
    });

    return (
      <View style={styles.dayCard}>
        <View style={styles.dayLeft}>
          <View style={[styles.scoreBadge, { backgroundColor: item.color + '20' }]}>
            <Text style={[styles.scoreBadgeText, { color: item.color }]}>
              {Math.round(item.score)}
            </Text>
          </View>
          <View>
            <Text style={styles.dayDate}>{dayStr}</Text>
            <Text style={[styles.dayLabel, { color: item.color }]}>
              {item.label}
            </Text>
          </View>
        </View>

        {/* Mini breakdown */}
        <View style={styles.dayRight}>
          <Text style={styles.miniStat}>
            😴 +{item.components.sleep_recovery.toFixed(0)}
          </Text>
          <Text style={styles.miniStat}>
            🏃 -{item.components.activity_penalty.toFixed(0)}
          </Text>
          <Text style={styles.miniStat}>
            💓 -{item.components.stress_penalty.toFixed(0)}
          </Text>
        </View>
      </View>
    );
  };

  return (
    <View style={styles.container}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.title}>History</Text>
        {average !== null && (
          <Text style={styles.averageText}>
            Average: {Math.round(average)}
          </Text>
        )}
      </View>

      {/* Time range selector */}
      <View style={styles.rangeSelector}>
        {TIME_RANGES.map((range) => (
          <TouchableOpacity
            key={range.days}
            style={[
              styles.rangeButton,
              selectedRange === range.days && styles.rangeButtonActive,
            ]}
            onPress={() => setSelectedRange(range.days)}
          >
            <Text
              style={[
                styles.rangeText,
                selectedRange === range.days && styles.rangeTextActive,
              ]}
            >
              {range.label}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* History list */}
      {loading ? (
        <View style={styles.centered}>
          <ActivityIndicator size="large" color="#3B82F6" />
        </View>
      ) : history.length === 0 ? (
        <View style={styles.centered}>
          <Text style={styles.emptyText}>No readiness data available yet</Text>
        </View>
      ) : (
        <FlatList
          data={history}
          renderItem={renderDay}
          keyExtractor={(item) => item.date}
          contentContainerStyle={styles.listContent}
          showsVerticalScrollIndicator={false}
        />
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  header: {
    paddingHorizontal: 20,
    paddingTop: 60,
    paddingBottom: 8,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'baseline',
  },
  title: {
    fontSize: 28,
    fontWeight: '800',
    color: '#111827',
  },
  averageText: {
    fontSize: 14,
    color: '#6B7280',
    fontWeight: '500',
  },
  rangeSelector: {
    flexDirection: 'row',
    paddingHorizontal: 20,
    paddingVertical: 12,
    gap: 8,
  },
  rangeButton: {
    paddingHorizontal: 20,
    paddingVertical: 8,
    borderRadius: 20,
    backgroundColor: '#E5E7EB',
  },
  rangeButtonActive: {
    backgroundColor: '#3B82F6',
  },
  rangeText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#6B7280',
  },
  rangeTextActive: {
    color: '#FFFFFF',
  },
  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyText: {
    fontSize: 14,
    color: '#9CA3AF',
  },
  listContent: {
    paddingHorizontal: 16,
    paddingBottom: 40,
  },
  dayCard: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    borderRadius: 14,
    padding: 16,
    marginBottom: 8,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.04,
    shadowRadius: 4,
    elevation: 1,
  },
  dayLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  scoreBadge: {
    width: 48,
    height: 48,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
  },
  scoreBadgeText: {
    fontSize: 18,
    fontWeight: '700',
  },
  dayDate: {
    fontSize: 14,
    fontWeight: '600',
    color: '#374151',
  },
  dayLabel: {
    fontSize: 12,
    fontWeight: '500',
    marginTop: 2,
  },
  dayRight: {
    alignItems: 'flex-end',
    gap: 2,
  },
  miniStat: {
    fontSize: 11,
    color: '#9CA3AF',
  },
});
