// // // import React, { useState, useEffect, useRef } from "react";
// // // import "./ChatWindow.css";
// // // import { getAIMessage } from "../api/api";
// // // import { marked } from "marked";

// // // function ChatWindow() {
// // //   const defaultMessage = [
// // //     { role: "assistant", content: "Hi, how can I help you today?" }
// // //   ];

// // //   const [messages, setMessages] = useState(defaultMessage);
// // //   const [input, setInput] = useState("");
// // //   const [typing, setTyping] = useState(false);

// // //   const messagesEndRef = useRef(null);

// // //   const scrollToBottom = () => {
// // //     messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
// // //   };

// // //   useEffect(() => {
// // //     scrollToBottom();
// // //   }, [messages]);

// // //   const handleSend = async (value) => {
// // //     const trimmed = value.trim();
// // //     if (trimmed === "") return;

// // //     // add user message
// // //     setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
// // //     setInput("");
// // //     setTyping(true);

// // //     // simulate / call backend
// // //     const newMessage = await getAIMessage(trimmed);

// // //     setTyping(false);
// // //     setMessages((prev) => [...prev, newMessage]);
// // //   };

// // //   return (
// // //     <div className="messages-container">
// // //       {messages.map((message, index) => (
// // //         <div key={index} className={`${message.role}-message-container`}>
// // //           {message.content && (
// // //             <div className={`message ${message.role}-message`}>
// // //               <div
// // //                 dangerouslySetInnerHTML={{
// // //                   __html: marked(message.content).replace(/<p>|<\/p>/g, "")
// // //                 }}
// // //               ></div>
// // //             </div>
// // //           )}
// // //         </div>
// // //       ))}

// // //       {typing && <div className="typing">Lily is typing…</div>} {/* ✅ indicator */}

// // //       <div ref={messagesEndRef} />

// // //       <div className="input-area">
// // //         <input
// // //           value={input}
// // //           onChange={(e) => setInput(e.target.value)}
// // //           placeholder="Type a message..."
// // //           onKeyPress={(e) => {
// // //             if (e.key === "Enter" && !e.shiftKey) {
// // //               handleSend(input);
// // //               e.preventDefault();
// // //             }
// // //           }}
// // //         />
// // //         <button
// // //           className="send-button"
// // //           onClick={() => handleSend(input)}
// // //           disabled={!input.trim()} // ✅ disable when empty
// // //         >
// // //           Send
// // //         </button>
// // //       </div>
// // //       <div className="chat-note">
// // //         Please note that I may make mistakes sometimes. Please check the product links for more information.
// // //       </div>
// // //     </div>
// // //   );
// // // }

// // // export default ChatWindow;

// // import React, { useState, useEffect, useRef } from "react";
// // import "./ChatWindow.css";
// // import { marked } from "marked";
// // import { getAIMessage, resetChat } from "../api/api";

// // const handleReset = async () => {
// //   setMessages(defaultMessage);
// //   await resetChat(); // clear backend session
// // };

// // function ChatWindow() {
// //   const defaultMessage = [
// //     { role: "assistant", content: "Hi, how can I help you today?" }
// //   ];

// //   const [messages, setMessages] = useState(defaultMessage);
// //   const [input, setInput] = useState("");
// //   const [typing, setTyping] = useState(false);

// //   // --- Quick intents (edit freely) ---
// //   const quickIntents = [
// //     "Find a dishwasher lower rack wheel",
// //     "Is PS11752778 compatible with WDT780SAEM1?",
// //     "How can I install part number PS11752778?",
// //     "Troubleshoot Whirlpool fridge ice maker"
// //   ];

// //   // helper: center scroll
// //   const endRef = useRef(null);
// //   const scrollToBottom = () => endRef.current?.scrollIntoView({ behavior: "smooth" });
// //   useEffect(() => { scrollToBottom(); }, [messages, typing]);

