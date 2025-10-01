import React, { useState } from "react";
import { auth } from "./firebase";
import {
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
} from "firebase/auth";
import { db } from "./firebase";
import { doc, setDoc, getDoc, updateDoc, deleteDoc, collection, query, where, getDocs } from "firebase/firestore";

export default function Auth({ onAuthSuccess }) {
  const [isLogin, setIsLogin] = useState(true);
  const [form, setForm] = useState({
    email: "",
    password: "",
    nombre: "",
    apellido: "",
    usuario: "",
    pais: "",
    edad: "",
    telefono: "",
    recibirPromos: false,
  });
  const [error, setError] = useState("");
  const [showCodigo, setShowCodigo] = useState(false);
  const [codigo, setCodigo] = useState("");
  const [userUidTemp, setUserUidTemp] = useState(null);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setForm({
      ...form,
      [name]: type === "checkbox" ? checked : value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      if (isLogin) {
        // Login normal
        const userCredential = await signInWithEmailAndPassword(
          auth,
          form.email,
          form.password
        );
        const userUid = userCredential.user.uid;
        const userDocRef = doc(db, "usuarios", userUid);
        const userDocSnap = await getDoc(userDocRef);

        if (userDocSnap.exists()) {
          const userData = userDocSnap.data();
          if (userData.referencia) {
            // Ya tiene referencia, acceso normal
            onAuthSuccess();
          } else {
            // No tiene referencia, pedir código
            setShowCodigo(true);
            setUserUidTemp(userUid);
          }
        } else {
          setError("Usuario no encontrado en la base de datos.");
        }
      } else {
        // Registro: solo guarda datos, sin tokens ni referencia
        const userCredential = await createUserWithEmailAndPassword(
          auth,
          form.email,
          form.password
        );
        await setDoc(doc(db, "usuarios", userCredential.user.uid), {
          nombre: form.nombre,
          apellido: form.apellido,
          usuario: form.usuario,
          pais: form.pais,
          edad: form.edad,
          telefono: form.telefono,
          recibirPromos: form.recibirPromos,
          email: form.email,
          creado: new Date(),
          // NO tokens, NO referencia
        });
        setIsLogin(true);
        setError("Registro exitoso. Ahora inicia sesión.");
      }
    } catch (err) {
      setError(err.message);
      console.error("Error en registro o Firestore:", err);
    }
  };

  // Maneja el canje de código de referencia
  const handleCodigoSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const codigosRef = collection(db, "codigos");
      const q = query(codigosRef, where("codigo", "==", codigo));
      const querySnapshot = await getDocs(q);

      if (querySnapshot.empty) {
        setError("Código inválido o ya canjeado.");
        return;
      }

      const codigoDoc = querySnapshot.docs[0];
      const codigoData = codigoDoc.data();
      const referencia = codigoData.referencia;
      let tokensToAdd = 0;
      if (referencia === 1) tokensToAdd = 1800;
      else if (referencia === 2) tokensToAdd = 700;
      else tokensToAdd = 0;

      // Actualiza el usuario con referencia, tokens y código canjeado
      const userDocRef = doc(db, "usuarios", userUidTemp);
      await updateDoc(userDocRef, {
        referencia,
        tokens: tokensToAdd,
        codigo_canjeado: codigo,
      });

      // Borra el código de la colección codigos
      await deleteDoc(codigoDoc.ref);

      // Permite el acceso
      onAuthSuccess();
    } catch (err) {
      setError("Error al canjear el código: " + err.message);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 via-red-900 to-black">
      {!showCodigo ? (
        <form
          onSubmit={handleSubmit}
          className="bg-gray-800 p-8 rounded-xl shadow-xl w-full max-w-sm"
        >
          <h2 className="text-2xl font-bold text-white mb-6 text-center">
            {isLogin ? "Iniciar Sesión" : "Registrarse"}
          </h2>
          {!isLogin && (
            <>
              <input
                type="text"
                name="nombre"
                placeholder="Nombre"
                value={form.nombre}
                onChange={handleChange}
                required
                className="w-full mb-2 p-3 rounded bg-gray-700 text-white"
              />
              <input
                type="text"
                name="apellido"
                placeholder="Apellido"
                value={form.apellido}
                onChange={handleChange}
                required
                className="w-full mb-2 p-3 rounded bg-gray-700 text-white"
              />
              <input
                type="text"
                name="usuario"
                placeholder="Usuario"
                value={form.usuario}
                onChange={handleChange}
                required
                className="w-full mb-2 p-3 rounded bg-gray-700 text-white"
              />
              <input
                type="text"
                name="pais"
                placeholder="País"
                value={form.pais}
                onChange={handleChange}
                required
                className="w-full mb-2 p-3 rounded bg-gray-700 text-white"
              />
              <input
                type="text"
                name="edad"
                placeholder="Edad"
                value={form.edad}
                onChange={handleChange}
                required
                className="w-full mb-2 p-3 rounded bg-gray-700 text-white"
              />
              <input
                type="text"
                name="telefono"
                placeholder="Teléfono"
                value={form.telefono}
                onChange={handleChange}
                required
                className="w-full mb-2 p-3 rounded bg-gray-700 text-white"
              />
              <label className="flex items-center mb-2 text-white">
                <input
                  type="checkbox"
                  name="recibirPromos"
                  checked={form.recibirPromos}
                  onChange={handleChange}
                  className="mr-2"
                />
                ¿Deseas recibir promociones?
              </label>
            </>
          )}
          <input
            type="email"
            name="email"
            placeholder="Correo electrónico"
            value={form.email}
            onChange={handleChange}
            required
            className="w-full mb-2 p-3 rounded bg-gray-700 text-white"
          />
          <input
            type="password"
            name="password"
            placeholder="Contraseña"
            value={form.password}
            onChange={handleChange}
            required
            className="w-full mb-4 p-3 rounded bg-gray-700 text-white"
          />
          {error && (
            <div className="mb-4 text-red-400 text-sm text-center">{error}</div>
          )}
          <button
            type="submit"
            className="w-full bg-gradient-to-r from-yellow-500 to-red-500 text-white font-bold py-2 rounded mb-4"
          >
            {isLogin ? "Entrar" : "Registrarse"}
          </button>
          <div className="text-center">
            <button
              type="button"
              onClick={() => setIsLogin(!isLogin)}
              className="text-blue-400 underline text-sm"
            >
              {isLogin
                ? "¿No tienes cuenta? Regístrate"
                : "¿Ya tienes cuenta? Inicia sesión"}
            </button>
          </div>
        </form>
      ) : (
        <form
          onSubmit={handleCodigoSubmit}
          className="bg-gray-800 p-8 rounded-xl shadow-xl w-full max-w-sm"
        >
          <h2 className="text-2xl font-bold text-white mb-6 text-center">
            Ingresa tu código de referencia
          </h2>
          <input
            type="text"
            value={codigo}
            onChange={(e) => setCodigo(e.target.value)}
            required
            className="w-full mb-4 p-3 rounded bg-gray-700 text-white"
            placeholder="Código de referencia"
          />
          {error && (
            <div className="mb-4 text-red-400 text-sm text-center">{error}</div>
          )}
          <button
            type="submit"
            className="w-full bg-gradient-to-r from-yellow-500 to-red-500 text-white font-bold py-2 rounded mb-4"
          >
            Canjear código y continuar
          </button>
        </form>
      )}
    </div>
  );
}