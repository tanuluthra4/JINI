const history = document.getElementById("history");
const input = document.getElementById("prompt");
const statusLine = document.getElementById("status");
const robot = document.getElementById("robot");
const buttons = document.querySelectorAll("button");

function addBubble(text, role) {
    const bubble = document.createElement("div");
    bubble.className = "bubble " + role;
    bubble.textContent = text; // textContent: replies are never parsed as HTML
    history.appendChild(bubble);
    history.scrollTop = history.scrollHeight;
}

function busy(label) {
    statusLine.textContent = label || "Ready";
    robot.classList.toggle("glow", Boolean(label));
    buttons.forEach((button) => (button.disabled = Boolean(label)));
}

function respond(reply) {
    addBubble(reply, "ai");
    speechSynthesis.speak(new SpeechSynthesisUtterance(reply));
}

document.getElementById("form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    addBubble(text, "user");
    busy("Thinking...");
    try {
        respond(await eel.ask(text)());
    } finally {
        busy();
    }
});

document.getElementById("mic").addEventListener("click", async () => {
    speechSynthesis.cancel(); // don't let the microphone hear JINI
    busy("Listening...");
    try {
        const { heard, reply } = await eel.voice()();
        if (heard) addBubble(heard, "user");
        respond(reply);
    } finally {
        busy();
    }
});
