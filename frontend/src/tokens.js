import React, { useState } from "react";

// Simulación de paquetes de tokens
const PACKAGES = [
  { id: 1, tokens: 10, price: 2.99, best: false },
  { id: 2, tokens: 25, price: 6.99, best: true },
  { id: 3, tokens: 50, price: 12.99, best: false },
  { id: 4, tokens: 100, price: 22.99, best: false },
];

export default function Tokens() {
  const [selected, setSelected] = useState(PACKAGES[1]);
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  // Simula compra (reemplaza por integración real con tu backend/pasarela)
  const handleBuy = async () => {
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      // Aquí iría la integración real con Stripe, MercadoPago, etc.
      await new Promise((res) => setTimeout(res, 1800));
      setSuccess(`¡Compra exitosa! Se han agregado ${selected.tokens} tokens a tu cuenta.`);
    } catch (e) {
      setError("Ocurrió un error al procesar el pago. Intenta nuevamente.");
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-yellow-100 via-yellow-300 to-orange-200 p-6">
      <div className="bg-white rounded-3xl shadow-2xl p-10 max-w-lg w-full border-4 border-yellow-400 relative">
        <div className="absolute -top-10 left-1/2 -translate-x-1/2">
          <span className="text-6xl">🪙</span>
        </div>
        <h1 className="text-3xl font-extrabold text-yellow-700 text-center mb-2 mt-4">Comprar Tokens</h1>
        <p className="text-center text-gray-600 mb-6">
          Los tokens te permiten seguir usando las predicciones avanzadas de IA. Elige un paquete:
        </p>
        <div className="grid grid-cols-1 gap-4 mb-8">
          {PACKAGES.map((pkg) => (
            <button
              key={pkg.id}
              onClick={() => setSelected(pkg)}
              className={`flex items-center justify-between px-6 py-4 rounded-2xl border-2 transition-all duration-200 shadow-lg ${
                selected.id === pkg.id
                  ? "border-yellow-500 bg-yellow-100 scale-105"
                  : "border-gray-200 bg-white hover:bg-yellow-50"
              }`}
            >
              <div className="flex items-center gap-3">
                <span className="text-3xl">🪙</span>
                <span className="font-bold text-lg text-yellow-800">{pkg.tokens} tokens</span>
                {pkg.best && (
                  <span className="ml-2 px-2 py-1 rounded-full bg-yellow-400 text-xs font-bold text-white shadow">
                    Mejor valor
                  </span>
                )}
              </div>
              <div className="text-xl font-bold text-yellow-700">${pkg.price.toFixed(2)}</div>
            </button>
          ))}
        </div>
        <button
          onClick={handleBuy}
          disabled={loading}
          className="w-full py-4 rounded-xl bg-gradient-to-r from-yellow-400 to-orange-400 text-white font-bold text-lg shadow-xl hover:from-yellow-500 hover:to-orange-500 transition-all duration-200 flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <span className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></span>
              Procesando...
            </>
          ) : (
            <>
              <span>💳</span> Comprar {selected.tokens} tokens por ${selected.price.toFixed(2)}
            </>
          )}
        </button>
        {success && (
          <div className="mt-6 p-4 bg-green-100 text-green-700 rounded-xl text-center font-bold shadow">
            {success}
          </div>
        )}
        {error && (
          <div className="mt-6 p-4 bg-red-100 text-red-700 rounded-xl text-center font-bold shadow">
            {error}
          </div>
        )}
        <div className="mt-8 text-center text-gray-500 text-xs">
          <p>¿Dudas o problemas? <a href="mailto:soporte@jugadaperfecta.com" className="underline text-yellow-700">Contáctanos</a></p>
          <p className="mt-2">Tus pagos son procesados de forma segura.</p>
        </div>
      </div>
    </div>
  );
}