const chatMessages = document.getElementById('chatMessages');
const chatForm = document.getElementById('chatForm');
const messageInput = document.getElementById('messageInput');
const demoBtn = document.getElementById('demoBtn');
const clearBtn = document.getElementById('clearBtn');

function addMessage(role, text) {
  const wrapper = document.createElement('div');
  wrapper.className = `message ${role}`;

  const bubble = document.createElement('div');
  bubble.className = 'message-bubble';
  bubble.textContent = text;

  wrapper.appendChild(bubble);
  chatMessages.appendChild(wrapper);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function sendMessage(message) {
  if (!message.trim()) return;

  addMessage('user', message.trim());
  messageInput.value = '';

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message })
    });

    const data = await response.json();
    if (!response.ok) {
      addMessage('assistant', data.error || 'Something went wrong.');
      return;
    }

    addMessage('assistant', data.response);
  } catch (error) {
    addMessage('assistant', 'The assistant is unavailable right now. Please try again later.');
  }
}

async function runDemo() {
  try {
    const response = await fetch('/api/demo', { method: 'POST' });
    const data = await response.json();
    if (!response.ok) {
      addMessage('assistant', 'Demo failed to load.');
      return;
    }

    for (const item of data.results) {
      addMessage('assistant', `Topic: ${item.topic}\nPrompt: ${item.prompt}\n\n${item.response}`);
    }
  } catch (error) {
    addMessage('assistant', 'Unable to run the demo right now.');
  }
}

chatForm.addEventListener('submit', (event) => {
  event.preventDefault();
  const message = messageInput.value;
  sendMessage(message);
});

demoBtn.addEventListener('click', runDemo);
clearBtn.addEventListener('click', () => {
  chatMessages.innerHTML = '';
  addMessage('assistant', 'Hi! I can qualify leads, manage opportunities, draft follow-up emails, deflect support cases, and report on pipeline health. What would you like help with?');
});

document.querySelectorAll('.prompt-chip').forEach((button) => {
  button.addEventListener('click', () => {
    const prompt = button.dataset.prompt;
    messageInput.value = prompt;
    messageInput.focus();
  });
});
