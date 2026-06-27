import { useEffect, useState } from "react";
import "./App.css";

import OperatorLogin from "./pages/OperatorLogin";
import OperatorDashboard from "./pages/OperatorDashboard";

function App() {
  const [isOperatorLoggedIn, setIsOperatorLoggedIn] = useState(() => {
    return localStorage.getItem("nazoratuz_operator") === "true";
  });

  const [theme, setTheme] = useState(() => {
    return localStorage.getItem("nazoratuz_theme") || "light";
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("nazoratuz_theme", theme);
  }, [theme]);

  function toggleTheme() {
    setTheme((prev) => (prev === "light" ? "dark" : "light"));
  }

  function handleOperatorLogin() {
    localStorage.setItem("nazoratuz_operator", "true");
    setIsOperatorLoggedIn(true);
  }

  function handleOperatorLogout() {
    localStorage.removeItem("nazoratuz_operator");
    setIsOperatorLoggedIn(false);
  }

  return (
    <>
      <button className="theme-toggle" onClick={toggleTheme}>
        {theme === "light" ? "🌙 Dark" : "☀️ Light"}
      </button>

      {isOperatorLoggedIn ? (
        <OperatorDashboard onLogout={handleOperatorLogout} />
      ) : (
        <OperatorLogin onLogin={handleOperatorLogin} />
      )}
    </>
  );
}

export default App;