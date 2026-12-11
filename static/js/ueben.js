// Uebungen zu den Rechtschreibstrategien: Luecke, Merken und schreiben, Silben zaehlen.
// Alle Texte werden mit textContent gesetzt; es werden keine Ergebnisse gespeichert.
(function () {
    const root = document.querySelector("[data-exercise]");
    const dataNode = document.getElementById("exercise-data");
    if (!root || !dataNode) return;

    const items = JSON.parse(dataNode.textContent);
    const mode = root.dataset.mode;
    let index = 0;
    let firstTry = 0;
    let triedThisItem = false;

    function el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    function syllableRow(syllables) {
        const row = el("div", "syllable-row exercise-syllables");
        syllables.forEach((s, i) => row.appendChild(el("span", "syllable-arc syllable-" + (i % 2 ? "even" : "odd"), s)));
        return row;
    }

    function media(item) {
        const box = el("div", "exercise-media");
        if (item.image) {
            const img = el("img");
            img.src = item.image;
            img.alt = "";
            box.appendChild(img);
        }
        if (item.audio) {
            const audio = new Audio(item.audio);
            const button = el("button", "secondary-button", "🔊 Anhören");
            button.type = "button";
            button.addEventListener("click", () => audio.play());
            box.appendChild(button);
        }
        return box;
    }

    function feedback(text, good) {
        return el("p", "exercise-feedback " + (good ? "is-good" : "is-hint"), text);
    }

    function nextButton() {
        const button = el("button", "primary-button", index + 1 < items.length ? "Weiter" : "Fertig");
        button.type = "button";
        button.addEventListener("click", () => {
            index += 1;
            render();
        });
        setTimeout(() => button.focus(), 0);
        return button;
    }

    function solved(card, item, extraText) {
        if (!triedThisItem) firstTry += 1;
        card.appendChild(feedback("Richtig! " + (extraText || ""), true));
        if (item.strategy) card.appendChild(el("p", "exercise-strategy", item.strategy));
        const link = el("a", "exercise-word-link", "Mehr zum Wort " + item.lemma);
        link.href = "/word/" + encodeURIComponent(item.lemma);
        card.appendChild(link);
        card.appendChild(nextButton());
    }

    function renderGap(card, item) {
        const gap = item.gap;
        if (gap.category) {
            const label = el("p", "exercise-category");
            if (item.icon) {
                const icon = el("img");
                icon.src = item.icon;
                icon.alt = "";
                label.appendChild(icon);
            }
            label.appendChild(document.createTextNode(gap.category));
            card.appendChild(label);
        }
        const word = el("p", "exercise-word");
        word.appendChild(document.createTextNode(gap.before));
        const slot = el("span", "exercise-slot", "_".repeat(Math.max(1, gap.answer.length)));
        word.appendChild(slot);
        word.appendChild(document.createTextNode(gap.after));
        card.appendChild(word);
        const options = el("div", "exercise-options");
        let hintShown = false;
        gap.options.forEach((option) => {
            const button = el("button", "exercise-option", option);
            button.type = "button";
            button.addEventListener("click", () => {
                if (option === gap.answer) {
                    slot.textContent = option;
                    slot.classList.add("is-filled");
                    options.querySelectorAll("button").forEach((b) => (b.disabled = true));
                    solved(card, item);
                } else {
                    triedThisItem = true;
                    button.disabled = true;
                    button.classList.add("is-wrong");
                    if (!hintShown && gap.hint) {
                        card.insertBefore(feedback("Tipp: " + gap.hint, false), options.nextSibling);
                        hintShown = true;
                    }
                }
            });
            options.appendChild(button);
        });
        card.appendChild(options);
    }

    function renderMemory(card, item) {
        const shown = syllableRow(item.syllables);
        card.appendChild(shown);
        card.appendChild(el("p", "muted-hint", "Schau dir das Wort genau an. Sprich es in Silben."));
        const ready = el("button", "primary-button", "Ich habe es mir gemerkt");
        ready.type = "button";
        card.appendChild(ready);
        ready.addEventListener("click", () => {
            shown.remove();
            ready.remove();
            card.querySelector(".muted-hint").textContent = "Schreib das Wort jetzt aus dem Kopf.";
            const form = el("form", "exercise-write");
            const input = el("input");
            input.autocomplete = "off";
            input.autocapitalize = "off";
            input.spellcheck = false;
            input.setAttribute("aria-label", "Wort schreiben");
            const check = el("button", "primary-button", "Prüfen");
            check.type = "submit";
            form.append(input, check);
            card.appendChild(form);
            input.focus();
            form.addEventListener("submit", (event) => {
                event.preventDefault();
                const answer = input.value.trim();
                if (!answer) return;
                if (answer === item.lemma) {
                    form.querySelectorAll("input,button").forEach((n) => (n.disabled = true));
                    card.appendChild(syllableRow(item.syllables));
                    solved(card, item);
                } else {
                    triedThisItem = true;
                    const old = card.querySelector(".exercise-compare");
                    if (old) old.remove();
                    const compare = el("div", "exercise-compare");
                    compare.appendChild(feedback(
                        answer.toLowerCase() === item.lemma.toLowerCase()
                            ? "Fast! Achte auf Groß- und Kleinschreibung."
                            : "Noch nicht ganz. Vergleiche und versuche es noch einmal:", false));
                    compare.appendChild(syllableRow(item.syllables));
                    card.insertBefore(compare, form);
                    input.select();
                }
            });
        });
    }

    function renderSyllables(card, item) {
        card.appendChild(el("p", "exercise-word", item.lemma));
        card.appendChild(el("p", "muted-hint", "Schwinge das Wort. Wie viele Silben hat es?"));
        const options = el("div", "exercise-options");
        for (let n = 1; n <= 5; n += 1) {
            const button = el("button", "exercise-option", String(n));
            button.type = "button";
            button.addEventListener("click", () => {
                if (n === item.syllables.length) {
                    options.querySelectorAll("button").forEach((b) => (b.disabled = true));
                    card.appendChild(syllableRow(item.syllables));
                    solved(card, item);
                } else {
                    triedThisItem = true;
                    button.disabled = true;
                    button.classList.add("is-wrong");
                }
            });
            options.appendChild(button);
        }
        card.appendChild(options);
    }

    function renderEnd() {
        root.replaceChildren();
        const card = el("div", "exercise-card");
        card.appendChild(el("p", "exercise-word", "Geschafft!"));
        card.appendChild(el("p", "", `Du hast ${firstTry} von ${items.length} Wörtern beim ersten Versuch richtig gelöst.`));
        const again = el("button", "primary-button", "Noch einmal üben");
        again.type = "button";
        again.addEventListener("click", () => window.location.reload());
        card.appendChild(again);
        root.appendChild(card);
    }

    function render() {
        if (index >= items.length) return renderEnd();
        triedThisItem = false;
        const item = items[index];
        root.replaceChildren();
        root.appendChild(el("p", "exercise-progress", `Wort ${index + 1} von ${items.length}`));
        const card = el("div", "exercise-card");
        card.appendChild(media(item));
        if (mode === "merken") renderMemory(card, item);
        else if (mode === "silben") renderSyllables(card, item);
        else renderGap(card, item);
        root.appendChild(card);
    }

    render();
})();
