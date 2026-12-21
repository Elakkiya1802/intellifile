const fileInput = document.getElementById("fileInput");
const uploadBtn = document.getElementById("uploadBtn");
const statusText = document.getElementById("status");
const resultCard = document.getElementById("resultCard");
const resultText = document.getElementById("result");
const searchInput = document.getElementById("searchFileName");
const searchBtn = document.getElementById("searchBtn");
const searchStatus = document.getElementById("searchStatus");
const searchResults = document.getElementById("searchResults");

const allowedExtensions = ["pdf", "csv", "xlsx"];
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

async function uploadOneFile(file) {
    const extension = file.name.split(".").pop().toLowerCase();
    if (!allowedExtensions.includes(extension)) {
        throw new Error(`${file.name}: unsupported format. Choose PDF, CSV, or XLSX.`);
    }

    const urlResponse = await fetch("/api/upload-url", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            file_name: file.name,
            content_type: file.type || "application/octet-stream"
        })
    });

    if (!urlResponse.ok) {
        const error = await urlResponse.json().catch(() => ({}));
        throw new Error(`${file.name}: ${error.detail || "Could not generate upload URL."}`);
    }

    const uploadData = await urlResponse.json();

    const uploadResponse = await fetch(uploadData.upload_url, {
        method: "PUT",
        headers: { "Content-Type": file.type || "application/octet-stream" },
        body: file
    });

    if (!uploadResponse.ok) {
        throw new Error(`${file.name}: S3 upload failed.`);
    }

    return { file, objectKey: uploadData.object_key };
}

async function waitForProcessing(item) {
    for (let attempt = 0; attempt < 40; attempt++) {
        await delay(3000);
        const response = await fetch(`/api/status?key=${encodeURIComponent(item.objectKey)}`);
        if (!response.ok) throw new Error(`${item.file.name}: status check failed.`);

        const data = await response.json();
        if (data.status === "COMPLETED") return { ...item, status: "COMPLETED", result: data.result };
        if (data.status === "FAILED") {
            return { ...item, status: "FAILED", message: data.result?.message || "Processing failed." };
        }
    }
    return { ...item, status: "PROCESSING", message: "Still processing. Search by filename later to retrieve the result." };
}

uploadBtn.addEventListener("click", async () => {
    const files = Array.from(fileInput.files || []);
    if (!files.length) {
        statusText.textContent = "Please select one or more files first.";
        return;
    }

    uploadBtn.disabled = true;
    statusText.textContent = `Uploading ${files.length} file(s)...`;
    resultCard.style.display = "none";

    try {
        // Upload each file independently. Promise.allSettled allows other files to continue
        // if one upload fails.
        const uploadResults = await Promise.allSettled(files.map(uploadOneFile));
        const uploaded = uploadResults
            .filter(item => item.status === "fulfilled")
            .map(item => item.value);
        const failures = uploadResults
            .filter(item => item.status === "rejected")
            .map(item => item.reason.message);

        if (!uploaded.length) {
            throw new Error(failures.join(" | ") || "No files were uploaded.");
        }

        statusText.textContent = `${uploaded.length} file(s) uploaded. Waiting for processing...`;

        // Poll each uploaded file separately.
        const processedResults = await Promise.allSettled(uploaded.map(waitForProcessing));
        const summary = processedResults.map((item, index) => {
            if (item.status === "fulfilled") {
                return {
                    file: uploaded[index].file.name,
                    status: item.value.status,
                    details: item.value.result || item.value.message || ""
                };
            }
            return {
                file: uploaded[index].file.name,
                status: "ERROR",
                details: item.reason.message
            };
        });

        if (failures.length) {
            summary.push(...failures.map(message => ({ file: "Upload error", status: "ERROR", details: message })));
        }

        resultCard.style.display = "block";
        resultText.textContent = JSON.stringify(summary, null, 2);
        statusText.textContent = "Upload and processing check finished. You can search by filename below at any time.";
        fileInput.value = "";
    } catch (error) {
        statusText.textContent = "Error: " + error.message;
    } finally {
        uploadBtn.disabled = false;
    }
});

searchBtn.addEventListener("click", async () => {
    const fileName = searchInput.value.trim();
    if (!fileName) {
        searchStatus.textContent = "Enter the exact filename, including its extension.";
        return;
    }

    searchBtn.disabled = true;
    searchStatus.textContent = "Searching stored files...";
    searchResults.textContent = "";

    try {
        const response = await fetch(`/api/search?file_name=${encodeURIComponent(fileName)}`);
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Search failed.");
        }

        searchResults.textContent = JSON.stringify(data.matches, null, 2);
        const count = data.matches.length;
        searchStatus.textContent = `${count} matching upload(s) found.`;
    } catch (error) {
        searchStatus.textContent = error.message;
    } finally {
        searchBtn.disabled = false;
    }
});
