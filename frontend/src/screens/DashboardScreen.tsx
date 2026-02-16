/**
 * DashboardScreen
 * ===============
 * Main screen showing:
 *  - Readiness gauge (large, center)
 *  - Body Battery bar
 *  - Metric cards (sleep, steps, HR)
 *  - 7-day trend chart
 *
 * Triggers a sync on mount and pull-to-refresh.
 */

import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import {
  BatteryBar,
  MetricCard,
  ReadinessGauge,
  ReadinessTrend,
} from '../components';
import { api } from '../services/api';
import { DashboardData } from '../types';

export const DashboardScreen: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboard = useCallback(async (showLoader = true) => {
    try {
      if (showLoader) setLoading(true);
      setError(null);

      // Trigger sync first (debounced on backend)
      await api.syncGoogleFit(7);

      // Then fetch dashboard data
      const dashboard = await api.getDashboard();
      setData(dashboard);
    } catch (err: any) {
      setError(err.message || 'Failed to load dashboard');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  const onRefresh = () => {
    setRefreshing(true);
    fetchDashboard(false);
  };

  // ── Loading State ──
  if (loading && !data) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color="#3B82F6" />
        <Text style={styles.loadingText}>Syncing your health data...</Text>
      </View>
    );
  }

  // ── Error State ──
  if (error && !data) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorIcon}>⚠️</Text>
        <Text style={styles.errorText}>{error}</Text>
        <Text style={styles.retryText} onPress={() => fetchDashboard()}>
          Tap to retry
        </Text>
      </View>
    );
  }

  const { readiness, battery, metrics, history } = data || {};

  // ── Format helpers ──
  const formatSleep = (min: number | null | undefined) => {
    if (!min) return '--';
    const h = Math.floor(min / 60);
    const m = Math.round(min % 60);
    return `${h}h ${m}m`;
  };

  const formatSteps = (steps: number | null | undefined) => {
    if (!steps) return '--';
    return steps >= 1000 ? `${(steps / 1000).toFixed(1)}k` : `${steps}`;
  };

  const formatHR = (hr: number | null | undefined) => {
    if (!hr) return '--';
    return `${Math.round(hr)}`;
  };

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
      }
    >
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.greeting}>Your Readiness</Text>
        <Text style={styles.date}>
          {new Date().toLocaleDateString('en-US', {
            weekday: 'long',
            month: 'long',
            day: 'numeric',
          })}
        </Text>
      </View>

      {/* Readiness Gauge */}
      {readiness ? (
        <View style={styles.gaugeContainer}>
          <ReadinessGauge
            score={readiness.score}
            label={readiness.label}
            color={readiness.color}
          />
        </View>
      ) : (
        <View style={styles.placeholderCard}>
          <Text style={styles.placeholderText}>
            Readiness score will appear after your first full day of data
          </Text>
        </View>
      )}

      {/* Body Battery */}
      {battery && (
        <BatteryBar
          level={battery.battery_end}
          label={battery.label}
          recharge={battery.recharge_amount}
          drain={battery.drain_amount}
        />
      )}

      {/* Metric Cards Row */}
      <View style={styles.metricsRow}>
        <MetricCard
          icon="😴"
          title="Sleep"
          value={formatSleep(metrics?.sleep_minutes)}
          subtitle={
            metrics?.deep_sleep_pct
              ? `${Math.round(metrics.deep_sleep_pct * 100)}% deep`
              : undefined
          }
          color="#8B5CF6"
        />
        <MetricCard
          icon="👟"
          title="Steps"
          value={formatSteps(metrics?.steps)}
          color="#10B981"
        />
        <MetricCard
          icon="❤️"
          title="Resting HR"
          value={formatHR(metrics?.resting_hr)}
          subtitle="bpm"
          color="#EF4444"
        />
      </View>

      {/* Score Breakdown (if available) */}
      {readiness && (
        <View style={styles.breakdownCard}>
          <Text style={styles.breakdownTitle}>Score Breakdown</Text>
          <BreakdownRow
            label="Sleep Recovery"
            value={`+${readiness.components.sleep_recovery.toFixed(0)}`}
            color="#8B5CF6"
          />
          <BreakdownRow
            label="Baseline Bonus"
            value={`+${readiness.components.baseline_bonus.toFixed(0)}`}
            color="#10B981"
          />
          <BreakdownRow
            label="Activity Load"
            value={`-${readiness.components.activity_penalty.toFixed(0)}`}
            color="#F59E0B"
          />
          <BreakdownRow
            label="Stress"
            value={`-${readiness.components.stress_penalty.toFixed(0)}`}
            color="#EF4444"
          />
        </View>
      )}

      {/* 7-Day Trend */}
      <ReadinessTrend
        history={history || []}
        average7d={
          history && history.length > 0
            ? history.reduce((s, d) => s + d.score, 0) / history.length
            : null
        }
      />

      {/* Footer disclaimer */}
      <Text style={styles.footerDisclaimer}>
        Wellness insights only • Not a medical device
      </Text>
    </ScrollView>
  );
};

// ── Sub-component ──

const BreakdownRow: React.FC<{
  label: string;
  value: string;
  color: string;
}> = ({ label, value, color }) => (
  <View style={breakdownStyles.row}>
    <View style={[breakdownStyles.dot, { backgroundColor: color }]} />
    <Text style={breakdownStyles.label}>{label}</Text>
    <Text style={[breakdownStyles.value, { color }]}>{value}</Text>
  </View>
);

const breakdownStyles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 8,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    marginRight: 10,
  },
  label: {
    flex: 1,
    fontSize: 14,
    color: '#6B7280',
  },
  value: {
    fontSize: 14,
    fontWeight: '600',
  },
});

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  content: {
    paddingBottom: 40,
  },
  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F9FAFB',
    padding: 32,
  },
  loadingText: {
    marginTop: 16,
    fontSize: 15,
    color: '#6B7280',
  },
  errorIcon: {
    fontSize: 48,
    marginBottom: 12,
  },
  errorText: {
    fontSize: 15,
    color: '#EF4444',
    textAlign: 'center',
  },
  retryText: {
    fontSize: 14,
    color: '#3B82F6',
    fontWeight: '600',
    marginTop: 12,
  },
  header: {
    paddingHorizontal: 20,
    paddingTop: 60,
    paddingBottom: 8,
  },
  greeting: {
    fontSize: 28,
    fontWeight: '800',
    color: '#111827',
  },
  date: {
    fontSize: 14,
    color: '#9CA3AF',
    marginTop: 4,
  },
  gaugeContainer: {
    alignItems: 'center',
    paddingVertical: 24,
  },
  placeholderCard: {
    marginHorizontal: 16,
    padding: 32,
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    alignItems: 'center',
  },
  placeholderText: {
    fontSize: 14,
    color: '#9CA3AF',
    textAlign: 'center',
  },
  metricsRow: {
    flexDirection: 'row',
    paddingHorizontal: 12,
    marginTop: 16,
  },
  breakdownCard: {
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
  breakdownTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#374151',
    marginBottom: 8,
  },
  footerDisclaimer: {
    fontSize: 11,
    color: '#D1D5DB',
    textAlign: 'center',
    marginTop: 24,
    marginBottom: 16,
  },
});
