function getSessionId() {
  return localStorage.getItem("ps_sid") || "";
}

function saveSessionId(sid) {
  if (sid) localStorage.setItem("ps_sid", sid);
}

export async function getAIMessage(userMessage) {
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Session-Id": getSessionId(), 
      },
      body: JSON.stringify({ user_message: userMessage }),
      credentials: "include",
    });

    //If backend gives new session, store it
    const sid = res.headers.get("X-Session-Id");
    if (sid) saveSessionId(sid);

    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();

  } catch (err) {
    console.error("Error:", err);
    return {
      role: "assistant",
      content: "Sorry, I couldn't reach the server. Please try again later.",
    };
  }
}

export async function resetChat() {
  try {
    await fetch("/api/reset", {
      method: "POST",
      headers: { "X-Session-Id": getSessionId() },
      credentials: "include",
    });
    localStorage.removeItem("ps_sid");
    return true;
  } catch (err) {
    console.error("Reset failed:", err);
    return false;
  }
}
