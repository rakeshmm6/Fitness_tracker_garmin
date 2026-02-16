/**
 * VitalPulse — App Entry Point
 * =============================
 * Sets up navigation, Google Sign-In configuration,
 * and authentication flow.
 */

import React, { useEffect, useState } from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { StatusBar, Text } from 'react-native';

import { DashboardScreen } from './screens/DashboardScreen';
import { HistoryScreen } from './screens/HistoryScreen';
import { LoginScreen } from './screens/LoginScreen';
import { api } from './services/api';
import { configureGoogleSignIn } from './services/googleAuth';

// ── Configuration ─────────────────────────────────────────
// Replace with your Google OAuth web client ID
const GOOGLE_WEB_CLIENT_ID = 'YOUR_WEB_CLIENT_ID.apps.googleusercontent.com';

// ── Navigation ────────────────────────────────────────────
const Tab = createBottomTabNavigator();

const MainTabs: React.FC = () => (
  <Tab.Navigator
    screenOptions={{
      headerShown: false,
      tabBarActiveTintColor: '#3B82F6',
      tabBarInactiveTintColor: '#9CA3AF',
      tabBarStyle: {
        backgroundColor: '#FFFFFF',
        borderTopColor: '#F3F4F6',
        paddingBottom: 8,
        paddingTop: 8,
        height: 60,
      },
      tabBarLabelStyle: {
        fontSize: 12,
        fontWeight: '600',
      },
    }}
  >
    <Tab.Screen
      name="Dashboard"
      component={DashboardScreen}
      options={{
        tabBarIcon: ({ color }) => (
          <Text style={{ fontSize: 20, color }}>⚡</Text>
        ),
      }}
    />
    <Tab.Screen
      name="History"
      component={HistoryScreen}
      options={{
        tabBarIcon: ({ color }) => (
          <Text style={{ fontSize: 20, color }}>📊</Text>
        ),
      }}
    />
  </Tab.Navigator>
);

// ── App ───────────────────────────────────────────────────
const App: React.FC = () => {
  const [isLoggedIn, setIsLoggedIn] = useState<boolean | null>(null);

  useEffect(() => {
    // Configure Google Sign-In on mount
    configureGoogleSignIn(GOOGLE_WEB_CLIENT_ID);

    // Check existing auth state
    checkAuth();
  }, []);

  const checkAuth = async () => {
    const authenticated = await api.isAuthenticated();
    setIsLoggedIn(authenticated);
  };

  // Loading state while checking auth
  if (isLoggedIn === null) {
    return null;
  }

  return (
    <NavigationContainer>
      <StatusBar barStyle="dark-content" backgroundColor="#F9FAFB" />
      {isLoggedIn ? (
        <MainTabs />
      ) : (
        <LoginScreen onLoginSuccess={() => setIsLoggedIn(true)} />
      )}
    </NavigationContainer>
  );
};

export default App;
