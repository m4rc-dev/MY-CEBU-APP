import React from 'react';
import { Stack } from 'expo-router';
import { AuthProvider } from '../contexts/AuthContext';

export default function RootLayout() {
  return (
    <AuthProvider>
      <Stack screenOptions={{ headerShown: false }}>
        <Stack.Screen name="index" />
        <Stack.Screen name="verify-otp" />
        <Stack.Screen name="resident" />
        <Stack.Screen name="staff" />
        <Stack.Screen name="admin" />
      </Stack>
    </AuthProvider>
  );
}