const $ = (id) => document.getElementById(id);
let notesId = null;

async function send(url, options) {
  let response;
  try {
    response = await fetch(url, { method: "POST", ...options });
  } catch {
    throw new Error("The server is not running. Start it and try again.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Please check your question and try again.");
  }
  return data;
}

async function uploadNotes(file) {
  if (!file) return;
  notesId = null;
  $("fields").disabled = true;
  $("message").textContent = "";
  $("drop").classList.remove("ready");
  $("file-name").textContent = file.name;
  $("file-info").textContent = "Reading your notes...";

  const body = new FormData();
  body.append("file", file);
  try {
    const notes = await send("/api/notes", { body });
    notesId = notes.notes_id;
    $("file-info").textContent = `Ready: ${notes.pages} pages, ${notes.pieces} pieces. Click to change.`;
    $("drop").classList.add("ready");
    $("fields").disabled = false;
    $("question").focus();
  } catch (error) {
    $("file-info").textContent = "Click to choose another PDF";
    $("message").textContent = error.message;
  }
  $("file").value = "";
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function showAnswer(question, marks, result) {
  const article = element("article");
  article.append(element("h2", "", question), element("p", "worth", `${marks} marks`));

  const text = element("div", result.found ? "text" : "text missing");
  const sources = result.sources.map((source) => {
    const details = element("details");
    details.append(element("summary", "", `Page ${source.page} in your notes`), element("p", "", source.text));
    return { page: String(source.page), details };
  });

  // Turn every "page 5" into a button that opens that part of the notes.
  for (const part of result.answer.split(/(\bpage\s\d+)/i)) {
    const page = part.match(/^page\s(\d+)$/i)?.[1];
    const matches = sources.filter((source) => source.page === page);
    if (!matches.length) {
      text.append(part);
      continue;
    }
    const button = element("button", "page", part);
    button.type = "button";
    button.onclick = () => {
      matches.forEach((source) => (source.details.open = true));
      matches[0].details.scrollIntoView({ block: "center" });
    };
    text.append(button);
  }

  article.append(text, ...sources.map((source) => source.details));
  $("empty").hidden = true;
  $("answers").prepend(article);
}

$("file").onchange = (event) => uploadNotes(event.target.files[0]);
$("drop").ondragover = (event) => {
  event.preventDefault();
  $("drop").classList.add("over");
};
$("drop").ondragleave = () => $("drop").classList.remove("over");
$("drop").ondrop = (event) => {
  event.preventDefault();
  $("drop").classList.remove("over");
  uploadNotes(event.dataTransfer.files[0]);
};

$("form").onsubmit = async (event) => {
  event.preventDefault();
  const question = $("question").value.trim();
  const marks = document.querySelector("input[name=marks]:checked").value;
  $("message").textContent = "";
  $("fields").disabled = true;
  $("submit").textContent = "Writing...";
  try {
    const result = await send("/api/answer", {
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes_id: notesId, question, marks }),
    });
    showAnswer(question, marks, result);
    $("question").value = "";
  } catch (error) {
    $("message").textContent = error.message;
  }
  $("fields").disabled = false;
  $("submit").textContent = "Write answer";
};
