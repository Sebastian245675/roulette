import React, { useState, useEffect, useCallback } from "react";
import "./App.css";
import axios from "axios";
import { getAuth } from "firebase/auth";
import { doc, getDoc, updateDoc } from "firebase/firestore";
import { db } from "./firebase";
import { useNavigate } from "react-router-dom";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'https://backend-6wut.onrender.com';
const API = `${BACKEND_URL}/api`;

console.log('BACKEND_URL:', BACKEND_URL);
console.log('API:', API);

function App() {
  const navigate = useNavigate();
  const [numbers, setNumbers] = useState(Array(20).fill(''));
  const [prediction, setPrediction] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [history, setHistory] = useState([]);
  const [newNumber, setNewNumber] = useState('');
  const [loadingUpdate, setLoadingUpdate] = useState(false);
  const [recentUpdates, setRecentUpdates] = useState([]);
  const [stats, setStats] = useState(null);
  const [showResultInput, setShowResultInput] = useState(false);
  const [currentAnalysisId, setCurrentAnalysisId] = useState(null);
  const [sessionSummary, setSessionSummary] = useState(null);
  const [loadingNewSession, setLoadingNewSession] = useState(false);
  
  // 🚀 NEW: Game mode selection - Added DOBLES mode
  const [gameMode, setGameMode] = useState('columns'); // 'columns', 'highs_lows', 'color', or 'dobles'
  
  // 🚀 NEW: Function to handle game mode change with state cleanup
  const handleGameModeChange = async (newMode) => {
    console.log(`🔄 Changing game mode from ${gameMode} to ${newMode}`);
    
    try {
      // 🚀 NEW: Reset backend session when changing modes
      await axios.post(`${API}/new-session`);
      console.log('🔄 Backend session reset for mode change');
    } catch (error) {
      console.error('Error resetting backend session:', error);
    }
    
    // Reset all prediction-related state when changing modes
    setPrediction(null);
    setShowResultInput(false);
    setCurrentAnalysisId(null);
    setError('');
    setIsPaused(false);
    setPauseCountdown(0);
    setButtonState('normal');
    setSystemReactivated(false);
    setRecentUpdates([]);
    setAdaptiveStatus(null); // 🚀 NEW: Also reset adaptive status
    
    // Change the mode
    setGameMode(newMode);
    
    // 🚀 NEW: Wait a bit before loading adaptive status to ensure backend reset
    setTimeout(() => {
      loadAdaptiveStatus();
    }, 500);
    
    console.log(`✅ Game mode changed to ${newMode} with clean state`);
  };
  
  const [adaptiveStatus, setAdaptiveStatus] = useState(null);
  const [isPaused, setIsPaused] = useState(false);
  const [pauseCountdown, setPauseCountdown] = useState(0);
  const [buttonState, setButtonState] = useState('normal'); // 🚀 NEW: Direct button state control
  const [systemReactivated, setSystemReactivated] = useState(false); // 🚀 FINAL FIX: Override for reactivation
  
  // 🚀 NEW: Notification system state
  const [notifications, setNotifications] = useState([]);

  // 🚀 UPDATED: Only columns mode can be paused in UI
  const isPausedForCurrentMode = isPaused && gameMode === 'columns';

  // Column definitions (for columns mode)
  const columns = {
    1: [1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34],
    2: [2, 5, 8, 11, 14, 17, 20, 23, 26, 29, 32, 35],
    3: [3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36]
  };

  // High/Low definitions (for highs_lows mode)
  const highsLows = {
    1: Array.from({length: 18}, (_, i) => i + 1), // Lows: 1-18
    2: Array.from({length: 18}, (_, i) => i + 19)  // Highs: 19-36
  };

  // Color definitions (for color mode)
  const colors = {
    1: [1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36], // Red numbers
    2: [2,4,6,8,10,11,13,15,17,20,22,24,26,28,29,31,33,35] // Black numbers
    // 0 is green (neither red nor black)
  };

  // Dobles definitions (for dobles mode) - SPLITS/COMBINATIONS
  const dobles = {
    // Horizontal splits (adyacentes horizontales)
    1: [1, 2],   // 1/2
    2: [2, 3],   // 2/3  
    3: [4, 5],   // 4/5
    4: [5, 6],   // 5/6
    5: [7, 8],   // 7/8
    6: [8, 9],   // 8/9
    7: [10, 11], // 10/11
    8: [11, 12], // 11/12
    9: [13, 14], // 13/14
    10: [14, 15], // 14/15
    11: [16, 17], // 16/17
    12: [17, 18], // 17/18
    13: [19, 20], // 19/20
    14: [20, 21], // 20/21
    15: [22, 23], // 22/23
    16: [23, 24], // 23/24
    17: [25, 26], // 25/26
    18: [26, 27], // 26/27
    19: [28, 29], // 28/29
    20: [29, 30], // 29/30
    21: [31, 32], // 31/32
    22: [32, 33], // 32/33
    23: [34, 35], // 34/35
    24: [35, 36], // 35/36
    // Vertical splits (algunos populares)
    25: [1, 4],   // 1/4
    26: [2, 5],   // 2/5
    27: [3, 6],   // 3/6
    28: [7, 10],  // 7/10
    29: [8, 11],  // 8/11
    30: [9, 12],  // 9/12
  };

  const getGroupColor = (group, mode = gameMode) => {
    if (mode === 'highs_lows') {
      const colors = {
        1: 'bg-blue-600',  // Lows
        2: 'bg-red-600'    // Highs
      };
      return colors[group] || 'bg-gray-500';
    } else if (mode === 'color') {
      const colors = {
        1: 'bg-red-600',   // Red
        2: 'bg-gray-900'   // Black
      };
      return colors[group] || 'bg-green-600'; // Green for 0
    } else if (mode === 'dobles') {
      // Generate colors for splits (cycle through a nice palette)
      const splitColors = [
        'bg-purple-600', 'bg-indigo-600', 'bg-blue-600', 'bg-teal-600',
        'bg-green-600', 'bg-yellow-600', 'bg-orange-600', 'bg-red-600',
        'bg-pink-600', 'bg-rose-600', 'bg-violet-600', 'bg-cyan-600'
      ];
      const colorIndex = (group - 1) % splitColors.length;
      return splitColors[colorIndex] || 'bg-gray-500';
    } else {
      const colors = {
        1: 'bg-red-500',
        2: 'bg-blue-500', 
        3: 'bg-green-500'
      };
      return colors[group] || 'bg-gray-500';
    }
  };

  const getGroupName = (group, mode = gameMode) => {
    if (mode === 'highs_lows') {
      const names = {
        0: 'Cero',
        1: 'Bajos (1-18)',
        2: 'Altos (19-36)'
      };
      return names[group] || `Grupo ${group}`;
    } else if (mode === 'color') {
      const names = {
        0: 'Verde (0)',
        1: 'Rojo',
        2: 'Negro'
      };
      return names[group] || `Color ${group}`;
    } else if (mode === 'dobles') {
      // 6-block strategy: display individual number
      return `Número ${group}`;
    } else {
      const names = {
        0: 'Cero',
        1: 'Columna 1',
        2: 'Columna 2',
        3: 'Columna 3'
      };
      return names[group] || `Columna ${group}`;
    }
  };

  const getGroupForNumber = (number, mode = gameMode) => {
    if (mode === 'dobles') {
      // 6-block strategy: return the number itself
      return number;
    }
    
    if (number === 0) return 0;
    
    if (mode === 'highs_lows') {
      if (number >= 1 && number <= 18) return 1; // Lows
      if (number >= 19 && number <= 36) return 2; // Highs
    } else if (mode === 'color') {
      if (colors[1].includes(number)) return 1; // Red
      if (colors[2].includes(number)) return 2; // Black
    } else if (mode === 'dobles') {
      // 6-block strategy: return the number itself
      return number;
    } else {
      // Columns mode
      for (const [col, nums] of Object.entries(columns)) {
        if (nums.includes(number)) return parseInt(col);
      }
    }
    return 0;
  };

  const getConfidenceColor = (confidence) => {
    if (confidence >= 80) return 'text-green-500';
    if (confidence >= 60) return 'text-yellow-500';
    return 'text-red-500';
  };

  // 🚀 NEW: Adaptive system helper functions
  const getSystemModeColor = (mode) => {
    const colors = {
      'normal': 'bg-green-500',
      'alert': 'bg-yellow-500',
      'defensive': 'bg-red-500'
    };
    return colors[mode] || 'bg-gray-500';
  };

  const getSystemModeIcon = (mode) => {
    const icons = {
      'normal': '🟢',
      'alert': '🔶', 
      'defensive': '🚨'
    };
    return icons[mode] || '⚪';
  };

  // 🚀 NEW: Notification system functions
  const addNotification = (type, title, message, duration = 4000) => {
    const id = Date.now();
    const notification = { id, type, title, message };
    
    setNotifications(prev => [...prev, notification]);
    
    setTimeout(() => {
      removeNotification(id);
    }, duration);
  };

  const removeNotification = (id) => {
    setNotifications(prev => prev.filter(notif => notif.id !== id));
  };

  const handleNumberChange = (index, value) => {
    if (value === '' || (Number(value) >= 0 && Number(value) <= 36)) {
      const newNumbers = [...numbers];
      newNumbers[index] = value;
      setNumbers(newNumbers);
    }
  };

  const handleAnalyze = async () => {
    if (tokens !== null && tokens <= 0) {
      navigate("/tokens"); // <-- CAMBIA window.location.href por navigate
      return;
    }

    const validNumbers = numbers.filter(n => n !== '');
    
    if (validNumbers.length !== 20) {
      setError('Por favor ingresa exactamente 20 números');
      return;
    }

    // 🚀 NEW: Check if system is paused ONLY for columns mode AND not reactivated
    if (isPausedForCurrentMode && !systemReactivated) {
      const pauseThreshold = (gameMode === 'highs_lows' || gameMode === 'color' || gameMode === 'dobles') ? 7 : 2;
      const modeText = gameMode === 'columns' ? 'columnas' : 
                      gameMode === 'highs_lows' ? 'altos y bajos' : 
                      gameMode === 'color' ? 'color' : 'dobles';
      setError(`🛑 Sistema en pausa preventiva (${modeText}). Espera a que termine el período de observación.`);
      return;
    }

    const numberValues = validNumbers.map(n => parseInt(n));
    
    setLoading(true);
    setError('');
    
    try {
      console.log(`🔍 Iniciando análisis en modo: ${gameMode}`);
      
      let response;
      
      // Para modo color, usamos manejo especial
      if (gameMode === 'color') {
        try {
          console.log('🎨 Usando manejador especializado para COLOR');
          const colorResult = await handleColorModeAnalysis(numberValues);
          response = { data: colorResult };
          console.log('✅ Resultado análisis color:', colorResult);
        } catch (colorError) {
          console.error('❌ Error en análisis especializado de color:', colorError);
          
          // Si falla, intenta con el API estándar
          console.log('⚠️ Usando API estándar como fallback para modo color');
          response = await axios.post(`${API}/analyze`, {
            numbers: numberValues,
            game_mode: 'color'
          });
        }
      } else {
        // Para los demás modos, usar el API normal
        response = await axios.post(`${API}/analyze`, {
          numbers: numberValues,
          game_mode: gameMode
        });
      }
      
      // Check if system returned a pause response
      if (!response.data || !response.data.predicted_columns || response.data.predicted_columns.length === 0) {
        setIsPaused(true);
        setPauseCountdown(3); // 3 rounds pause
        setError(response.data.adaptation_message || '🛑 Sistema en pausa preventiva');
        setPrediction(null);
        setShowResultInput(false);
      } else {
        setPrediction(response.data);
        setCurrentAnalysisId(response.data.id || Date.now().toString());
        setShowResultInput(true);
      }
      
      loadHistory();
      loadAdaptiveStatus(); // 🚀 NEW: Update adaptive status
    } catch (err) {
      setError(err.response?.data?.detail || 'Error en el análisis');
    } finally {
      setLoading(false);
    }
  };




  const loadSessionSummary = async () => {
    try {
      const response = await axios.get(`${API}/session-summary`);
      setSessionSummary(response.data);
    } catch (err) {
      console.error('Error loading session summary:', err);
    }
  };

  const handleNewSession = async () => {
    if (!window.confirm('¿Estás seguro de que quieres iniciar una nueva sesión? Esto borrará todas las estadísticas actuales.')) {
      return;
    }

    setLoadingNewSession(true);
    setError('');

    try {
      console.log('🔄 Iniciando nueva sesión...');
      console.log('API URL:', `${API}/new-session`);
      
      const response = await axios.post(`${API}/new-session`, {}, {
        headers: {
          'Content-Type': 'application/json'
        },
        timeout: 10000
      });
      
      console.log('✅ Respuesta del servidor:', response.data);
      
      // Reset all local state completely
      console.log('🔄 Reseteando estado local...');
      setNumbers(Array(20).fill(''));
      setStats(null);
      setSessionSummary(null);
      setPrediction(null);
      setShowResultInput(false);
      setNewNumber('');
      setCurrentAnalysisId(null);
      setRecentUpdates([]);
      // Reset all adaptive state
      setAdaptiveStatus(null);
      setIsPaused(false);
      setPauseCountdown(0);
      setButtonState('normal'); // 🚀 NEW: Reset button state
      setSystemReactivated(false); // 🚀 FINAL FIX: Reset reactivation state
      setNotifications([]); // 🚀 NEW: Clear notifications
      
      // Reload fresh data
      console.log('🔄 Recargando datos frescos...');
      await Promise.all([
        loadStats(),
        loadSessionSummary(),
        loadHistory(),
        loadAdaptiveStatus() // 🚀 NEW
      ]);
      
      console.log('🎉 Nueva sesión completada exitosamente');
      alert('🎉 Nueva sesión iniciada! Todas las estadísticas han sido reiniciadas.');
      
    } catch (err) {
      console.error('❌ Error en nueva sesión:', err);
      console.error('Error details:', err.response?.data);
      console.error('Error status:', err.response?.status);
      console.error('Error message:', err.message);
      
      const errorMessage = err.response?.data?.detail || err.message || 'Error iniciando nueva sesión';
      setError(`Error iniciando nueva sesión: ${errorMessage}`);
      alert(`❌ Error: ${errorMessage}`);
    } finally {
      setLoadingNewSession(false);
    }
  };

  const clearNumbers = () => {
    setNumbers(Array(20).fill(''));
    setPrediction(null);
    setError('');
  };

  const fillRandom = () => {
    const randomNumbers = Array(20).fill(0).map(() => Math.floor(Math.random() * 37));
    setNumbers(randomNumbers.map(n => n.toString()));
  };

  const handleReactivateSystem = async () => {
    try {
      // Call the backend to reset consecutive losses
      const response = await axios.post(`${API}/reset-consecutive-losses`);
      console.log('🔄 Backend consecutive losses reset:', response.data);
      
      setSystemReactivated(true);
      setIsPaused(false);
      setPauseCountdown(0);
      setError('');
      
      // Reload adaptive status to reflect the reset
      await loadAdaptiveStatus();
      
      console.log('🟢 Sistema reactivado - listo para nuevas predicciones');
    } catch (error) {
      console.error('Error resetting consecutive losses:', error);
      // Still proceed with frontend reactivation even if backend reset fails
      setSystemReactivated(true);
      setIsPaused(false);
      setPauseCountdown(0);
      setError('');
      console.log('🟢 Sistema reactivado (frontend only) - listo para nuevas predicciones');
    }
  };

  const handleUnifiedUpdate = async () => {
    if (newNumber === '' || isNaN(newNumber) || Number(newNumber) < 0 || Number(newNumber) > 36) {
      setError('Por favor ingresa un número válido entre 0 y 36');
      return;
    }

    const actualNumber = Number(newNumber);
    setLoadingUpdate(true);
    setError('');

    try {
      // 🚀 NEW: Handle pause countdown logic FIRST - but ONLY for columns mode
      if (isPausedForCurrentMode) {
        console.log('🔍 SISTEMA EN PAUSA (SOLO COLUMNAS) - Manejando lógica de countdown:', { isPaused, pauseCountdown, actualNumber, gameMode });
        
        if (pauseCountdown > 1) {
          console.log('🔄 DURANTE PAUSA: Disminuyendo contador de', pauseCountdown, 'a', pauseCountdown - 1);
          // During pause: just observe and count down
          setPauseCountdown(prev => prev - 1);
          
          // 🚀 NEW: Use notification system
          addNotification(
            'info',
            'MODO OBSERVACIÓN',
            `Número ${actualNumber} observado. Faltan ${pauseCountdown - 1} números para reactivar predicciones.`,
            3000
          );
          
        } else if (pauseCountdown === 1) {
          console.log('🚨 ÚLTIMO NÚMERO DE PAUSA - PREPARANDO REACTIVACIÓN');
          
          // This is the last observation number, set to 0 and reactivate
          setPauseCountdown(0);

          addNotification(
            'success',
            '¡ÚLTIMO NÚMERO OBSERVADO!',
            `Número ${actualNumber} observado. Reactivando sistema...`,
            4000
          );

          // 🚀 REACTIVA SISTEMA AUTOMÁTICAMENTE
          await handleReactivateSystem();
          
        } else if (pauseCountdown === 0) {
          console.log('🚨 REACTIVACIÓN INMEDIATA - pauseCountdown=0, isPaused=true');
          console.log('🎯 EJECUTANDO REACTIVACIÓN COMPLETA INMEDIATA...');
          
          try {
            // 🔥 CRITICAL FIX: Call backend to reset consecutive losses
            console.log('🔄 Reseteando contador de pérdidas consecutivas en backend...');
            const resetResponse = await axios.post(`${API}/reset-consecutive-losses`);
            console.log('✅ Backend consecutive losses reset:', resetResponse.data);
            
            // 🚀 REACTIVATION: Set all states immediately
            setIsPaused(false);
            setButtonState('normal');
            setSystemReactivated(true);
            setError('');
            setLoading(false);
            
            console.log('🎉 REACTIVACIÓN COMPLETA - isPaused=false, systemReactivated=true, consecutive_losses=0');
            
            addNotification(
              'success',
              '🚀 ¡SISTEMA COMPLETAMENTE REACTIVADO!',
              'Contador de pérdidas reseteado. Botón "Analizar con IA" ahora disponible. ¡Puedes hacer predicciones!',
              6000
            );
            
            // Reload adaptive status to show the reset
            loadAdaptiveStatus();
            
          } catch (resetError) {
            console.error('❌ Error resetting consecutive losses:', resetError);
            
            // Even if backend reset fails, proceed with frontend reactivation
            setIsPaused(false);
            setButtonState('normal');
            setSystemReactivated(true);
            setError('');
            setLoading(false);
            
            console.log('🎉 REACTIVACIÓN COMPLETA (frontend only) - isPaused=false, systemReactivated=true');
            
            addNotification(
              'success',
              '🚀 ¡SISTEMA REACTIVADO!',
              'Botón "Analizar con IA" ahora disponible. ¡Puedes hacer predicciones!',
              6000
            );
          }
        }
        
        // Continue with normal flow (Step 2) even during pause to update numbers
      }

      // Step 1: Record result if we have an active prediction (only if not in observation mode)
      if (currentAnalysisId && showResultInput && !isPaused) {
        try {
          const resultResponse = await axios.post(`${API}/record-result`, {
            analysis_id: currentAnalysisId,
            actual_number: actualNumber
          });

          // 🚀 DESCONTAR TOKEN SOLO SI GANA
          if (resultResponse.data.was_correct) {
            descontarToken();
          }

          // 🚀 NEW: Handle adaptive response
          const adaptiveInfo = resultResponse.data.adaptive_info || {};
          
          // Show result message with adaptive information based on game mode
          let message;
          
          if (gameMode === 'color') {
            // Para modo color, usamos terminología de colores
            
            // CORRECCIÓN: Obtener el color real del número directamente usando nuestra función getGroupForNumber
            const actualColorNumber = getGroupForNumber(actualNumber, 'color');
            
            // CORRECCIÓN: Asegurar que siempre tenemos un valor válido para la predicción
            const predictedColorNumber = getValidColorValue(resultResponse.data.predicted_columns[0]);
            
            // Obtener los nombres de los colores
            const actualColorName = getGroupName(actualColorNumber, 'color');
            const predictedColorName = getGroupName(predictedColorNumber, 'color');
            
            console.log('🎨 Resultado modo color:', {
              actualNumber,
              actualColorNumber,
              actualColorName,
              predictedColorNumber,
              predictedColorName,
              wasCorrect: resultResponse.data.was_correct
            });
            
            // Mostrar mensaje específico para modo color
            message = resultResponse.data.was_correct 
              ? `El número ${actualNumber} es ${actualColorName} como fue predicho.`
              : `El número ${actualNumber} es ${actualColorName}, pero predijimos ${predictedColorName}.`;
          } 
          else if (gameMode === 'highs_lows') {
            // Para modo altos/bajos
            const actualGroup = resultResponse.data.actual_column;
            const groupName = getGroupName(actualGroup, 'highs_lows');
            
            message = resultResponse.data.was_correct 
              ? `El número ${actualNumber} está en ${groupName} como fue predicho.`
              : `El número ${actualNumber} está en ${groupName}, pero predijimos ${getGroupName(resultResponse.data.predicted_columns[0], 'highs_lows')}.`;
          }
          else if (gameMode === 'dobles') {
            // Para modo dobles/pares
            message = resultResponse.data.was_correct 
              ? `¡Acierto! El número ${actualNumber} está entre los números predichos.`
              : `El número ${actualNumber} no está entre los números predichos.`;
          }
          else {
            // Para modo columnas (default)
            message = resultResponse.data.was_correct 
              ? `El número ${actualNumber} está en la columna ${resultResponse.data.actual_column} que fue predicha.`
              : `El número ${actualNumber} está en la columna ${resultResponse.data.actual_column}, pero predijimos las columnas ${resultResponse.data.predicted_columns.join(' y ')}.`;
          }
          
          // Add adaptive information to message
          if (adaptiveInfo.mode_change) {
            message += ` CAMBIO DE SISTEMA: Modo ${resultResponse.data.system_mode.toUpperCase()}`;
          }
          
          if (resultResponse.data.consecutive_losses > 0) {
            message += ` Pérdidas consecutivas: ${resultResponse.data.consecutive_losses}`;
          }
          
          // 🚀 NEW: Use notification system instead of DOM manipulation
          addNotification(
            resultResponse.data.was_correct ? 'success' : 'error',
            resultResponse.data.was_correct ? '¡ACIERTO!' : 'Sin acierto',
            message,
            6000
          );

          // 🚀 NEW: Handle pause activation with different thresholds per mode
          const pauseThreshold = (gameMode === 'highs_lows' || gameMode === 'color' || gameMode === 'dobles') ? 7 : 2;
          if (resultResponse.data.consecutive_losses >= pauseThreshold) {
            setIsPaused(true);
            setPauseCountdown(3);
            setButtonState('paused'); // 🚀 NEW: Set button to paused state
            setSystemReactivated(false); // 🚀 FINAL FIX: Clear reactivation when pausing
            setPrediction(null); // Clear current prediction
            setShowResultInput(false); // Hide result input
          }

          // Reload stats and adaptive status
          loadStats();
          loadSessionSummary();
          loadAdaptiveStatus();
        } catch (err) {
          console.error('Error recording result:', err);
        }
      }

      // Step 2: Update numbers array (always, even during pause)
      // Find which group the number belongs to based on current game mode
      const numberGroup = getGroupForNumber(actualNumber, gameMode);
      
      // Add to recent updates
      const timestamp = new Date().toLocaleTimeString();
      setRecentUpdates(prev => [{
        number: actualNumber,
        time: timestamp,
        group: numberGroup,
        groupName: getGroupName(numberGroup, gameMode)
      }, ...prev.slice(0, 4)]); // Keep only last 5 updates

      // Update the numbers array: remove first number and add new number at the end
      const updatedNumbers = [...numbers.slice(1), newNumber];
      setNumbers(updatedNumbers);

      // 🚀 DEBUG: Log pause state before checking conditions
      console.log('🔍 ESTADO DESPUÉS DE ACTUALIZAR NÚMEROS:', { 
        isPaused, 
        pauseCountdown, 
        actualNumber,
        timestamp: new Date().toISOString()
      });

      // Step 3: 🚀 ENHANCED: Generate new prediction automatically after recording result
      if (currentAnalysisId && showResultInput) {
        // 🚫 BLOQUEO SI NO HAY TOKENS
        if (tokens !== null && tokens <= 0) {
          navigate("/tokens"); // <-- CAMBIA window.location.href por navigate
          return;
        }
        console.log('🎯 Generando nueva predicción automática después de registrar resultado...');
        const validNumbers = updatedNumbers.filter(n => n !== '');
        
        if (validNumbers.length === 20) {
          try {
            const numberValues = validNumbers.map(n => parseInt(n));
            
            const newPredictionResponse = await axios.post(`${API}/analyze`, {
              numbers: numberValues,
              game_mode: gameMode
            });
            
            // 🚀 ENHANCED: Always show new prediction for highs_lows, pause logic only for columns
            if (gameMode === 'highs_lows' || newPredictionResponse.data.predicted_columns.length > 0) {
              setPrediction(newPredictionResponse.data);
              setCurrentAnalysisId(newPredictionResponse.data.id || Date.now().toString());
              setShowResultInput(true);
              
              // Show notification about new prediction with more details
              let groupName;
              
              if (gameMode === 'highs_lows') {
                groupName = getGroupName(newPredictionResponse.data.predicted_columns[0], gameMode);
              } 
              else if (gameMode === 'color') {
                // Asegurar valor válido para color
                const colorValue = getValidColorValue(newPredictionResponse.data.predicted_columns[0]);
                groupName = getGroupName(colorValue, 'color');
              }
              else if (gameMode === 'dobles') {
                groupName = `Números ${newPredictionResponse.data.predicted_columns.join(', ')}`;
              }
              else {
                // Default: modo columnas
                groupName = `Columnas ${newPredictionResponse.data.predicted_columns.join(' y ')}`;
              }
              
              const confidence = newPredictionResponse.data.confidence_level;
              
              addNotification(
                'info',
                '🎯 Nueva Predicción Automática',
                `${groupName} (${confidence}% confianza) - Lista actualizada automáticamente`,
                5000
              );
              
              console.log('✅ Nueva predicción generada automáticamente:', newPredictionResponse.data);
            } else {
              // Only for columns mode if there's a pause (highs_lows never pauses now)
              if (gameMode === 'columns') {
                setIsPaused(true);
                setPauseCountdown(3);
                setError(newPredictionResponse.data.adaptation_message || '🛑 Sistema en pausa preventiva');
                setPrediction(null);
                setShowResultInput(false);
              }
            }
            
            // Always reload status and stats
            loadStats();
            loadAdaptiveStatus();
            
          } catch (err) {
            console.error('Error generating automatic prediction:', err);
            addNotification('error', 'Error', 'No se pudo generar predicción automática', 3000);
          }
        } else {
          console.log('⚠️ No se puede generar predicción automática: necesita 20 números válidos');
        }
      }

      // Reset form
      setNewNumber('');
      
    } catch (err) {
      setError(err.response?.data?.detail || 'Error procesando el número');
    } finally {
      setLoadingUpdate(false);
    }
  };



  // Load data functions
  const loadHistory = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/history`);
      setHistory(response.data || []);
    } catch (err) {
      console.error('Error loading history:', err);
    }
  }, []);

  const loadStats = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/stats`);
      setStats(response.data);
    } catch (err) {
      console.error('Error loading stats:', err);
    }
  }, []);

  const loadAdaptiveStatus = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/adaptive-status`);
      setAdaptiveStatus(response.data);
      setIsPaused(response.data.should_pause);
    } catch (err) {
      console.error('Error loading adaptive status:', err);
    }
  }, []);

  // Single useEffect for initial data loading
  useEffect(() => {
    const loadInitialData = async () => {
      await Promise.all([
        loadHistory(),
        loadStats(),
        loadAdaptiveStatus()
      ]);
    };
    
    loadInitialData();
  }, [loadHistory, loadStats, loadAdaptiveStatus]);

  const [tokens, setTokens] = useState(null);
const [userUid, setUserUid] = useState(null);

  useEffect(() => {
    const auth = getAuth();
    const unsubscribe = auth.onAuthStateChanged(async (user) => {
      if (user) {
        setUserUid(user.uid);
        const docRef = doc(db, "usuarios", user.uid);
        const docSnap = await getDoc(docRef);
        if (docSnap.exists()) {
          setTokens(docSnap.data().tokens);
        }
      }
    });
    return () => unsubscribe();
  }, []);

  const descontarToken = async () => {
    if (!userUid) return;
    if (tokens === null || tokens <= 0) {
      navigate("/tokens");
      return;
    }
    const docRef = doc(db, "usuarios", userUid);
    await updateDoc(docRef, {
      tokens: tokens - 1
    });
    setTokens(tokens - 1);
  };

  const tokenBadge = userUid && (
    <div
      className="fixed top-6 right-8 z-50 flex items-center gap-2 px-5 py-2 rounded-full shadow-xl bg-gradient-to-r from-yellow-400 via-yellow-300 to-yellow-500 border-2 border-yellow-600"
      style={{
        minWidth: 120,
        fontWeight: 'bold',
        fontSize: 20,
        color: '#222',
        letterSpacing: 1.5,
        boxShadow: '0 4px 24px 0 rgba(255, 215, 0, 0.25)'
      }}
    >
      <span className="text-2xl">🪙</span>
      <span className="font-extrabold tracking-wider">{tokens !== null ? tokens : '...'}</span>
      <span className="uppercase text-xs font-semibold ml-1" style={{color:'#7c5c00'}}>tokens</span>
    </div>
  );

  // 🚀 NUEVA FUNCIÓN: Validar y asegurar que un valor de color siempre sea válido (1=rojo o 2=negro)
  const getValidColorValue = (colorValue) => {
    // Si el valor es undefined o null, determinar por el último dígito de la hora actual
    if (colorValue === undefined || colorValue === null) {
      const now = new Date().getSeconds();
      return now % 2 === 0 ? 1 : 2; // Alternar entre rojo y negro
    }
    
    // Si el valor no es 1 ni 2, corregirlo
    if (colorValue !== 1 && colorValue !== 2) {
      // Si es un número, usar módulo para obtener 1 o 2
      if (!isNaN(colorValue)) {
        return colorValue % 2 === 0 ? 2 : 1; // Par = negro (2), Impar = rojo (1)
      } else {
        // Si no es un número, usar un valor por defecto
        return 1; // Rojo por defecto
      }
    }
    
    // El valor ya es válido
    return colorValue;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-red-900 to-black relative overflow-hidden">
      {/* Background Casino Image */}
      <div 
        className="absolute inset-0 opacity-10 bg-cover bg-center"
        style={{
          backgroundImage: `url('https://images.pexels.com/photos/3279695/pexels-photo-3279695.jpeg')`
        }}
      ></div>
      
      {/* Floating Casino Chips */}
      <div className="absolute top-10 left-10 opacity-20">
        <img 
          src="https://images.unsplash.com/photo-1636583134257-b8a45fe61a83?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwxfHxjYXNpbm8lMjBjaGlwc3xlbnwwfHx8fDE3NTEyMzM0MTZ8MA&ixlib=rb-4.1.0&q=85" 
          alt="Casino Chips" 
          className="w-24 h-24 rounded-full"
        />
      </div>
      
      <div className="absolute top-32 right-16 opacity-15">
        <img 
          src="https://images.unsplash.com/photo-1542145177-4dc9b8029711?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwzfHxjYXNpbm8lMjBjaGlwc3xlbnwwfHx8fDE3NTEyMzM0MTZ8MA&ixlib=rb-4.1.0&q=85" 
          alt="Casino Chips" 
          className="w-20 h-20 rounded-full"
        />
      </div>

      <div className="container mx-auto px-4 py-8 relative z-10 ml-64">
        {/* Game Mode Selector - Fixed Left Panel */}
        <div className="fixed left-0 top-0 h-full w-64 z-50">
          <div className="h-full bg-gradient-to-b from-gray-900 via-black to-gray-900 shadow-2xl border-r-2 border-yellow-600">
            {/* Header */}
            <div className="p-6 border-b border-yellow-600">
              <div className="flex items-center justify-center mb-2">
                <img 
                  src="https://images.pexels.com/photos/7594195/pexels-photo-7594195.jpeg" 
                  alt="Roulette" 
                  className="w-8 h-8 rounded-full mr-2"
                />
                <h2 className="text-yellow-400 font-bold text-lg">🎯 Modo de Juego</h2>
              </div>
              <p className="text-gray-400 text-xs text-center">Selecciona tu estrategia de predicción</p>
            </div>
            
            {/* Game Mode Buttons */}
            <div className="p-6 space-y-4">
              <button
                onClick={() => handleGameModeChange('columns')}
                className={`w-full p-4 rounded-xl font-semibold transition-all duration-300 transform hover:scale-105 ${
                  gameMode === 'columns'
                    ? 'bg-gradient-to-r from-green-600 to-blue-600 text-white shadow-xl border-2 border-yellow-400'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700 border-2 border-gray-600'
                }`}
              >
                <div className="flex items-center justify-center mb-2">
                  <span className="text-2xl mr-2">📊</span>
                  <span className="text-lg">COLUMNAS</span>
                </div>
                <div className="text-sm opacity-75 mb-2">Predicción tradicional</div>
                <div className="flex justify-center space-x-2">
                  <span className="bg-red-500 text-white px-2 py-1 rounded text-xs">1</span>
                  <span className="bg-blue-500 text-white px-2 py-1 rounded text-xs">2</span>
                  <span className="bg-green-500 text-white px-2 py-1 rounded text-xs">3</span>
                </div>
                <div className="text-xs opacity-60 mt-2">Se predicen 2 columnas</div>
              </button>
              
              <button
                onClick={() => handleGameModeChange('highs_lows')}
                className={`w-full p-4 rounded-xl font-semibold transition-all duration-300 transform hover:scale-105 ${
                  gameMode === 'highs_lows'
                    ? 'bg-gradient-to-r from-red-600 to-blue-600 text-white shadow-xl border-2 border-yellow-400'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700 border-2 border-gray-600'
                }`}
              >
                <div className="flex items-center justify-center mb-2">
                  <span className="text-2xl mr-2">⚖️</span>
                  <span className="text-lg">ALTOS Y BAJOS</span>
                </div>
                <div className="text-sm opacity-75 mb-2">Predicción estratégica</div>
                <div className="flex justify-center space-x-2">
                  <span className="bg-blue-600 text-white px-3 py-1 rounded text-xs">BAJOS 1-18</span>
                  <span className="bg-red-600 text-white px-3 py-1 rounded text-xs">ALTOS 19-36</span>
                </div>
                <div className="text-xs opacity-60 mt-2">Se predice 1 opción óptima</div>
              </button>
              
              <button
                onClick={() => handleGameModeChange('color')}
                className={`w-full p-4 rounded-xl font-semibold transition-all duration-300 transform hover:scale-105 ${
                  gameMode === 'color'
                    ? 'bg-gradient-to-r from-red-600 to-gray-900 text-white shadow-xl border-2 border-yellow-400'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700 border-2 border-gray-600'
                }`}
              >
                <div className="flex items-center justify-center mb-2">
                  <span className="text-2xl mr-2">🎨</span>
                  <span className="text-lg">COLOR</span>
                </div>
                <div className="text-sm opacity-75 mb-2">Predicción por color</div>
                <div className="flex justify-center space-x-2">
                  <span className="bg-red-600 text-white px-3 py-1 rounded text-xs">ROJO</span>
                  <span className="bg-gray-900 text-white px-3 py-1 rounded text-xs">NEGRO</span>
                </div>
                <div className="text-xs opacity-60 mt-2">Se predice 1 color óptimo</div>
              </button>
              
              <button
                onClick={() => handleGameModeChange('dobles')}
                className={`w-full p-4 rounded-xl font-semibold transition-all duration-300 transform hover:scale-105 ${
                  gameMode === 'dobles'
                    ? 'bg-gradient-to-r from-purple-600 to-pink-600 text-white shadow-xl border-2 border-yellow-400'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700 border-2 border-gray-600'
                }`}
              >
                <div className="flex items-center justify-center mb-2">
                  <span className="text-2xl mr-2">🎲</span>
                  <span className="text-lg">DOBLES</span>
                </div>
                <div className="text-sm opacity-75 mb-2">Predicción de splits</div>
                <div className="flex justify-center space-x-1">
                  <span className="bg-purple-600 text-white px-2 py-1 rounded text-xs">1/2</span>
                  <span className="bg-indigo-600 text-white px-2 py-1 rounded text-xs">8/9</span>
                  <span className="bg-blue-600 text-white px-2 py-1 rounded text-xs">23/24</span>
                  <span className="bg-teal-600 text-white px-2 py-1 rounded text-xs">35/36</span>
                </div>
                <div className="text-xs opacity-60 mt-2">16 números en 8 pares por bloques</div>
              </button>
            </div>
            
            {/* Current Mode Info */}
            <div className="p-6 border-t border-gray-700">
              <div className="bg-black bg-opacity-50 rounded-xl p-4 border border-yellow-500">
                <div className="text-yellow-400 text-sm font-bold mb-2 text-center">🎮 MODO ACTIVO</div>
                <div className="text-white text-center font-bold text-lg mb-2">
                  {gameMode === 'columns' ? '📊 COLUMNAS' : 
                   gameMode === 'highs_lows' ? '⚖️ ALTOS Y BAJOS' : 
                   gameMode === 'color' ? '🎨 COLOR' :
                   '🎲 DOBLES'}
                </div>
                <div className="text-gray-300 text-xs text-center">
                  {gameMode === 'columns' 
                    ? 'Predicciones por columnas (1, 2, 3) - 2 predicciones' 
                    : gameMode === 'highs_lows'
                    ? 'Predicción única Altos/Bajos - 1 predicción óptima'
                    : gameMode === 'color'
                    ? 'Predicción única Rojo/Negro - 1 color óptimo'
                    : 'Estrategia 6 bloques: 16 números en 8 pares'
                  }
                </div>
              </div>
            </div>
            
            {/* Statistics Summary */}
            <div className="p-6 border-t border-gray-700">
              <div className="text-gray-400 text-xs font-bold mb-3 text-center">📈 ESTADÍSTICAS RÁPIDAS</div>
              <div className="space-y-2">
                <div className="flex justify-between text-xs">
                  <span className="text-gray-400">Predicciones:</span>
                  <span className="text-white">{stats?.total_predictions || 0}</span>
                </div>
                <div className="flex justify-between text-xs">
                  <span className="text-gray-400">Aciertos:</span>
                  <span className="text-green-400">{stats?.correct_predictions || 0}</span>
                </div>
                <div className="flex justify-between text-xs">
                  <span className="text-gray-400">Efectividad:</span>
                  <span className={`${(stats?.accuracy_percentage || 0) >= 50 ? 'text-green-400' : 'text-red-400'}`}>
                    {stats?.accuracy_percentage || 0}%
                  </span>
                </div>
              </div>
            </div>
            
            {/* Footer */}
            <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-gray-700">
              <div className="text-center">
                <div className="text-yellow-400 text-xs font-bold">🤖 AI ROULETTE PREDICTOR</div>
                <div className="text-gray-500 text-xs">Powered by Multi-AI System</div>
              </div>
            </div>
          </div>
        </div>
        {/* Header with Roulette Wheel */}
        <div className="text-center mb-8 relative">
          <div className="flex items-center justify-center mb-4">
            <img 
              src="https://images.pexels.com/photos/7594195/pexels-photo-7594195.jpeg" 
              alt="Roulette Wheel" 
              className="w-20 h-20 rounded-full border-4 border-gold-500 shadow-lg mr-4"
            />
            <div>
              <h1 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-yellow-400 via-red-500 to-pink-500 mb-2">
                🎯 AI Roulette Predictor Pro
              </h1>
              <p className="text-gray-300 text-lg">
                Sistema adaptativo con múltiples tecnologías de IA
              </p>
              <p className="text-yellow-400 text-sm font-semibold mt-1">
                {gameMode === 'columns' ? '📊 Modo: Predicciones Duales por Columnas' :
                 gameMode === 'highs_lows' ? '⚖️ Modo: Predicción Única Altos/Bajos' :
                 gameMode === 'color' ? '🎨 Modo: Predicción Única por Color' :
                 '🎲 Modo: Predicción de 8 Dobles por Tendencia'}
              </p>
            </div>
            <img 
              src="https://images.unsplash.com/photo-1625888791210-40ea41c1d0f3?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Nzd8MHwxfHNlYXJjaHwyfHxjYXNpbm8lMjByb3VsZXR0ZXxlbnwwfHx8fDE3NTExNTcxODl8MA&ixlib=rb-4.1.0&q=85" 
              alt="Roulette Detail" 
              className="w-20 h-20 rounded-full border-4 border-gold-500 shadow-lg ml-4"
            />
          </div>
          
          {/* Animated Golden Border */}
          <div className="h-1 bg-gradient-to-r from-transparent via-yellow-500 to-transparent rounded-full animate-pulse"></div>
        </div>

        {/* 🚀 NEW: Adaptive System Status */}
        {adaptiveStatus && (
          <div className={`mb-8 rounded-xl p-6 shadow-2xl border-2 ${
            (adaptiveStatus?.system_mode || 'normal') === 'normal' ? 'bg-gradient-to-r from-green-800 via-green-900 to-emerald-800 border-green-500' :
            (adaptiveStatus?.system_mode || 'normal') === 'alert' ? 'bg-gradient-to-r from-yellow-800 via-orange-900 to-red-800 border-yellow-500' :
            'bg-gradient-to-r from-red-800 via-red-900 to-pink-800 border-red-500'
          }`}>
            <div className="flex items-center justify-center mb-4">
              <div className="w-3 h-3 bg-white rounded-full mr-2 animate-pulse"></div>
              <h2 className="text-2xl font-semibold text-white">
                🧠 Sistema Adaptativo {getSystemModeIcon(adaptiveStatus?.system_mode || 'normal')} {(adaptiveStatus?.system_mode || 'normal').toUpperCase()}
              </h2>
              <div className="w-3 h-3 bg-white rounded-full ml-2 animate-pulse"></div>
            </div>

            <div className="grid md:grid-cols-3 gap-4 mb-4">
              <div className="bg-black bg-opacity-30 rounded-lg p-4 text-center">
                <h3 className="text-sm font-semibold text-gray-300 mb-2">Pérdidas Consecutivas</h3>
                <div className={`text-3xl font-bold ${
                  (adaptiveStatus?.consecutive_losses || 0) === 0 ? 'text-green-400' :
                  (adaptiveStatus?.consecutive_losses || 0) === 1 ? 'text-yellow-400' : 'text-red-400'
                }`}>
                  {adaptiveStatus?.consecutive_losses || 0}
                </div>
                <div className="text-xs text-gray-400 mt-2">
                  {gameMode === 'highs_lows' || gameMode === 'color' || gameMode === 'dobles' ? 'Pausa en 7' : 'Pausa en 2'}
                </div>
              </div>

              <div className="bg-black bg-opacity-30 rounded-lg p-4 text-center">
                <h3 className="text-sm font-semibold text-gray-300 mb-2">Confianza Mínima</h3>
                <div className="text-3xl font-bold text-white">
                  {adaptiveStatus?.confidence_threshold || 60}%
                </div>
              </div>

              <div className="bg-black bg-opacity-30 rounded-lg p-4 text-center">
                <h3 className="text-sm font-semibold text-gray-300 mb-2">Estado</h3>
                <div className={`px-3 py-1 rounded-full text-sm font-bold text-white ${getSystemModeColor(adaptiveStatus?.system_mode || 'normal')}`}>
                  {(adaptiveStatus?.system_mode || 'normal').toUpperCase()}
                </div>
              </div>
            </div>

            {/* Hot Streak Detection */}
            {adaptiveStatus?.hot_streak_detected && adaptiveStatus.hot_streak_detected[gameMode] && (
              <div className="bg-gradient-to-r from-orange-900 to-red-900 rounded-lg p-4 mb-4 border-2 border-orange-500">
                <h4 className="text-lg font-bold text-orange-200 mb-2">🔥 RACHA CALIENTE DETECTADA</h4>
                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <span className="text-orange-300">
                      {gameMode === 'highs_lows' ? 'Grupo caliente:' : 
                       gameMode === 'color' ? 'Color caliente:' : 
                       gameMode === 'dobles' ? 'Split caliente:' : 'Columna caliente:'} 
                    </span>
                    <span className="text-white font-bold text-xl ml-2">
                      {adaptiveStatus?.hot_streak_detected?.[gameMode]?.group_name || 
                       getGroupName(adaptiveStatus?.hot_streak_detected?.[gameMode]?.hot_group, gameMode)}
                    </span>
                  </div>
                  <div>
                    <span className="text-orange-300">Apariciones: </span>
                    <span className="text-white font-bold">
                      {adaptiveStatus?.hot_streak_detected?.[gameMode]?.appearances}/{adaptiveStatus?.hot_streak_detected?.[gameMode]?.in_last}
                    </span>
                  </div>
                </div>
                <div className="text-orange-200 text-sm mt-2">
                  Números: {adaptiveStatus?.hot_streak_detected?.[gameMode]?.numbers?.join(', ') || ''}
                </div>
              </div>
            )}

            {/* Super Racha Detection for Dobles Mode */}
            {gameMode === 'dobles' && prediction?.ai_analysis?.enhancement_details?.quality_metrics?.super_racha_detected && (
              <div className="bg-gradient-to-r from-purple-900 via-pink-900 to-red-900 rounded-lg p-4 mb-4 border-2 border-pink-500 animate-pulse">
                <div className="flex items-center justify-center mb-3">
                  <div className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-yellow-400 via-orange-400 to-red-400">
                    🔥💎 SUPER RACHA EXCE
                  </div>
                  <div className="mt-3 inline-block bg-yellow-500 text-black px-4 py-2 rounded-full text-sm font-bold">
                    ⚡ CONFIANZA MÁXIMA ⚡
                  </div>
                </div>
              </div>
            )}

            {/* Pause Status - Only for Columns Mode */}
            {isPausedForCurrentMode && gameMode === 'columns' && (
              <div className="bg-gradient-to-r from-red-900 to-pink-900 rounded-lg p-4 mb-4 border-2 border-red-500">
                <h4 className="text-lg font-bold text-red-200 mb-2">
                  {pauseCountdown > 0 ? '🛑 SISTEMA EN PAUSA PREVENTIVA' : '✅ PAUSA COMPLETADA'}
                </h4>
                <div className="text-red-200">
                  {pauseCountdown > 0 ? (
                    <>
                      👁️ <strong>Modo Observación Activo:</strong> Rondas restantes para observar: 
                      <span className="font-bold text-white text-xl ml-2 bg-red-700 px-2 py-1 rounded">{pauseCountdown}</span>
                      <div className="text-sm mt-2 text-red-300">
                        Puedes seguir ingresando números para observar patrones. Las predicciones se reactivarán automáticamente.
                      </div>
                    </>
                  ) : (
                    <>
                      🎉 <strong>Sistema Reactivado:</strong> Ya puedes hacer predicciones nuevamente.
                      <div className="text-sm mt-2 text-green-300">
                        El período de observación ha terminado. El sistema está listo para generar predicciones.
                      </div>
                    </>
                  )}
                </div>
              </div>
            )}

            <div className="bg-black bg-opacity-30 rounded-lg p-4">
              <div className="text-white text-sm">
                <strong>Estado:</strong> {adaptiveStatus?.status_description || 'Sistema funcionando normalmente'}
              </div>
              <div className="text-gray-300 text-sm mt-2">
                <strong>Recomendación:</strong> {adaptiveStatus?.recommendations || 'Continúa con las predicciones'}
              </div>
            </div>
          </div>
        )}

        {/* Input Section */}
        <div className="bg-gradient-to-r from-gray-800 via-gray-900 to-gray-800 rounded-xl p-6 mb-8 shadow-2xl border border-yellow-600">
          <div className="flex items-center justify-center mb-4">
            <div className="w-3 h-3 bg-red-500 rounded-full mr-2 animate-pulse"></div>
            <h2 className="text-2xl font-semibold text-transparent bg-clip-text bg-gradient-to-r from-yellow-400 to-red-500">
              📝 Ingresa los últimos 20 números
            </h2>
            <div className="w-3 h-3 bg-green-500 rounded-full ml-2 animate-pulse"></div>
          </div>
          
          <div className="grid grid-cols-5 gap-3 mb-6">
            {numbers.map((number, index) => (
              <div key={index} className="relative">
                <input
                  type="number"
                  min="0"
                  max="36"
                  value={number}
                  onChange={(e) => handleNumberChange(index, e.target.value)}
                  className="w-full p-3 rounded-lg bg-gradient-to-br from-gray-700 to-gray-800 text-white text-center font-bold focus:ring-2 focus:ring-yellow-500 focus:outline-none border border-gray-600 transition-all duration-300 hover:border-yellow-500"
                  placeholder={`#${index + 1}`}
                />
                <span className="absolute -top-2 -right-2 bg-gradient-to-r from-yellow-500 to-red-500 text-white text-xs rounded-full w-6 h-6 flex items-center justify-center font-bold shadow-lg">
                  {index + 1}
                </span>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-4 justify-center">
            <button
              onClick={handleAnalyze}
              disabled={loading || (isPaused && !systemReactivated) || (tokens !== null && tokens <= 0)}
              key={`${buttonState}-${systemReactivated}`}
              className={`${
                (isPaused && !systemReactivated) || (tokens !== null && tokens <= 0)
                  ? 'bg-gray-600 cursor-not-allowed'
                  : 'bg-gradient-to-r from-green-600 to-blue-600 hover:from-green-700 hover:to-blue-700'
              } disabled:bg-gray-600 text-white px-8 py-3 rounded-xl font-semibold transition-all duration-300 flex items-center gap-2 shadow-lg hover:shadow-xl transform hover:scale-105`}
            >
              {tokens !== null && tokens <= 0
                ? <>🪙 Comprar tokens</>
                : loading
                  ? (<><div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>Analizando con IA...</>)
                  : (isPaused && !systemReactivated
                    ? <>🛑 Sistema en Pausa</>
                    : <>🚀 Analizar con IA</>
                  )
              }
            </button>
            
            <button
              onClick={fillRandom}
              className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white px-6 py-3 rounded-xl font-semibold transition-all duration-300 shadow-lg hover:shadow-xl transform hover:scale-105"
            >
              🎲 Números Aleatorios
            </button>
            
            <button
              onClick={clearNumbers}
              className="bg-gradient-to-r from-red-600 to-pink-600 hover:from-red-700 hover:to-pink-700 text-white px-6 py-3 rounded-xl font-semibold transition-all duration-300 shadow-lg hover:shadow-xl transform hover:scale-105"
            >
              🗑️ Limpiar
            </button>

            <button
              onClick={handleNewSession}
              disabled={loadingNewSession}
              className="bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 disabled:bg-gray-600 text-white px-6 py-3 rounded-xl font-semibold transition-all duration-300 shadow-lg hover:shadow-xl transform hover:scale-105 flex items-center gap-2"
            >
              {loadingNewSession ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                  Reiniciando...
                </>
              ) : (
                <>
                  🆕 Nueva Sesión
                </>
              )}
            </button>
          </div>

          {error && (
            <div className="mt-4 p-4 bg-gradient-to-r from-red-900 to-red-800 text-red-200 rounded-xl border border-red-600 shadow-lg">
              ⚠️ {error}
            </div>
          )}
        </div>

        {/* Prediction Results */}
        {(prediction || isPaused) && (
          <div className="bg-gradient-to-r from-gray-800 via-gray-900 to-gray-800 rounded-xl p-6 mb-8 shadow-2xl border border-green-600">
            <div className="flex items-center justify-center mb-6">
              <div className="w-3 h-3 bg-green-500 rounded-full mr-2 animate-pulse"></div>
              <h2 className="text-2xl font-semibold text-transparent bg-clip-text bg-gradient-to-r from-green-400 to-blue-500">
                {isPaused ? '👁️ Modo Observación' : '🎯 Predicción de IA'}
              </h2>
              <div className="w-3 h-3 bg-blue-500 rounded-full ml-2 animate-pulse"></div>
            </div>
            
            {/* Main Prediction - Only show if not paused */}
            {prediction && !isPaused && (
              <div className="bg-gradient-to-r from-green-900 via-emerald-900 to-blue-900 rounded-xl p-6 mb-6 shadow-xl border border-yellow-500">
                <div className="text-center">
                  <h3 className="text-xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-yellow-400 to-white mb-4">
                    💎 {gameMode === 'highs_lows' ? 'PREDICCIÓN ÓPTIMA' :
                         gameMode === 'color' ? 'COLOR RECOMENDADO' :
                         gameMode === 'dobles' ? 'PRÓXIMOS 8 DOBLES' : 'COLUMNAS RECOMENDADAS'} 💎
                  </h3>
                  <div className="flex justify-center gap-4 mb-4">
                    {gameMode === 'highs_lows' ? (
                      // Single prediction for highs/lows
                      <div className={`${getGroupColor(prediction?.predicted_columns?.[0] || 1)} rounded-xl p-8 text-white font-bold text-3xl min-w-[200px] shadow-xl transform hover:scale-105 transition-all duration-300 border-4 border-yellow-400`}>
                        <div className="text-center">
                          <div className="text-lg opacity-75 mb-2">🎯 PREDICCIÓN ÚNICA</div>
                          <div className="text-4xl font-black">{getGroupName(prediction?.predicted_columns?.[0] || 1)}</div>
                          <div className="text-sm opacity-75 mt-2">
                            {(prediction?.predicted_columns?.[0] || 1) === 1 ? '1-18' : '19-36'}
                          </div>
                        </div>
                      </div>
                    ) : gameMode === 'color' ? (
                      // Single prediction for color
                      <div className={`${getGroupColor(prediction?.predicted_columns?.[0] || 1)} rounded-xl p-8 text-white font-bold text-3xl min-w-[200px] shadow-xl transform hover:scale-105 transition-all duration-300 border-4 border-yellow-400`}>
                        <div className="text-center">
                          <div className="text-lg opacity-75 mb-2">🎨 COLOR ÓPTIMO</div>
                          <div className="text-4xl font-black">{getGroupName(prediction?.predicted_columns?.[0] || 1)}</div>
                          <div className="text-sm opacity-75 mt-2">
                            {(prediction?.predicted_columns?.[0] || 1) === 1 ? 'Números rojos' : 'Números negros'}
                          </div>
                        </div>
                      </div>
                    ) : gameMode === 'dobles' ? (
                      // Multiple predictions for dobles (8 pairs with specific numbers)
                      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3 max-w-6xl mx-auto">
                        {/* Check if we have prediction_pairs from backend */}
                        {prediction?.ai_analysis?.splits_analysis?.prediction_pairs ? (
                          prediction.ai_analysis.splits_analysis.prediction_pairs.map((pair, index) => (
                            <div key={index} className={`${getGroupColor(index + 1)} rounded-xl p-3 text-white font-bold text-center shadow-xl transform hover:scale-105 transition-all duration-300 border-2 border-yellow-400`}>
                              <div className="text-xs opacity-75 mb-1">#{index + 1}</div>
                              <div className="text-lg font-black">
                                {pair.numbers ? `${pair.numbers[0]}/${pair.numbers[1]}` : 'Par'}
                              </div>
                              <div className="text-xs opacity-75 mt-1">
                                {pair.type === 'block' ? 'BLOQUE' : 
                                 pair.type === 'hottest' ? 'CALIENTE' : 
                                 pair.type === 'rebote' ? 'REBOTE' : 
                                 pair.type === 'normal' ? 'NORMAL' : 'PAR'}
                              </div>
                            </div>
                          ))
                        ) : (
                          // Fallback: show numbers as individual if prediction_pairs not available
                          (prediction?.predicted_columns || []).slice(0, 8).map((number, index) => (
                            <div key={index} className={`${getGroupColor(number)} rounded-xl p-3 text-white font-bold text-center shadow-xl transform hover:scale-105 transition-all duration-300 border-2 border-yellow-400`}>
                              <div className="text-xs opacity-75 mb-1">#{index + 1}</div>
                              <div className="text-lg font-black">{number}</div>
                              <div className="text-xs opacity-75 mt-1">NÚMERO</div>
                            </div>
                          ))
                        )}
                      </div>
                    ) : (
                      // Multiple predictions for columns
                      (prediction?.predicted_columns || []).map((col, index) => (
                        <div key={index} className={`${getGroupColor(col)} rounded-xl p-6 text-white font-bold text-2xl min-w-[100px] shadow-xl transform hover:scale-105 transition-all duration-300 border-2 border-yellow-400`}>
                          <div className="text-center">
                            <div className="text-sm opacity-75">Columna</div>
                            <div className="text-3xl">{col}</div>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                  <div className="grid grid-cols-2 gap-4 text-lg">
                    <div className="bg-black bg-opacity-30 rounded-lg p-3 border border-yellow-500">
                      <span className="text-gray-300">Confianza: </span>
                      <span className={`font-bold text-xl ${getConfidenceColor(prediction.confidence_level)}`}>
                        {(prediction.confidence_level || 0).toFixed(1)}%
                      </span>
                    </div>
                    <div className="bg-black bg-opacity-30 rounded-lg p-3 border border-green-500">
                      <span className="text-gray-300">Consenso IA: </span>
                      <span className="font-bold text-green-400 text-xl">
                        {(prediction.consensus_score || 0).toFixed(1)}%
                      </span>
                    </div>
                  </div>

                  {/* 🚀 NEW: Adaptive Information Display */}
                  {prediction.system_mode && prediction.system_mode !== 'normal' && (
                    <div className="mt-4 bg-black bg-opacity-50 rounded-lg p-3 border border-purple-500">
                      <div className="text-purple-300 text-sm mb-1">
                        🧠 Modo Adaptativo: <span className="font-bold text-white">{(prediction?.system_mode || 'normal').toUpperCase()}</span>
                      </div>
                      {prediction.adaptation_message && (
                        <div className="text-purple-200 text-xs">
                          {prediction.adaptation_message}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Hot Streak in Prediction */}
                  {prediction?.hot_streak_detected && (
                    <div className="mt-4 bg-gradient-to-r from-orange-900 to-red-900 rounded-lg p-3 border-2 border-orange-500">
                      <div className="text-orange-200 text-sm">
                        🔥 <strong>RACHA DETECTADA:</strong> {prediction?.hot_streak_detected?.group_name || getGroupName(prediction?.hot_streak_detected?.hot_group || 1, gameMode)} 
                        ({prediction?.hot_streak_detected?.appearances || 0}/{prediction?.hot_streak_detected?.in_last || 0} apariciones)
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Unified Number Update & Result Recording - ALWAYS SHOW */}
            <div className="bg-gradient-to-r from-blue-900 via-indigo-900 to-purple-900 rounded-xl p-6 mb-6 border-2 border-blue-500 shadow-xl">
              <div className="flex items-center justify-center mb-4">
                <div className="w-3 h-3 bg-blue-500 rounded-full mr-2 animate-pulse"></div>
                <h4 className="text-lg font-semibold text-transparent bg-clip-text bg-gradient-to-r from-blue-200 to-purple-200">
                  {isPausedForCurrentMode ? '👁️ Ingresa Número para Observar' : '🎯 Ingresa el Número que Cayó'}
                </h4>
                <div className="w-3 h-3 bg-purple-500 rounded-full ml-2 animate-pulse"></div>
              </div>
              
              {showResultInput ? (
                <p className="text-blue-200 text-sm mb-4 text-center bg-black bg-opacity-30 rounded-lg p-3">
                  🎰 <strong>Acción Unificada:</strong> Al ingresar el número automáticamente se evaluará la predicción 
                  anterior Y se generará una nueva predicción con los datos actualizados
                </p>
              ) : (
                <p className="text-blue-200 text-sm mb-4 text-center bg-black bg-opacity-30 rounded-lg p-3">
                  🔄 <strong>Continuar Análisis:</strong> Ingresa el siguiente número para actualizar la secuencia 
                  y generar una nueva predicción
                </p>
              )}
              
              <div className="flex flex-col sm:flex-row gap-4 items-end">
                <div className="flex-1">
                  <label className="block text-sm font-medium text-blue-200 mb-2">
                    🎲 Número que cayó en la ruleta (0-36):
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="36"
                    value={newNumber}
                    onChange={(e) => setNewNumber(e.target.value)}
                    className="w-full p-4 rounded-xl bg-gradient-to-r from-blue-800 to-purple-800 bg-opacity-50 text-white text-center font-bold text-xl focus:ring-2 focus:ring-blue-400 focus:outline-none border-2 border-blue-600 transition-all duration-300"
                    placeholder="Ej: 23"
                  />
                </div>
                <button
                  onClick={handleUnifiedUpdate}
                  disabled={loadingUpdate}
                  className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 disabled:bg-gray-600 text-white px-8 py-4 rounded-xl font-semibold transition-all duration-300 flex items-center gap-2 whitespace-nowrap shadow-lg hover:shadow-xl transform hover:scale-105"
                >
                  {loadingUpdate ? (
                    <>
                      <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                      Procesando...
                    </>
                  ) : isPausedForCurrentMode ? (
                    <>
                      👁️ Observar & Continuar
                    </>
                  ) : (
                    <>
                      🚀 Registrar & Continuar
                    </>
                  )}
                </button>
              </div>
              
              <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-3 text-xs text-blue-300">
                {isPausedForCurrentMode ? (
                  <>
                    <div className="bg-black bg-opacity-30 rounded-lg p-3">
                      <strong>👁️ Modo Observación:</strong> Solo registra números sin hacer predicciones
                    </div>
                    <div className="bg-black bg-opacity-30 rounded-lg p-3">
                      <strong>⏳ Contador:</strong> {pauseCountdown > 0 ? `${pauseCountdown} números para reactivar` : 'Listo para predecir'}
                    </div>
                  </>
                ) : showResultInput ? (
                  <>
                    <div className="bg-black bg-opacity-30 rounded-lg p-3">
                      <strong>✅ Paso 1:</strong> Evalúa si la predicción anterior fue correcta
                    </div>
                    <div className="bg-black bg-opacity-30 rounded-lg p-3">
                      <strong>🔄 Paso 2:</strong> Actualiza números y genera nueva predicción
                    </div>
                  </>
                ) : (
                  <>
                    <div className="bg-black bg-opacity-30 rounded-lg p-3">
                      <strong>🔄 Paso 1:</strong> Actualiza la secuencia de números
                    </div>
                    <div className="bg-black bg-opacity-30 rounded-lg p-3">
                      <strong>🎯 Paso 2:</strong> Genera nueva predicción automáticamente
                    </div>
                  </>
                )}
              </div>
            </div>

            {/* Current Numbers Display - ALWAYS SHOW */}
            <div className="bg-gray-700 rounded-lg p-4 mb-6">
              <h4 className="font-semibold text-white mb-3">📈 Números Actuales en Análisis</h4>
              <div className="grid grid-cols-10 gap-1">
                {numbers.map((number, index) => (
                  <div 
                    key={index} 
                    className={`p-2 rounded text-center text-xs font-bold ${
                      number === '' 
                        ? 'bg-gray-600 text-gray-400' 
                        : index === 0 
                          ? 'bg-red-600 text-white animate-pulse' 
                          : index === 19
                            ? 'bg-green-600 text-white'
                            : 'bg-blue-600 text-white'
                    }`}
                  >
                    {number || '—'}
                  </div>
                ))}
              </div>
              <div className="flex justify-between text-xs text-gray-400 mt-2">
                <span>← Más antiguo (se elimina)</span>
                <span>Más reciente (se agrega) →</span>
              </div>
            </div>

            {/* Recent Updates - ALWAYS SHOW */}
              <div className="bg-gray-700 rounded-lg p-4 mb-6">
                <h4 className="font-semibold text-white mb-3">📋 Últimas Actualizaciones</h4>
                <div className="space-y-2">
                  {recentUpdates.map((update, index) => (
                    <div key={index} className="flex justify-between items-center bg-gray-600 rounded p-3 text-sm">
                      <span className="text-white">
                        Número <span className="font-bold text-yellow-400">{update.number}</span>
                        {update.group !== 0 && (
                          <span className={`ml-2 px-2 py-1 rounded text-xs ${getGroupColor(update.group)} text-white`}>
                            {update.groupName || getGroupName(update.group)}
                          </span>
                        )}
                        {update.group === 0 && (
                          <span className="ml-2 px-2 py-1 rounded text-xs bg-gray-500 text-white">
                            Cero
                          </span>
                        )}
                      </span>
                      <span className="text-gray-300 text-xs">{update.time}</span>
                    </div>
                  ))}
                </div>
              </div>
            )

            {/* Column Analysis - Show if prediction exists OR show basic info */}
            {(prediction || numbers.some(n => n !== '')) && (
              <div className="grid md:grid-cols-2 gap-6 mb-6">
                <div className="bg-gray-700 rounded-lg p-4">
                  <h4 className="font-semibold text-white mb-3">
                    📊 Frecuencia por {gameMode === 'highs_lows' ? 'Grupo' : 'Columna'}
                  </h4>
                  <div className="space-y-2">
                    {gameMode === 'highs_lows' ? (
                      // Highs/Lows frequency display
                      [1, 2].map(group => (
                        <div key={group} className="flex justify-between items-center">
                          <span className="text-gray-300">{getGroupName(group)}:</span>
                          <div className="flex items-center gap-2">
                            <span className="text-white font-bold">
                              {prediction ? 
                                prediction?.column_frequencies?.counts?.[group] :
                                numbers.filter(n => n !== '' && getGroupForNumber(parseInt(n)) === group).length
                              }
                            </span>
                            <span className="text-gray-400">
                              ({prediction ? 
                                (prediction.column_frequencies?.percentages?.[group] || 0).toFixed(1) :
                                ((numbers.filter(n => n !== '' && getGroupForNumber(parseInt(n)) === group).length / numbers.filter(n => n !== '').length) * 100 || 0).toFixed(1)
                              }%)
                            </span>
                          </div>
                        </div>
                      ))
                    ) : (
                      // Columns frequency display
                      [1, 2, 3].map(col => (
                        <div key={col} className="flex justify-between items-center">
                          <span className="text-gray-300">Columna {col}:</span>
                          <div className="flex items-center gap-2">
                            <span className="text-white font-bold">
                              {prediction ? 
                                prediction?.column_frequencies?.counts?.[col] :
                                numbers.filter(n => n !== '' && getGroupForNumber(parseInt(n)) === col).length
                              }
                            </span>
                            <span className="text-gray-400">
                              ({prediction ? 
                                (prediction.column_frequencies?.percentages?.[col] || 0).toFixed(1) :
                                ((numbers.filter(n => n !== '' && getGroupForNumber(parseInt(n)) === col).length / numbers.filter(n => n !== '').length) * 100 || 0).toFixed(1)
                              }%)
                            </span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <div className="bg-gray-700 rounded-lg p-4">
                  <h4 className="font-semibold text-white mb-3">🔍 Análisis de Tendencias</h4>
                  <div className="space-y-2 text-sm">
                    {prediction ? (
                      <>
                        <div className="flex justify-between">
                          <span className="text-gray-300">Racha máxima:</span>
                          <span className="text-white font-bold">{prediction?.trend_analysis?.max_streak || 0}</span>
                        </div>
                        <div className="text-gray-300">Gaps actuales:</div>
                        {gameMode === 'highs_lows' ? (
                          // Highs/Lows gaps
                          [1, 2].map(group => (
                            <div key={group} className="flex justify-between pl-4">
                              <span className="text-gray-400">{getGroupName(group)}:</span>
                              <span className="text-white">{prediction?.trend_analysis?.current_gaps?.[group] || 0}</span>
                            </div>
                          ))
                        ) : (
                          // Columns gaps
                          [1, 2, 3].map(col => (
                            <div key={col} className="flex justify-between pl-4">
                              <span className="text-gray-400">Col {col}:</span>
                              <span className="text-white">{prediction?.trend_analysis?.current_gaps?.[col] || 0}</span>
                            </div>
                          ))
                        )}
                      </>
                    ) : (
                      <div className="text-gray-400 text-center py-4">
                        {isPaused ? 
                          'Análisis de tendencias disponible después de la pausa' :
                          'Haz una predicción para ver análisis de tendencias'
                        }
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* AI Analysis Details - Enhanced with quality indicators */}
            {prediction && prediction.ai_analysis && (
              <div className="bg-gray-700 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="font-semibold text-white">🤖 Análisis de IA</h4>
                  {/* Quality Indicator */}
                  {gameMode === 'dobles' && prediction.ai_analysis.prediction_quality && (
                    <div className={`px-3 py-1 rounded-full text-xs font-bold ${
                      prediction.ai_analysis.prediction_quality === 'HIGH' 
                        ? 'bg-green-600 text-white' 
                        : prediction.ai_analysis.prediction_quality === 'MEDIUM'
                        ? 'bg-yellow-600 text-white'
                        : 'bg-red-600 text-white'
                    }`}>
                      {prediction.ai_analysis.prediction_quality === 'HIGH' 
                        ? '⭐ ALTA CALIDAD' 
                        : prediction.ai_analysis.prediction_quality === 'MEDIUM'
                        ? '🔶 CALIDAD MEDIA'
                        : '🛑 OMITIDA'
                      }
                    </div>
                  )}
                </div>
                
                <div className="space-y-2 text-sm">
                  <div>
                    <span className="text-gray-300">Razonamiento: </span>
                    <span className={`${
                      prediction?.ai_analysis?.reasoning?.includes('🔥') 
                        ? 'text-orange-400 font-bold' 
                        : prediction?.ai_analysis?.reasoning?.includes('⭐')
                        ? 'text-green-400 font-semibold'
                        : prediction?.ai_analysis?.reasoning?.includes('🛑')
                        ? 'text-red-400'
                        : 'text-white'
                    }`}>
                      {prediction?.ai_analysis?.reasoning || 'Análisis no disponible'}
                    </span>
                  </div>
                  
                  {/* Show quality metrics for dobles mode */}
                  {gameMode === 'dobles' && prediction.ai_analysis.enhancement_details?.quality_metrics && (
                    <div className="mt-3 p-3 bg-gray-800 rounded-lg">
                      <div className="text-yellow-400 text-xs font-bold mb-2">📊 MÉTRICAS DE CALIDAD</div>
                      <div className="grid grid-cols-2 gap-2 text-xs">
                        <div>
                          <span className="text-gray-400">Splits premium:</span>
                          <span className="text-white ml-2">
                            {prediction.ai_analysis.enhancement_details.quality_metrics.high_quality_count || 0}
                          </span>
                        </div>
                        <div>
                          <span className="text-gray-400">Heat promedio:</span>
                          <span className="text-white ml-2">
                            {prediction.ai_analysis.enhancement_details.quality_metrics.avg_heat_top_4?.toFixed(1) || '0.0'}
                          </span>
                        </div>
                        {prediction.ai_analysis.enhancement_details.quality_metrics.super_racha_detected && (
                          <div className="col-span-2">
                            <span className="text-orange-400 font-bold">🔥 SUPER RACHA ACTIVA</span>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                  
                  <div>
                    <span className="text-gray-300">Evaluación de riesgo: </span>
                    <span className="text-yellow-400 font-semibold">{prediction?.ai_analysis?.risk_assessment || 'normal'}</span>
                  </div>
                  <div>
                    <span className="text-gray-300">Ventaja estadística estimada: </span>
                    <span className="text-green-400 font-semibold">{prediction?.ai_analysis?.statistical_edge || '70-95%'}</span>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Session Summary */}
        {sessionSummary && sessionSummary.session_active && (
          <div className="bg-gradient-to-r from-purple-800 via-indigo-900 to-blue-800 rounded-xl p-6 mb-8 shadow-2xl border-2 border-purple-500">
            <div className="flex items-center justify-center mb-6">
              <div className="w-3 h-3 bg-purple-500 rounded-full mr-2 animate-pulse"></div>
              <h2 className="text-2xl font-semibold text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-pink-500">
                🎮 Sesión Actual
              </h2>
              <div className="w-3 h-3 bg-pink-500 rounded-full ml-2 animate-pulse"></div>
            </div>
            
            {/* Session Stats Grid */}
            <div className="grid md:grid-cols-4 gap-4 mb-6">
              <div className="bg-gradient-to-r from-green-900 to-emerald-900 rounded-lg p-4 text-center border border-green-600">
                <h3 className="text-sm font-semibold text-green-300 mb-2">Predicciones</h3>
                <div className="text-2xl font-bold text-white">{sessionSummary.total_predictions}</div>
              </div>
              
              <div className="bg-gradient-to-r from-emerald-900 to-teal-900 rounded-lg p-4 text-center border border-emerald-600">
                <h3 className="text-sm font-semibold text-emerald-300 mb-2">Aciertos</h3>
                <div className="text-2xl font-bold text-green-400">{sessionSummary.wins}</div>
              </div>
              
              <div className="bg-gradient-to-r from-red-900 to-pink-900 rounded-lg p-4 text-center border border-red-600">
                <h3 className="text-sm font-semibold text-red-300 mb-2">Fallos</h3>
                <div className="text-2xl font-bold text-red-400">{sessionSummary.losses}</div>
              </div>
              
              <div className="bg-gradient-to-r from-yellow-900 to-orange-900 rounded-lg p-4 text-center border border-yellow-600">
                <h3 className="text-sm font-semibold text-yellow-300 mb-2">% Acierto</h3>
                <div className={`text-2xl font-bold ${
                  sessionSummary.win_rate >= 50 ? 'text-green-400' : 
                  sessionSummary.win_rate >= 40 ? 'text-yellow-400' : 'text-red-400'
                }`}>
                  {sessionSummary.win_rate}%
                </div>
              </div>
            </div>
            
            {/* Net Result */}
            <div className="bg-black bg-opacity-40 rounded-xl p-6 border-2 border-yellow-500">
              <div className="text-center">
                <h3 className="text-lg font-semibold text-yellow-300 mb-3">💰 Resultado Neto de la Sesión</h3>
                <div className="flex items-center justify-center gap-4">
                  <div className={`text-4xl font-bold ${
                    sessionSummary.net_result > 0 ? 'text-green-400' : 
                    sessionSummary.net_result < 0 ? 'text-red-400' : 'text-gray-400'
                  }`}>
                    {sessionSummary.net_result > 0 ? '+' : ''}{sessionSummary.net_result} unidades
                  </div>
                  <div className="text-2xl">
                    {sessionSummary.net_result > 0 ? '📈' : 
                     sessionSummary.net_result < 0 ? '📉' : '➖'}
                  </div>
                </div>
                <div className="text-sm text-gray-400 mt-2">
                  Cálculo: Aciertos (+2) - Fallos (-1) = {sessionSummary.wins} × 2 - {sessionSummary.losses} × 1
                </div>
                {sessionSummary.session_start && (
                  <div className="text-xs text-gray-500 mt-2">
                    Sesión iniciada: {new Date(sessionSummary.session_start).toLocaleString()}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Statistics Section */}
        {stats && (
          <div className="bg-gray-800 rounded-lg p-6 mb-8 shadow-xl">
            <h2 className="text-2xl font-semibold text-white mb-6">
              📈 Estadísticas de Efectividad
            </h2>
            
            {/* Overall Stats */}
            <div className="grid md:grid-cols-3 gap-6 mb-6">
              <div className="bg-gradient-to-r from-blue-900 to-purple-900 rounded-lg p-4 text-center">
                <h3 className="text-lg font-semibold text-white mb-2">Total Predicciones</h3>
                <div className="text-3xl font-bold text-blue-300">{stats.total_predictions}</div>
              </div>
              
              <div className="bg-gradient-to-r from-green-900 to-teal-900 rounded-lg p-4 text-center">
                <h3 className="text-lg font-semibold text-white mb-2">Predicciones Correctas</h3>
                <div className="text-3xl font-bold text-green-300">{stats.correct_predictions}</div>
              </div>
              
              <div className="bg-gradient-to-r from-orange-900 to-red-900 rounded-lg p-4 text-center">
                <h3 className="text-lg font-semibold text-white mb-2">% Efectividad</h3>
                <div className={`text-3xl font-bold ${
                  stats.accuracy_percentage >= 50 ? 'text-green-300' : 
                  stats.accuracy_percentage >= 40 ? 'text-yellow-300' : 'text-red-300'
                }`}>
                  {stats.accuracy_percentage}%
                </div>
              </div>
            </div>
            
            {/* Confidence vs Accuracy */}
            <div className="mb-6">
              <h3 className="text-lg font-semibold text-white mb-4">
                🎯 Confianza vs Efectividad
              </h3>
              <div className="grid md:grid-cols-5 gap-4">
                {stats.confidence_accuracy && Object.entries(stats.confidence_accuracy).map(([range, data]) => (
                  <div key={range} className="bg-gray-700 rounded-lg p-4 text-center">
                    <h4 className="text-sm font-semibold text-gray-300 mb-2">
                      {range}% Confianza
                    </h4>
                    <div className="text-xl font-bold text-white">
                      {data.accuracy}%
                    </div>
                    <div className="text-xs text-gray-400 mt-1">
                      {data.correct}/{data.total} predicciones
                    </div>
                  </div>
                ))}
              </div>
            </div>
            
            {/* Recent Results */}
            <div>
              <h3 className="text-lg font-semibold text-white mb-4">
                📋 Historial Reciente
              </h3>
              <div className="bg-gray-700 rounded-lg p-4">
                <div className="space-y-2">
                  {stats.recent_results && stats.recent_results.map((result, index) => (
                    <div key={index} className="flex justify-between items-center bg-gray-600 rounded p-3">
                      <div className="flex items-center">
                        <span className={`mr-3 text-xl ${result.was_correct ? 'text-green-400' : 'text-red-400'}`}>
                          {result.was_correct ? '✅' : '❌'}
                        </span>
                        <span className="text-white">
                          Número <span className="font-bold text-yellow-400">{result.actual_number}</span>
                          <span className={`ml-2 px-2 py-1 rounded text-xs ${getGroupColor(result.actual_column, result.game_mode)} text-white`}>
                            {getGroupName(result.actual_column, result.game_mode)}
                          </span>
                        </span>
                      </div>
                      <div className="text-gray-300 text-xs">
                        {new Date(result.timestamp).toLocaleString()}
                      </div>
                    </div>
                  ))}
                  
                  {(!stats.recent_results || stats.recent_results.length === 0) && (
                    <div className="text-gray-400 text-center py-4">
                      No hay resultados recientes
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}
        
        {/* Footer */}
        <div className="text-center text-gray-500 text-sm py-8">
          <p>🎲 AI Roulette Predictor Pro - Sistema de Predicción Avanzado</p>
          <p className="mt-2">Desarrollado con tecnología de IA multimodal</p>
        </div>
      </div>
      
      {/* 🚀 NOTIFICATION SYSTEM - Fixed positioning */}
      <div className="fixed top-4 right-4 z-50 space-y-2">
        {notifications.map((notification) => (
          <div
            key={notification.id}
            className={`p-4 rounded-lg shadow-lg border-2 max-w-md transform transition-all duration-300 ${
              notification.type === 'success' ? 'bg-green-800 border-green-500 text-green-200' :
              notification.type === 'error' ? 'bg-red-800 border-red-500 text-red-200' :
              notification.type === 'info' ? 'bg-blue-800 border-blue-500 text-blue-200' :
              'bg-yellow-800 border-yellow-500 text-yellow-200'
            }`}
          >
            <div className="flex items-start gap-3">
              <span className="text-2xl flex-shrink-0">
                {notification.type === 'success' ? '🎉' :
                 notification.type === 'error' ? '❌' :
                 notification.type === 'info' ? '🎯' :
                 '⚠️'}
              </span>
              <div className="flex-1">
                <div className="font-bold text-lg">{notification.title}</div>
                <div className="text-sm opacity-90">{notification.message}</div>
              </div>
              <button
                onClick={() => removeNotification(notification.id)}
                className="text-xl opacity-70 hover:opacity-100 flex-shrink-0"
              >
                ×
              </button>
            </div>
          </div>
        ))}
      </div>

      {userUid && (
  <div className="w-full bg-black bg-opacity-80 text-yellow-400 text-xl font-bold text-center py-3 shadow-lg fixed top-0 left-0 z-50">
    Tokens: {tokens !== null ? tokens : '...'}
  </div>
)}
<div style={{ marginTop: userUid ? 60 : 0 }}>
  {/* ...resto de tu app... */}
</div>
    </div>
  );
}

export default App;