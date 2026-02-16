/**
 * Google Auth Service
 * ===================
 * Wraps @react-native-google-signin for VitalPulse.
 * Requests Google Fit read scopes alongside standard profile scopes.
 */

import {
  GoogleSignin,
  statusCodes,
} from '@react-native-google-signin/google-signin';

const GOOGLE_FIT_SCOPES = [
  'https://www.googleapis.com/auth/fitness.activity.read',
  'https://www.googleapis.com/auth/fitness.body.read',
  'https://www.googleapis.com/auth/fitness.heart_rate.read',
  'https://www.googleapis.com/auth/fitness.sleep.read',
];

/**
 * Configure Google Sign-In.
 * Call this once at app startup (e.g., in App.tsx).
 */
export function configureGoogleSignIn(webClientId: string) {
  GoogleSignin.configure({
    webClientId,
    offlineAccess: true, // Required to get server auth code
    scopes: GOOGLE_FIT_SCOPES,
    forceCodeForRefreshToken: true,
  });
}

/**
 * Perform Google Sign-In and return the server auth code.
 * The auth code is sent to our backend to exchange for tokens.
 */
export async function signInWithGoogle(): Promise<{
  serverAuthCode: string;
  email: string;
  displayName: string | null;
}> {
  try {
    await GoogleSignin.hasPlayServices({ showPlayServicesUpdateDialog: true });
    const userInfo = await GoogleSignin.signIn();

    const serverAuthCode = userInfo.data?.serverAuthCode;
    if (!serverAuthCode) {
      throw new Error(
        'Failed to get server auth code. Ensure offlineAccess is enabled.',
      );
    }

    return {
      serverAuthCode,
      email: userInfo.data?.user.email ?? '',
      displayName: userInfo.data?.user.name ?? null,
    };
  } catch (error: any) {
    if (error.code === statusCodes.SIGN_IN_CANCELLED) {
      throw new Error('Sign-in cancelled');
    }
    if (error.code === statusCodes.IN_PROGRESS) {
      throw new Error('Sign-in already in progress');
    }
    if (error.code === statusCodes.PLAY_SERVICES_NOT_AVAILABLE) {
      throw new Error('Google Play Services not available');
    }
    throw error;
  }
}

/**
 * Sign out the current Google user.
 */
export async function signOutGoogle(): Promise<void> {
  try {
    await GoogleSignin.signOut();
  } catch (error) {
    console.warn('Google sign-out error:', error);
  }
}

/**
 * Check if a user is currently signed into Google.
 */
export function isGoogleSignedIn(): boolean {
  return GoogleSignin.hasPreviousSignIn();
}
