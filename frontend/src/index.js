import React, { useState } from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import Tokens from "./tokens";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import "./index.css";
import Auth from "./Auth";
import Home from "./home";

function Root() {
  const [authenticated, setAuthenticated] = useState(false);
  const [showAuth, setShowAuth] = useState(null); // null, "login", "register"

  if (!authenticated) {
    if (!showAuth) {
      return (
        <Home
          onLogin={() => setShowAuth("login")}
          onRegister={() => setShowAuth("register")}
        />
      );
    }
    return (
      <Auth
        onAuthSuccess={() => setAuthenticated(true)}
        initialMode={showAuth}
      />
    );
  }
  return <App />;
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/*" element={<Root />} />
        <Route path="/tokens" element={<Tokens />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
);