// //   // --- Product card HTML (assistant) ---
// //   const productCard = ({ image, title, price, availability, url, meta }) => `
// //     <div class="ps-card">
// //       <img src="${image}" alt="${title}" />
// //       <div class="ps-card-body">
// //         <div class="ps-card-title">${title}</div>
// //         <div class="ps-card-meta">${price}${availability ? ` • ${availability}` : ""}</div>
// //         ${meta ? `<div class="ps-card-meta2">${meta}</div>` : ""}
// //         <a class="ps-card-btn" href="${url}" target="_blank" rel="noreferrer">View on PartSelect</a>
// //       </div>
// //     </div>
// //   `;

// //   // demo: send a sample product card
// //   const sendSampleCard = () => {
// //     const cardHtml = productCard({
// //       image:
// //         "https://images.ctfassets.net/p23rb8k26qiv/7c9Y-wheel/xxx/part.png?w=128&h=128&fit=fill",
// //       title: "Lower Dishrack Wheel (WPW10195416)",
// //       price: "$12.49",
// //       availability: "In Stock",
// //       url: "https://www.partselect.com/PS3406971-Whirlpool-W10195416-Lower-Dishrack-Wheel.htm",
// //       meta: "Difficulty: Easy • ~15–30 mins"
// //     });
// //     setMessages((prev) => [
// //       ...prev,
// //       { role: "assistant", html: cardHtml } // ✅ HTML-rendered assistant message
// //     ]);
// //   };

// //   const handleSend = async (value) => {
// //     const trimmed = value.trim();
// //     if (!trimmed) return;

// //     setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
// //     setInput("");
// //     setTyping(true);

// //     // call backend (or stub)
// //     const newMessage = await getAIMessage(trimmed);

// //     setTyping(false);
// //     setMessages((prev) => [...prev, newMessage]);
// //   };

// //   const handleChip = (text) => {
// //     setInput(text);
// //     handleSend(text);
// //   };

// //   // return (
// //   //   <div className="messages-container">
// //   //     {messages.map((m, i) => (
// //   //       <div key={i} className={`${m.role}-message-container`}>
// //   //         <div className={`message ${m.role}-message`}>
// //   //           {m.html ? (
// //   //             <div dangerouslySetInnerHTML={{ __html: m.html }} />
// //   //           ) : (
// //   //             <div
// //   //               dangerouslySetInnerHTML={{
// //   //                 __html: marked(m.content || "").replace(/<p>|<\/p>/g, "")
// //   //               }}
// //   //             />
// //   //           )}
// //   //         </div>
// //   //       </div>
// //   //     ))}

// //   //     {typing && <div className="typing">Lily is typing…</div>}

// //   //     <div ref={endRef} />

// //   //     {/* Quick intents (chips) */}
// //   //     <div className="chips">
// //   //       {quickIntents.map((t) => (
// //   //         <button key={t} className="chip" onClick={() => handleChip(t)}>
// //   //           {t}
// //   //         </button>
// //   //       ))}
// //   //       {/* Optional: demo card */}
// //   //       <button className="chip chip-cta" onClick={sendSampleCard}>
// //   //         Show sample product
// //   //       </button>
// //   //     </div>

// //   //     {/* Input */}
// //   //     <div className="input-area">
// //   //       <input
// //   //         value={input}
// //   //         onChange={(e) => setInput(e.target.value)}
// //   //         placeholder="Ask about refrigerator or dishwasher parts…"
// //   //         onKeyPress={(e) => {
// //   //           if (e.key === "Enter" && !e.shiftKey) {
// //   //             handleSend(input);
// //   //             e.preventDefault();
// //   //           }
// //   //         }}
// //   //       />
// //   //       <button
// //   //         className="send-button"
// //   //         onClick={() => handleSend(input)}
// //   //         disabled={!input.trim()}
// //   //       >
// //   //         Send
// //   //       </button>
// //   //     </div>

