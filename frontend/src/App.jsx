import { useEffect, useState } from "react";
import axios from "axios";

function App() {
  const [status, setStatus] = useState("Connecting...");

  useEffect(() => {
    axios
      .get("http://127.0.0.1:8000/api/v1/health")
      .then((response) => {
        setStatus(response.data.status);
      })
      .catch(() => {
        setStatus("Disconnected");
      });
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center">
      <div className="bg-slate-900 p-10 rounded-2xl shadow-xl text-center">
        <h1 className="text-4xl font-bold text-blue-400">
          SmartCommerce
        </h1>

        <p className="mt-4 text-slate-400">
          Order & Inventory Management System
        </p>

        <div className="mt-8">
          <span>Backend Status: </span>

          <span
            className={
              status === "healthy"
                ? "text-green-400 font-bold"
                : "text-red-400 font-bold"
            }
          >
            {status}
          </span>
        </div>
      </div>
    </div>
  );
}

export default App;