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

function showView(name) {
  for (const button of document.querySelectorAll("nav button")) {
    const active = button.dataset.view === name;
    button.setAttribute("aria-pressed", active);
    $(button.dataset.view).hidden = !active;
  }
}

async function findTopics(files) {
  if (!files.length) return;
  $("papers-message").textContent = "";
  $("papers-name").textContent = files.length === 1 ? files[0].name : `${files.length} files`;
  $("papers-info").textContent = "Reading the papers. This can take a minute or two...";
  $("papers").disabled = true;

  const body = new FormData();
  for (const file of files) body.append("files", file);
  try {
    const result = await send("/api/topics", { body });
    $("papers-info").textContent = `Read ${result.questions} questions from ${result.papers.length} papers.`;
    showTopics(result);
  } catch (error) {
    $("papers-info").textContent = "Click to choose again";
    $("papers-message").textContent = error.message;
  }
  $("papers").disabled = false;
  $("papers").value = "";
}

function showTopics({ topics, papers }) {
  $("topics-empty").hidden = topics.length > 0;
  $("topics-empty").textContent = "No topic was repeated in these papers.";
  $("topic-list").replaceChildren(...topics.map((topic) => {
    const article = element("article", "topic");
    const list = element("ul");
    for (const question of topic.questions) {
      const item = element("li");
      const button = element("button", "page", question.text);
      button.type = "button";
      button.title = "Use this question";
      button.onclick = () => {
        $("question").value = question.text;
        showView("ask");
        scrollTo(0, 0);
      };
      const marks = question.marks ? `, ${question.marks} marks` : "";
      item.append(button, element("span", "", `${question.paper}${marks}`));
      list.append(item);
    }
    article.append(
      element("h2", "", topic.name),
      element("p", "worth", `In ${topic.papers} of ${papers.length} papers`),
      list,
    );
    return article;
  }));
}

function acceptFiles(dropId, inputId, use) {
  const drop = $(dropId);
  $(inputId).onchange = (event) => use([...event.target.files]);
  drop.ondragover = (event) => {
    event.preventDefault();
    drop.classList.add("over");
  };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = (event) => {
    event.preventDefault();
    drop.classList.remove("over");
    if (!$(inputId).disabled) use([...event.dataTransfer.files]);
  };
}

acceptFiles("drop", "file", (files) => uploadNotes(files[0]));
acceptFiles("papers-drop", "papers", findTopics);
for (const button of document.querySelectorAll("nav button")) {
  button.onclick = () => showView(button.dataset.view);
}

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
