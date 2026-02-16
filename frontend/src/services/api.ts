/**
 * API Service
 * ===========
 * Centralized HTTP client for all backend communication.
 * Handles JWT attachment, token refresh, and error normalization.
 */

import axios, { AxiosInstance, AxiosError } from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {
  AuthResponse,
  DashboardData,
  ReadinessHistory,
  ReadinessScore,
  BatteryState,
  SyncResponse,
} from '../types';

const BASE_URL = __DEV__
  ? 'http://10.0.2.2:8000'  // Android emulator → host machine
  : 'https://api.vitalpulse.app';

const STORAGE_KEYS = {
  TOKEN: '@vitalpulse/token',
  USER: '@vitalpulse/user',
};

class ApiService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: BASE_URL,
      timeout: 30000,
      headers: { 'Content-Type': 'application/json' },
    });

    // Attach JWT to every request
    this.client.interceptors.request.use(async (config) => {
      const token = await AsyncStorage.getItem(STORAGE_KEYS.TOKEN);
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Global error handler
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          // Token expired → force re-login
          this.clearAuth();
        }
        return Promise.reject(this.normalizeError(error));
      },
    );
  }

  // ── Auth ────────────────────────────────────────────────

  async authenticateWithGoogle(code: string): Promise<AuthResponse> {
    const { data } = await this.client.post<AuthResponse>('/auth/google', {
      code,
    });

    // Persist token and user info
    await AsyncStorage.setItem(STORAGE_KEYS.TOKEN, data.access_token);
    await AsyncStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(data));

    return data;
  }

  async isAuthenticated(): Promise<boolean> {
    const token = await AsyncStorage.getItem(STORAGE_KEYS.TOKEN);
    return !!token;
  }

  async getStoredUser(): Promise<AuthResponse | null> {
    const raw = await AsyncStorage.getItem(STORAGE_KEYS.USER);
    return raw ? JSON.parse(raw) : null;
  }

  async clearAuth(): Promise<void> {
    await AsyncStorage.multiRemove([STORAGE_KEYS.TOKEN, STORAGE_KEYS.USER]);
  }

  // ── Sync ────────────────────────────────────────────────

  async syncGoogleFit(lookbackDays: number = 14): Promise<SyncResponse> {
    const { data } = await this.client.post<SyncResponse>('/sync/google-fit', {
      lookback_days: lookbackDays,
    });
    return data;
  }

  // ── Dashboard ───────────────────────────────────────────

  async getDashboard(): Promise<DashboardData> {
    const { data } = await this.client.get<DashboardData>('/dashboard');
    return data;
  }

  // ── Readiness ───────────────────────────────────────────

  async getReadinessToday(): Promise<ReadinessScore | null> {
    const { data } = await this.client.get<ReadinessScore | null>(
      '/readiness/today',
    );
    return data;
  }

  async getReadinessHistory(days: number = 7): Promise<ReadinessHistory> {
    const { data } = await this.client.get<ReadinessHistory>(
      '/readiness/history',
      { params: { days } },
    );
    return data;
  }

  // ── Battery ─────────────────────────────────────────────

  async getBatteryToday(): Promise<BatteryState | null> {
    const { data } = await this.client.get<BatteryState | null>(
      '/battery/today',
    );
    return data;
  }

  // ── Error Normalization ─────────────────────────────────

  private normalizeError(error: AxiosError): Error {
    if (error.response) {
      const detail = (error.response.data as any)?.detail;
      return new Error(detail || `Server error (${error.response.status})`);
    }
    if (error.request) {
      return new Error('Network error. Please check your connection.');
    }
    return new Error(error.message);
  }
}

export const api = new ApiService();
export { STORAGE_KEYS };