// //   //     {/* fine-print note (you already added styles earlier, keep if you want) */}
// //   //     <div className="chat-note">
// //   //       Please note that I may make mistakes sometimes. Please check the product links for more information.
// //   //     </div>
// //   //   </div>
// //   // );

// //   return (
// //   <div className="messages-container">
// //     {messages.map((m, i) => (
// //       <div key={i} className={`${m.role}-message-container`}>
// //         <div className={`message ${m.role}-message`}>
// //           <div
// //             dangerouslySetInnerHTML={{
// //               __html: marked(m.content || "").replace(/<p>|<\/p>/g, "")
// //             }}
// //           ></div>
// //         </div>
// //       </div>
// //     ))}

// //     {typing && <div className="typing">Lily is typing…</div>}

// //     <div ref={messagesEndRef} />

// //     <div className="input-area">
// //       <input
// //         value={input}
// //         onChange={(e) => setInput(e.target.value)}
// //         placeholder="Ask about refrigerator or dishwasher parts…"
// //         onKeyPress={(e) => {
// //           if (e.key === "Enter" && !e.shiftKey) {
// //             handleSend(input);
// //             e.preventDefault();
// //           }
// //         }}
// //       />
// //       <button
// //         className="send-button"
// //         onClick={() => handleSend(input)}
// //         disabled={!input.trim()}
// //       >
// //         Send
// //       </button>

// //       {/* ✅ new Reset button */}
// //       <button className="reset-button" onClick={handleReset}>
// //         Reset
// //       </button>
// //     </div>

// //     <div className="chat-note">
// //       Please note that I may make mistakes sometimes. Please check the product links for more information.
// //     </div>
// //   </div>
// // );
// // }

// // export default ChatWindow;


// import React, { useState, useEffect, useRef } from "react";
// import "./ChatWindow.css";
// import { marked } from "marked";
// import { getAIMessage, resetChat } from "../api/api";

// function ChatWindow() {
//   // --- initial greeting ---
//   const defaultMessage = [
//     { role: "assistant", content: "Hi, how can I help you today?" }
//   ];

//   // --- state ---
//   const [messages, setMessages] = useState(defaultMessage);
//   const [input, setInput] = useState("");
//   const [typing, setTyping] = useState(false);

//   // --- reference for scrolling ---
//   const messagesEndRef = useRef(null);
//   const scrollToBottom = () =>
//     messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });

//   useEffect(() => {
//     scrollToBottom();
//   }, [messages, typing]);

//   // --- send message ---
//   const handleSend = async (value) => {
//     const trimmed = value.trim();
//     if (!trimmed) return;

//     setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
//     setInput("");
//     setTyping(true);

//     const newMessage = await getAIMessage(trimmed);
//     setTyping(false);
//     setMessages((prev) => [...prev, newMessage]);
//   };

//   // ✅ --- reset chat ---
//   const handleReset = async () => {
//     setMessages(defaultMessage); // clears UI
//     await resetChat();           // clears backend
//   };

//   return (
//     <div className="messages-container">
//       {/* {messages.map((m, i) => (
//         <div key={i} className={`${m.role}-message-container`}>
//           <div className={`message ${m.role}-message`}>
//             <div
//               dangerouslySetInnerHTML={{
//                 __html: marked(m.content || "").replace(/<p>|<\/p>/g, "")
//               }}
//             />
//           </div>
//         </div>
//       ))} */}
//       {messages.map((m, i) => {
//         const hasHtml = !!m.html;
//         const hasText = typeof m.content === "string" && m.content.trim() !== "";
//         if (!hasHtml && !hasText) return null;
//         return (
//           <div key={i} className={`${m.role}-message-container`}>
//             <div className={`message ${m.role}-message`}>
//               {hasHtml ? (
//                 <div dangerouslySetInnerHTML={{ __html: m.html }} />
//               ) : (
//                 <div
//                   dangerouslySetInnerHTML={{
//                     __html: marked(m.content).replace(/<p>|<\/p>/g, "")
//                   }}
//                 />
//               )}
//             </div>
//           </div>
//         );
//       })}

