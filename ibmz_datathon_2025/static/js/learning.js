 document.addEventListener('DOMContentLoaded', function () {
      const chatbotIcon = document.getElementById('chatbot-icon');
      const chatWindow = document.getElementById('chat-window');
      const closeChatBtn = document.getElementById('close-chat-btn');

      chatbotIcon.addEventListener('click', () => {
        chatWindow.classList.toggle('open');
        if (chatWindow.classList.contains('open')) {
          document.getElementById('chat-input').focus();
        }
      });

      closeChatBtn.addEventListener('click', () => {
        chatWindow.classList.remove('open');
      });

      const MAX_RETRIES = 5;
      const API_URL =
        'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key=';
      const API_KEY = "AIzaSyCawCBx7WWrO8bdl1R0W-y8CC3Vpbz8e3U";

      async function geminiApiCall(userQuery, systemPrompt, retries = 0) {
        if (!API_KEY) {
          return "Error: API_KEY missing. Please add your API key.";
        }

        const payload = {
          contents: [{ parts: [{ text: userQuery }] }],
          systemInstruction: { parts: [{ text: systemPrompt }] },
        };

        try {
          const response = await fetch(API_URL + API_KEY, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
          });

          if (!response.ok) throw new Error("API Request failed");
          const result = await response.json();
          return result.candidates?.[0]?.content?.parts?.[0]?.text || "No response.";
        } catch (error) {
          console.error("Gemini API Error:", error);
          return `Error: ${error.message}`;
        }
      }

      const chatInput = document.getElementById('chat-input');
      const chatSendBtn = document.getElementById('chat-send-btn');
      const chatMessages = document.getElementById('chat-messages');

      const chatContext =
        "The user is exploring an interactive report for a project named 'VyomRaksha AI', which is an AI-powered decision support system for pilots during in-flight emergencies.";

      function appendMessage(sender, text) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `p-2 max-w-[85%] text-sm ${
          sender === 'user' ? 'message-user ml-auto' : 'message-ai mr-auto'
        }`;
        messageDiv.textContent = text;
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
      }

      async function handleChatSend() {
        const userText = chatInput.value.trim();
        if (!userText) return;

        chatInput.value = '';
        appendMessage('user', userText);

        chatInput.disabled = true;
        chatSendBtn.disabled = true;
        chatSendBtn.innerHTML = '...';

        const aiResponse = await geminiApiCall(userText, chatContext);

        appendMessage('ai', aiResponse);

        chatInput.disabled = false;
        chatSendBtn.disabled = false;
        chatSendBtn.innerHTML = '&#x27A4;';
        chatInput.focus();
      }

      chatSendBtn.addEventListener('click', handleChatSend);
      chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') handleChatSend();
      });

      const sectionObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    navLinks.forEach(link => {
                        link.classList.remove('active');
                        if (link.getAttribute('href').substring(1) === entry.target.id) {
                            link.classList.add('active');
                        }
                    });
                }
            });
        }, observerOptions);
    });