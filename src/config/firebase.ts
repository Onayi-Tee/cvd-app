import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';
import { getFirestore } from 'firebase/firestore';

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: 'cvd-app-d7f4a.firebaseapp.com',
  projectId: 'cvd-app-d7f4a',
  storageBucket: 'cvd-app-d7f4a.firebasestorage.app',
  messagingSenderId: '128511227423',
  appId: '1:128511227423:web:f1b01babaeacda5e77c72a',
  measurementId: 'G-TJ0PZ0V7',
};

export const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);