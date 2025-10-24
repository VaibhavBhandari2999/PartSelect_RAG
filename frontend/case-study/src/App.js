import React from "react";
import "./App.css";
import ChatWindow from "./components/ChatWindow";

// images (make sure these exist in src/assets/)
import psLogo from "./assets/PartSelectLogo.png";
import lilyBot from "./assets/chatrobot.png";

function App() {
  return (
    <div className="App">
      <div className="heading">
        {/* Left: PartSelect logo */}
        <img className="ps-logo" src={psLogo} alt="PartSelect" />

        {/* Center: Lily avatar and status */}
        <div className="lily-center">
          <img className="lily-img" src={lilyBot} alt="Lily" />
          <div className="lily-info">
            <span className="lily-name">Lily</span>
            <div className="lily-status">
              <span className="lily-dot"></span>
              <span className="lily-online">Online</span>
            </div>
          </div>
        </div>
      </div>

      <ChatWindow />
    </div>
  );
}

export default App;
