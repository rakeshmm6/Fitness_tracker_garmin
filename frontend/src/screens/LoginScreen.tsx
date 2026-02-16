/**
 * LoginScreen
 * ===========
 * Google Sign-In entry point.
 * Requests Google Fit permissions and authenticates with our backend.
 */

import React, { useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { signInWithGoogle } from '../services/googleAuth';
import { api } from '../services/api';

interface LoginScreenProps {
  onLoginSuccess: () => void;
}

export const LoginScreen: React.FC<LoginScreenProps> = ({ onLoginSuccess }) => {
  const [loading, setLoading] = useState(false);

  const handleGoogleSignIn = async () => {
    setLoading(true);
    try {
      // 1. Google Sign-In → get server auth code
      const { serverAuthCode } = await signInWithGoogle();

      // 2. Exchange auth code with our backend
      await api.authenticateWithGoogle(serverAuthCode);

      // 3. Trigger initial sync
      await api.syncGoogleFit(14);

      onLoginSuccess();
    } catch (error: any) {
      if (error.message !== 'Sign-in cancelled') {
        Alert.alert(
          'Sign In Failed',
          error.message || 'Something went wrong. Please try again.',
        );
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      {/* Branding */}
      <View style={styles.branding}>
        <Text style={styles.logo}>⚡</Text>
        <Text style={styles.appName}>VitalPulse</Text>
        <Text style={styles.tagline}>
          Understand your body's readiness.{'\n'}No medical claims — just smart
          insights.
        </Text>
      </View>

      {/* Features preview */}
      <View style={styles.features}>
        {[
          { icon: '🎯', text: 'Daily Readiness Score' },
          { icon: '🔋', text: 'Body Battery Tracking' },
          { icon: '😴', text: 'Sleep & Recovery Analysis' },
          { icon: '📊', text: 'Trend Insights' },
        ].map((f, i) => (
          <View key={i} style={styles.featureRow}>
            <Text style={styles.featureIcon}>{f.icon}</Text>
            <Text style={styles.featureText}>{f.text}</Text>
          </View>
        ))}
      </View>

      {/* Sign-in button */}
      <TouchableOpacity
        style={styles.googleButton}
        onPress={handleGoogleSignIn}
        disabled={loading}
        activeOpacity={0.8}
      >
        {loading ? (
          <ActivityIndicator color="#FFFFFF" />
        ) : (
          <>
            <Text style={styles.googleIcon}>G</Text>
            <Text style={styles.googleText}>Continue with Google</Text>
          </>
        )}
      </TouchableOpacity>

      {/* Permissions note */}
      <Text style={styles.permNote}>
        We'll request read-only access to your Google Fit data.{'\n'}
        Your data is never shared or sold.
      </Text>

      {/* Disclaimer */}
      <Text style={styles.disclaimer}>
        VitalPulse provides wellness insights only.{'\n'}
        Not a medical device. Not medical advice.
      </Text>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
    paddingHorizontal: 32,
    justifyContent: 'center',
  },
  branding: {
    alignItems: 'center',
    marginBottom: 40,
  },
  logo: {
    fontSize: 48,
    marginBottom: 8,
  },
  appName: {
    fontSize: 32,
    fontWeight: '800',
    color: '#111827',
  },
  tagline: {
    fontSize: 15,
    color: '#6B7280',
    textAlign: 'center',
    marginTop: 8,
    lineHeight: 22,
  },
  features: {
    marginBottom: 40,
  },
  featureRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 8,
  },
  featureIcon: {
    fontSize: 20,
    marginRight: 12,
  },
  featureText: {
    fontSize: 15,
    color: '#374151',
    fontWeight: '500',
  },
  googleButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#4285F4',
    borderRadius: 12,
    paddingVertical: 16,
    marginBottom: 16,
  },
  googleIcon: {
    fontSize: 20,
    fontWeight: '700',
    color: '#FFFFFF',
    marginRight: 10,
  },
  googleText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  permNote: {
    fontSize: 12,
    color: '#9CA3AF',
    textAlign: 'center',
    lineHeight: 18,
    marginBottom: 12,
  },
  disclaimer: {
    fontSize: 11,
    color: '#D1D5DB',
    textAlign: 'center',
    lineHeight: 16,
  },
});
