const graphListEl = document.getElementById("graphList");
const refreshBtn = document.getElementById("refreshBtn");
const uploadBtn = document.getElementById("uploadBtn");
const uploadJsonEl = document.getElementById("uploadJson");
const uploadMsgEl = document.getElementById("uploadMsg");
let cy = null;
const ARANGO = {
  avocado: "#DDE175",
  dark: "#2D2D2D",
  light: "#F5F5F5",
  accent: "#FF6A00",
};

async function listGraphs() {
  const res = await fetch("/api/graphs");
  const data = await res.json();
  graphListEl.innerHTML = "";
  data.graphs.forEach((name) => {
    const li = document.createElement("li");
    const a = document.createElement("a");
    a.href = "#";
    a.textContent = name;
    a.onclick = async (e) => {
      e.preventDefault();
      await loadGraph(name);
    };
    li.appendChild(a);
    graphListEl.appendChild(li);
  });
}

async function loadGraph(name) {
  const res = await fetch(`/api/graphs/${encodeURIComponent(name)}`);
  if (!res.ok) {
    alert("Failed to load graph");
    return;
  }
  const data = await res.json();
  renderCytoscape(data.elements);
}

function renderCytoscape(elements) {
  if (!cy) {
    cy = cytoscape({
      container: document.getElementById("cy"),
      elements: elements,
      layout: { name: "cose" },
      style: [
        {
          selector: "node",
          style: {
            "background-color": ARANGO.avocado,
            "border-color": ARANGO.dark,
            "border-width": 2,
            width: 20,
            height: 20,
            label: "data(id)",
            "font-size": 12,
            color: ARANGO.dark,
            "text-valign": "center",
            "text-halign": "center",
          },
        },
        {
          selector: "edge",
          style: {
            width: 2,
            "line-color": ARANGO.dark,
            "target-arrow-color": ARANGO.dark,
            "target-arrow-shape": "triangle",
          },
        },
        {
          selector: "node:selected, edge:selected",
          style: {
            "background-color": ARANGO.accent,
            "line-color": ARANGO.accent,
            "target-arrow-color": ARANGO.accent,
            color: ARANGO.light,
          },
        },
      ],
    });
  } else {
    cy.elements().remove();
    cy.add(elements);
    cy.layout({ name: "cose" }).run();
  }
}

async function uploadGraph() {
  uploadMsgEl.textContent = "";
  try {
    const payload = JSON.parse(uploadJsonEl.value);
    const res = await fetch("/api/graphs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Upload failed");
    uploadMsgEl.style.color = "green";
    uploadMsgEl.textContent = `Created graph: ${data.graph}`;
    await listGraphs();
  } catch (e) {
    uploadMsgEl.style.color = "crimson";
    uploadMsgEl.textContent = e.message;
  }
}

refreshBtn.onclick = listGraphs;
uploadBtn.onclick = uploadGraph;
listGraphs();
