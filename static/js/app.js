const form = document.getElementById("upload-form");
const imageInput = document.getElementById("image");
const previewImage = document.getElementById("preview-image");
const previewPlaceholder = document.getElementById("preview-placeholder");
const generateButton = document.getElementById("generate-btn");
const spinner = document.getElementById("btn-spinner");
const errorBox = document.getElementById("error-box");
const resultSection = document.getElementById("result-section");
const finalPromptEl = document.getElementById("final-prompt");
const jsonOutputEl = document.getElementById("json-output");
const variationsGrid = document.getElementById("variations-grid");
const copyFinalPromptButton = document.getElementById("copy-final-prompt");
const generateImageButton = document.getElementById("generate-image-btn");
const generatedImagePanel = document.getElementById("generated-image-panel");
const generatedImage = document.getElementById("generated-image");
const imageStatus = document.getElementById("image-status");

let latestResult = null;

function setLoading(isLoading) {
    generateButton.disabled = isLoading;
    generateButton.classList.toggle("opacity-70", isLoading);
    generateButton.classList.toggle("cursor-not-allowed", isLoading);
    spinner.classList.toggle("hidden", !isLoading);
}

function showError(message) {
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
}

function hideError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
}

function createCopyButton(text, label = "Copy") {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-sm font-medium text-white transition hover:bg-white/10";
    button.textContent = label;
    button.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(text);
            const originalText = button.textContent;
            button.textContent = "Copied";
            setTimeout(() => {
                button.textContent = originalText;
            }, 1400);
        } catch (error) {
            console.error(error);
        }
    });
    return button;
}

function renderVariations(variations) {
    variationsGrid.innerHTML = "";

    variations.forEach((variation) => {
        const card = document.createElement("article");
        card.className = "variation-card rounded-[1.75rem] border border-white/10 bg-zinc-900/75 p-5 backdrop-blur";

        const header = document.createElement("div");
        header.className = "mb-4 flex items-start justify-between gap-4";
        header.innerHTML = `
            <div>
                <p class="text-xs uppercase tracking-[0.35em] text-orange-100/80">Variation ${variation.index}</p>
                <h4 class="mt-2 text-xl font-semibold text-stone-100">${variation.text}</h4>
            </div>
        `;
        header.appendChild(createCopyButton(variation.prompt));
        card.appendChild(header);

        const changes = document.createElement("div");
        changes.className = "mb-4 grid gap-3 text-sm text-zinc-300";
        changes.innerHTML = `
            <p><span class="font-semibold text-orange-100">Camera:</span> ${variation.changes.camera_angle}</p>
            <p><span class="font-semibold text-orange-100">Framing:</span> ${variation.changes.framing}</p>
            <p><span class="font-semibold text-orange-100">Lighting:</span> ${variation.changes.lighting}</p>
        `;
        card.appendChild(changes);

        const prompt = document.createElement("pre");
        prompt.className = "whitespace-pre-wrap text-sm leading-7 text-zinc-200";
        prompt.textContent = variation.prompt;
        card.appendChild(prompt);

        variationsGrid.appendChild(card);
    });
}

function renderResult(result) {
    latestResult = result;
    resultSection.classList.remove("hidden");
    finalPromptEl.textContent = result.final_prompt;
    jsonOutputEl.textContent = JSON.stringify(result, null, 2);
    generatedImagePanel.classList.add("hidden");
    generatedImage.classList.add("hidden");
    generatedImage.removeAttribute("src");
    imageStatus.textContent = "";
    renderVariations(result.variations);
    resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

if (imageInput) {
    imageInput.addEventListener("change", () => {
        const [file] = imageInput.files;
        if (!file) {
            previewImage.classList.add("hidden");
            previewPlaceholder.classList.remove("hidden");
            previewImage.src = "";
            return;
        }

        const reader = new FileReader();
        reader.onload = (event) => {
            previewImage.src = event.target.result;
            previewImage.classList.remove("hidden");
            previewPlaceholder.classList.add("hidden");
        };
        reader.readAsDataURL(file);
    });
}

if (form) {
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        hideError();
        resultSection.classList.add("hidden");

        const formData = new FormData(form);
        if (!formData.get("image") || !formData.get("image").name) {
            showError("Please upload an image first.");
            return;
        }

        setLoading(true);

        try {
            const response = await fetch("/generate-thumbnail-prompt", {
                method: "POST",
                body: formData
            });

            const result = await response.json();
            if (!response.ok) {
                throw new Error(result.error || "Failed to generate thumbnail prompt.");
            }

            renderResult(result);
        } catch (error) {
            showError(error.message);
        } finally {
            setLoading(false);
        }
    });
}

if (copyFinalPromptButton) {
    copyFinalPromptButton.addEventListener("click", async () => {
        if (!latestResult) {
            return;
        }
        await navigator.clipboard.writeText(latestResult.final_prompt);
    });
}

if (generateImageButton) {
    generateImageButton.addEventListener("click", async () => {
        if (!latestResult) {
            return;
        }

        generateImageButton.disabled = true;
        generateImageButton.classList.add("opacity-70", "cursor-not-allowed");
        generatedImagePanel.classList.remove("hidden");
        imageStatus.textContent = "Generating image...";

        try {
            const response = await fetch("/generate-thumbnail-image", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ prompt: latestResult.final_prompt })
            });

            const result = await response.json();
            if (!response.ok) {
                throw new Error(result.error || "Failed to generate image.");
            }

            generatedImage.src = result.image_data_url;
            generatedImage.classList.remove("hidden");
            imageStatus.textContent = "Generated from final prompt.";
        } catch (error) {
            imageStatus.textContent = error.message;
        } finally {
            generateImageButton.disabled = false;
            generateImageButton.classList.remove("opacity-70", "cursor-not-allowed");
        }
    });
}
