
const sendButton = document.getElementById("send-btn");
const promptInput = document.getElementById("prompt");
const statusText = document.getElementById("status");

let requestHistory = [];

async function sendPrompt() {

    const prompt = promptInput.value.trim();

    if (!prompt) {
        showError("Please enter a prompt first.");
        return;
    }

    // Loading state
    sendButton.disabled = true;
    sendButton.textContent = "Processing...";
    statusText.textContent = "Waiting for AI response...";

    clearError();

    try {

        // Send request to Python backend
        const response = await fetch("/chat", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                prompt: prompt
            })

        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Request failed.");
        }

        // Display AI response
        document.getElementById("answer").textContent =
            data.answer || "No text response returned.";

        document.getElementById("response-section")
            .classList.remove("hidden");

        // Update model name
        document.getElementById("model-name").textContent =
            data.model;

        // Update token statistics
        document.getElementById("input-tokens").textContent =
            data.input_tokens.toLocaleString();

        document.getElementById("output-tokens").textContent =
            data.output_tokens.toLocaleString();

        document.getElementById("total-tokens").textContent =
            data.total_tokens.toLocaleString();

        // Update cost analysis
        document.getElementById("input-cost").textContent =
            formatCost(data.input_cost);

        document.getElementById("output-cost").textContent =
            formatCost(data.output_cost);

        document.getElementById("total-cost").textContent =
            formatCost(data.total_cost);

        // Save request in history
        addToHistory(prompt, data);

        statusText.textContent = "Request completed successfully.";

    }

    catch (error) {

        showError(error.message);
        statusText.textContent = "Request failed.";

    }

    finally {

        sendButton.disabled = false;
        sendButton.textContent = "Send to AI →";

    }
}


// Format cost
function formatCost(cost) {
    return "$" + Number(cost).toFixed(8);
}


// Display errors
function showError(message) {

    document.getElementById("error-message").textContent =
        message;

}

function clearError() {

    document.getElementById("error-message").textContent =
        "";

}


// Add request to history
function addToHistory(prompt, data) {

    requestHistory.unshift({
        prompt: prompt,
        input: data.input_tokens,
        output: data.output_tokens,
        cost: data.total_cost
    });

    const historyBody = document.getElementById("history-body");

    historyBody.innerHTML = "";

    requestHistory.forEach(item => {

        const row = document.createElement("tr");

        const promptCell = document.createElement("td");
        promptCell.textContent =
            item.prompt.length > 35
                ? item.prompt.substring(0, 35) + "..."
                : item.prompt;

        const inputCell = document.createElement("td");
        inputCell.textContent = item.input.toLocaleString();

        const outputCell = document.createElement("td");
        outputCell.textContent = item.output.toLocaleString();

        const costCell = document.createElement("td");
        costCell.textContent = formatCost(item.cost);

        row.append(
            promptCell,
            inputCell,
            outputCell,
            costCell
        );

        historyBody.appendChild(row);

    });

}


// Allow Ctrl + Enter to send
promptInput.addEventListener("keydown", function(event) {

    if (event.key === "Enter" && event.ctrlKey) {
        sendPrompt();
    }

});