//       {typing && <div className="typing">Lily is typing…</div>}
//       <div ref={messagesEndRef} />

//       <div className="input-area">
//         <input
//           value={input}
//           onChange={(e) => setInput(e.target.value)}
//           placeholder="Ask about refrigerator or dishwasher parts…"
//           onKeyPress={(e) => {
//             if (e.key === "Enter" && !e.shiftKey) {
//               handleSend(input);
//               e.preventDefault();
//             }
//           }}
//         />

//         <button
//           className="send-button"
//           onClick={() => handleSend(input)}
//           disabled={!input.trim()}
//         >
//           Send
//         </button>

//         {/* ✅ Reset button */}
//         <button className="reset-button" onClick={handleReset}>
//           Reset
//         </button>
//       </div>

//       <div className="chat-note">
//         Please note that I may make mistakes sometimes. Please check the product links for more information.
//       </div>
//     </div>
//   );
// }

// export default ChatWindow;


// src/components/ChatWindow.jsx
import React, { useState, useEffect, useRef } from "react";
import "../styles/intent-widgets.css"; // add this
import "./ChatWindow.css";             // your existing styles
import { marked } from "marked";
import { getAIMessage, resetChat } from "../api/api";
import { tryParseEnvelope } from "../utils/parseEnvelope";
import { renderByIntent } from "../renderers";

function ChatWindow() {
  // const defaultMessage = [
  //   { role: "assistant", content: "Hi, how can I help you today?" }
  // ];

  const defaultMessage = [
    { role: "assistant", 
      content: 
        `Hi! I'm PartSelect's chatbot Lily👋.
        
I'm your all-in-one assistant specializing in Refrigerator and Dishwasher parts.

You can ask me questions like:
• How can I install part number PS11752778?
• Is this part compatible with my WDT780SAEM1 model?
• The ice maker on my Whirlpool fridge is not working. How can I fix it?
      
      `}
  ];

  const [messages, setMessages] = useState(defaultMessage);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);

  const endRef = useRef(null);
  const scrollToBottom = () => endRef.current?.scrollIntoView({ behavior: "smooth" });
  useEffect(() => { scrollToBottom(); }, [messages, typing]);

  const pushAssistantHtml = (html) => setMessages(prev => [...prev, { role: "assistant", html }]);
  const pushAssistantMarkdown = (md) => setMessages(prev => [...prev, { role: "assistant", content: md }]);


