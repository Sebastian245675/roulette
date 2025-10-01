// Import the functions you need from the SDKs you need
import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";
import { getFirestore } from "firebase/firestore";
// TODO: Add SDKs for Firebase products that you want to use
// https://firebase.google.com/docs/web/setup#available-libraries

// Your web app's Firebase configuration
// For Firebase JS SDK v7.20.0 and later, measurementId is optional
const firebaseConfig = {
  apiKey: "AIzaSyBcNJmoy26INKk5xAOCeOXivLWki6HKKM8",
  authDomain: "winrouletta.firebaseapp.com",
  projectId: "winrouletta",
  storageBucket: "winrouletta.firebasestorage.app",
  messagingSenderId: "1073624651844",
  appId: "1:1073624651844:web:8843c039e178edde564411",
  measurementId: "G-D37BSR4R6Y"
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);