
const fileInput = document.getElementById("fileInput");
const uploadBtn = document.getElementById("uploadBtn");
const statusText = document.getElementById("status");
const resultCard = document.getElementById("resultCard");
const resultText = document.getElementById("result");

uploadBtn.addEventListener("click", async () => {
    const file = fileInput.files[0];

    if (!file) {
        statusText.textContent = "Please select a file first.";
        return;
    }

    const allowedExtensions = ["pdf", "csv", "xlsx"];
    const extension = file.name.split(".").pop().toLowerCase();

    if (!allowedExtensions.includes(extension)) {
        statusText.textContent = "Unsupported file format.";
        return;
    }

    uploadBtn.disabled = true;
    statusText.textContent = "Uploading file...";
    resultCard.style.display = "none";

    try {
        // Request a secure upload URL from FastAPI
        const urlResponse = await fetch("/api/upload-url", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                file_name: file.name,
                content_type: file.type || "application/octet-stream"
            })
        });

        if (!urlResponse.ok) {
            throw new Error("Could not generate upload URL.");
        }

        const uploadData = await urlResponse.json();

        // Upload directly to private S3 using the secure URL
        const uploadResponse = await fetch(uploadData.upload_url, {
            method: "PUT",
            headers: {
                "Content-Type": file.type || "application/octet-stream"
            },
            body: file
        });

        if (!uploadResponse.ok) {
            throw new Error("S3 upload failed.");
        }

        statusText.textContent = "File uploaded! Processing...";

        // Poll FastAPI until Lambda writes the result
        let completed = false;

        for (let i = 0; i < 40; i++) {
            await new Promise(resolve => setTimeout(resolve, 3000));

            const response = await fetch(
                `/api/status?key=${encodeURIComponent(uploadData.object_key)}`
            );

            if (!response.ok) {
                throw new Error("Could not check processing status.");
            }

            const data = await response.json();

            if (data.status === "COMPLETED") {
                resultCard.style.display = "block";
                resultText.textContent = JSON.stringify(data.result, null, 2);
                statusText.textContent = "Processing completed successfully!";
                completed = true;
                break;
            }

            if (data.status === "FAILED") {
                throw new Error(data.message || "File processing failed.");
            }
        }

        if (!completed) {
            statusText.textContent =
                "Processing is taking longer than expected. Please check again.";
        }

    } catch (error) {
        statusText.textContent = "Error: " + error.message;
    } finally {
        uploadBtn.disabled = false;
    }
});