// robust parser wrapper (handles old/new marked APIs)
const mdToHtml = (md) => {
  try {
    const fn = typeof marked?.parse === "function" ? marked.parse : marked;
    return fn(md || "");
  } catch {
    return (md || "").replaceAll("\n", "<br/>"); // last-resort fallback
  }
};

  // const handleSend = async (value) => {
  //   const trimmed = value.trim();
  //   if (!trimmed) return;

  //   setMessages(prev => [...prev, { role: "user", content: trimmed }]);
  //   setInput("");
  //   setTyping(true);

  //   try {
  //     const res = await getAIMessage(trimmed);
  //     setTyping(false);

  //     // 1) direct HTML support
  //     if (res && typeof res.html === 'string') {
  //       pushAssistantHtml(res.html);
  //       return;
  //     }

  //     // 2) structured envelope in reply (string)
  //     const env = tryParseEnvelope(res?.reply);
  //     if (env) {
  //       const html = renderByIntent(env);
  //       if (html) { pushAssistantHtml(html); return; }
  //     }

  //     // 3) fallback: plain content
  //     const text = res?.content || res?.message || "";
  //     pushAssistantMarkdown(text || "(no response)");
  //   } catch (e) {
  //     setTyping(false);
  //     pushAssistantMarkdown("Sorry — something went wrong.");
  //     console.error(e);
  //   }
  // };

  const handleSend = async (value) => {
    const trimmed = (value || "").trim();
    if (!trimmed) return;
  
    // Add user's message to chat
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    setTyping(true);
  
    try {
      const res = await getAIMessage(trimmed);
      setTyping(false);
  
      // 1️⃣ Explicit HTML directly from backend
      if (res && typeof res.html === "string" && res.html.trim()) {
        setMessages((prev) => [...prev, { role: "assistant", html: res.html }]);
        return;
      }
  
      // 2️⃣ Envelope-style JSON in reply → use intent renderer
      const env = tryParseEnvelope(res?.reply);
      if (env) {
        // Handle unsupported intent gracefully
        if (env.intent === "unsupported") {
          const msg =
            env.message ||
            "I can currently help only with **Dishwasher** and **Refrigerator** parts, installation, and troubleshooting. Please ask about those appliances!";
          setMessages((prev) => [...prev, { role: "assistant", content: msg }]);
          return;
        }
  
        const rendered = renderByIntent(env);
        if (typeof rendered === "string" && rendered.trim()) {
          if (/[<>]/.test(rendered)) {
            setMessages((prev) => [...prev, { role: "assistant", html: rendered }]);
          } else {
            setMessages((prev) => [...prev, { role: "assistant", content: rendered }]);
          }
          return;
        }
      }
  
      // 3️⃣ NEW: plain string reply (non-JSON markdown)
      if (typeof res?.reply === "string" && res.reply.trim()) {
        setMessages((prev) => [...prev, { role: "assistant", content: res.reply }]);
        return;
      }
  
      // 4️⃣ Fallback to other backend text fields
      const text = res?.content || res?.message || "(no response)";
      setMessages((prev) => [...prev, { role: "assistant", content: text }]);
    } catch (err) {
      setTyping(false);
      console.error(err);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Sorry — something went wrong." },
      ]);
    }
  };
  

  const handleReset = async () => {
    setMessages(defaultMessage);
    try { await resetChat(); } catch (e) { console.warn(e); }
  };

  return (
    <div className="messages-container">
      {messages.map((m, i) => {
        const hasHtml = !!m.html;
        const hasText = typeof m.content === "string" && m.content.trim() !== "";
        if (!hasHtml && !hasText) return null;
        // return (
        //   <div key={i} className={`${m.role}-message-container`}>
        //     <div className={`message ${m.role}-message`}>
        //       {hasHtml ? (
        //         <div dangerouslySetInnerHTML={{ __html: m.html }} />
        //       ) : (
        //         <div
        //           dangerouslySetInnerHTML={{ __html: marked.parse(m.content || "") }} // ← only change
        //           // dangerouslySetInnerHTML={{
        //             // __html: marked(m.content).replace(/<p>|<\/p>/g, "")
        //           // }}
        //         />
        //       )}
        //     </div>
        //   </div>
        // );
        return (
          <div key={i} className={`${m.role}-message-container`}>
            <div className={`message ${m.role}-message`}>
              {hasHtml ? (
                <div dangerouslySetInnerHTML={{ __html: m.html }} />
              ) : (
                <div
                  dangerouslySetInnerHTML={{
                    __html: marked(m.content).replace(/<p>|<\/p>/g, "")
                  }}
                />
              )}
            </div>
          </div>
        );
      })}

      {typing && <div className="typing">Lily is typing…</div>}
      <div ref={endRef} />

      <div className="input-area">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about refrigerator or dishwasher parts…"
          onKeyPress={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              handleSend(input);
              e.preventDefault();
            }
          }}
        />
        <button className="send-button" onClick={() => handleSend(input)} disabled={!input.trim()}>
          Send
        </button>
        <button className="reset-button" onClick={handleReset}>Reset</button>
      </div>

      <div className="chat-note">
        Please note that I may make mistakes sometimes. Please check the product links for more information.
      </div>
    </div>
  );
}

export default ChatWindow;