import React from "react";
import { useNavigate } from "react-router-dom";

export default function Home({ onLogin, onRegister }) {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-black via-red-900 to-yellow-900 relative overflow-hidden">
      {/* Fondo animado de casino */}
      <div className="absolute inset-0 opacity-25 bg-cover bg-center z-0 animate-pulse"
        style={{
          backgroundImage: `url('https://images.pexels.com/photos/3279695/pexels-photo-3279695.jpeg')`
        }}
      ></div>

      {/* Chips flotantes y luces */}
      <img
        src="https://images.unsplash.com/photo-1636583134257-b8a45fe61a83?auto=format&fit=crop&w=200&q=80"
        alt="Chip"
        className="absolute top-10 left-10 w-24 h-24 rounded-full opacity-30 animate-bounce"
        style={{ animationDuration: "3s" }}
      />
      <img
        src="https://images.unsplash.com/photo-1542145177-4dc9b8029711?auto=format&fit=crop&w=200&q=80"
        alt="Chip"
        className="absolute top-32 right-16 w-20 h-20 rounded-full opacity-20 animate-bounce"
        style={{ animationDuration: "2.5s" }}
      />
      <div className="absolute left-1/2 top-0 -translate-x-1/2 w-96 h-96 pointer-events-none z-0">
        <div className="absolute w-full h-full rounded-full bg-yellow-400 opacity-10 blur-3xl animate-pulse"></div>
        <div className="absolute w-2/3 h-2/3 left-1/6 top-1/6 rounded-full bg-pink-500 opacity-10 blur-2xl animate-pulse"></div>
      </div>
      {/* Luces de casino */}
      <div className="absolute bottom-0 left-0 w-full h-32 bg-gradient-to-t from-yellow-900 via-transparent to-transparent opacity-40 pointer-events-none"></div>
      <div className="absolute top-0 left-0 w-full h-20 bg-gradient-to-b from-yellow-400 via-transparent to-transparent opacity-10 pointer-events-none"></div>

      {/* Logo y título */}
      <div className="z-10 flex flex-col items-center">
        <div className="relative mb-6">
          <img
            src="https://images.pexels.com/photos/7594195/pexels-photo-7594195.jpeg"
            alt="Roulette"
            className="w-36 h-36 rounded-full border-8 border-yellow-400 shadow-2xl animate-spin-slow"
            style={{ animationDuration: "12s" }}
          />
          {/* Efecto de brillo */}
          <div className="absolute inset-0 rounded-full border-4 border-yellow-300 opacity-40 blur-lg pointer-events-none animate-glow"></div>
          <div className="absolute inset-0 rounded-full border-2 border-pink-400 opacity-20 blur-md pointer-events-none animate-glow2"></div>
        </div>
        <h1 className="text-5xl md:text-7xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-yellow-400 via-red-500 to-pink-500 mb-4 drop-shadow-lg text-center tracking-tight animate-title-glow">
          Jugada Perfecta
        </h1>
        <p className="text-2xl md:text-3xl text-yellow-200 font-semibold mb-2 text-center drop-shadow">
          🎲 Predicción avanzada de ruleta con IA multimodal
        </p>
        <p className="text-lg text-gray-200 mb-8 text-center max-w-2xl">
          Vive la experiencia de casino más inteligente. Analiza, predice y gana con nuestro sistema adaptativo potenciado por inteligencia artificial.<br />
          <span className="text-yellow-300 font-bold">¡El futuro del juego responsable está aquí!</span>
        </p>
        <div className="flex flex-wrap gap-6 justify-center mb-8">
          <button
            onClick={onLogin}
            className="px-10 py-4 rounded-2xl bg-gradient-to-r from-blue-600 to-purple-700 text-white font-bold text-xl shadow-xl hover:scale-105 hover:from-blue-700 hover:to-purple-800 transition-all duration-300 border-2 border-blue-400"
          >
            Iniciar Sesión
          </button>
          <button
            onClick={onRegister}
            className="px-10 py-4 rounded-2xl bg-gradient-to-r from-yellow-400 to-red-500 text-white font-bold text-xl shadow-xl hover:scale-105 hover:from-yellow-500 hover:to-red-600 transition-all duration-300 border-2 border-yellow-400"
          >
            Registrarse
          </button>
          <button
            onClick={() => navigate("/tokens")}
            className="px-10 py-4 rounded-2xl bg-gradient-to-r from-yellow-300 to-orange-500 text-yellow-900 font-extrabold text-xl shadow-xl border-2 border-yellow-500 hover:scale-105 hover:from-yellow-400 hover:to-orange-600 transition-all duration-300 flex items-center gap-2 animate-pulse-fast"
          >
            <span className="text-2xl">🪙</span> Comprar Tokens
          </button>
        </div>
        <div className="bg-black bg-opacity-70 rounded-2xl p-8 mt-6 shadow-2xl max-w-2xl text-center border-2 border-yellow-600">
          <h2 className="text-yellow-400 text-2xl font-bold mb-4 animate-glow">¿Cómo funciona?</h2>
          <ul className="text-gray-200 text-lg space-y-2">
            <li>🔍 Ingresa los últimos 20 números de la ruleta</li>
            <li>🤖 Recibe predicciones óptimas con IA</li>
            <li>🪙 Usa tokens para cada análisis avanzado</li>
            <li>📈 Mejora tus resultados con estadísticas y tendencias</li>
            <li>💡 Sistema adaptativo y aprendizaje automático</li>
          </ul>
        </div>
        <div className="mt-10 text-yellow-300 text-sm text-center font-mono tracking-wide drop-shadow">
          <p>Desarrollado  por winroulettia.</p>
          <p className="mt-2">© {new Date().getFullYear()} Jugada Perfecta. Todos los derechos reservados.</p>
        </div>
      </div>
      {/* Animaciones personalizadas */}
      <style>
        {`
          .animate-spin-slow {
            animation: spin 12s linear infinite;
          }
          @keyframes spin {
            0% { transform: rotate(0deg);}
            100% { transform: rotate(360deg);}
          }
          .animate-glow {
            animation: glow 2.5s ease-in-out infinite alternate;
          }
          @keyframes glow {
            from { box-shadow: 0 0 24px 8px #ffe06644, 0 0 0px 0 #fff0; }
            to   { box-shadow: 0 0 48px 16px #ffe066cc, 0 0 0px 0 #fff0; }
          }
          .animate-glow2 {
            animation: glow2 3.5s ease-in-out infinite alternate;
          }
          @keyframes glow2 {
            from { box-shadow: 0 0 12px 4px #f472b644, 0 0 0px 0 #fff0; }
            to   { box-shadow: 0 0 32px 12px #f472b6cc, 0 0 0px 0 #fff0; }
          }
          .animate-title-glow {
            animation: titleGlow 2.5s ease-in-out infinite alternate;
          }
          @keyframes titleGlow {
            from { text-shadow: 0 0 12px #ffe06699, 0 0 0px #fff0; }
            to   { text-shadow: 0 0 32px #ffe066cc, 0 0 0px #fff0; }
          }
          .animate-pulse-fast {
            animation: pulse 1.2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
          }
        `}
      </style>
    </div>
  );
}