const presets = {
  simple: [
    { symbol: "A", probability: 0.4 },
    { symbol: "B", probability: 0.3 },
    { symbol: "C", probability: 0.2 },
    { symbol: "D", probability: 0.1 },
  ],
  uniform: [
    { symbol: "A", probability: 0.25 },
    { symbol: "B", probability: 0.25 },
    { symbol: "C", probability: 0.25 },
    { symbol: "D", probability: 0.25 },
  ],
  skewed: [
    { symbol: "A", probability: 0.7 },
    { symbol: "B", probability: 0.1 },
    { symbol: "C", probability: 0.1 },
    { symbol: "D", probability: 0.05 },
    { symbol: "E", probability: 0.05 },
  ],
};

const SVG_NS = "http://www.w3.org/2000/svg";

const state = {
  symbols: cloneData(presets.simple),
  lastResult: null,
  lastSourceMessage: "",
  lastEncodedMessage: "",
  lastDecodedMessage: "",
};

const elements = {
  symbolsTableBody: document.querySelector("#symbolsTableBody"),
  presetSelect: document.querySelector("#presetSelect"),
  loadPresetButton: document.querySelector("#loadPresetButton"),
  addSymbolButton: document.querySelector("#addSymbolButton"),
  normalizeButton: document.querySelector("#normalizeButton"),
  buildButton: document.querySelector("#buildButton"),
  clearButton: document.querySelector("#clearButton"),
  sumStatus: document.querySelector("#sumStatus"),
  sumStatusText: document.querySelector("#sumStatusText"),
  sumStatusValue: document.querySelector("#sumStatusValue"),
  sumFill: document.querySelector("#sumFill"),
  messageBox: document.querySelector("#messageBox"),
  emptyState: document.querySelector("#emptyState"),
  resultContent: document.querySelector("#resultContent"),
  resultTableBody: document.querySelector("#resultTableBody"),
  resultBadge: document.querySelector("#resultBadge"),
  entropyMetric: document.querySelector("#entropyMetric"),
  averageLengthMetric: document.querySelector("#averageLengthMetric"),
  redundancyMetric: document.querySelector("#redundancyMetric"),
  efficiencyMetric: document.querySelector("#efficiencyMetric"),
  prefixMetric: document.querySelector("#prefixMetric"),
  kraftMetric: document.querySelector("#kraftMetric"),
  symbolsCountSummary: document.querySelector("#symbolsCountSummary"),
  shortestCodeSummary: document.querySelector("#shortestCodeSummary"),
  longestCodeSummary: document.querySelector("#longestCodeSummary"),
  treeEmptyState: document.querySelector("#treeEmptyState"),
  treeViewport: document.querySelector("#treeViewport"),
  treeSvg: document.querySelector("#treeSvg"),
  stepsEmptyState: document.querySelector("#stepsEmptyState"),
  stepsList: document.querySelector("#stepsList"),
  sourceMessageInput: document.querySelector("#sourceMessageInput"),
  encodeButton: document.querySelector("#encodeButton"),
  encodedOutput: document.querySelector("#encodedOutput"),
  encodedInput: document.querySelector("#encodedInput"),
  decodeButton: document.querySelector("#decodeButton"),
  decodedOutput: document.querySelector("#decodedOutput"),
  codecMessageBox: document.querySelector("#codecMessageBox"),
  comparisonPanel: document.querySelector("#comparisonPanel"),
  comparisonSource: document.querySelector("#comparisonSource"),
  comparisonEncoded: document.querySelector("#comparisonEncoded"),
  comparisonDecoded: document.querySelector("#comparisonDecoded"),
  comparisonStatus: document.querySelector("#comparisonStatus"),
};

function renderSymbolsTable() {
  elements.symbolsTableBody.innerHTML = "";

  state.symbols.forEach((item, index) => {
    const row = document.createElement("tr");

    row.innerHTML = `
      <td class="row-number">${index + 1}</td>
      <td>
        <input class="cell-input symbol-input" type="text" value="${escapeHtml(item.symbol)}" aria-label="Символ ${index + 1}" />
      </td>
      <td>
        <input class="cell-input probability-input" type="number" min="0" step="0.000001" value="${item.probability}" aria-label="Вероятность ${index + 1}" />
      </td>
      <td class="action-cell">
        <button class="icon-button" type="button" aria-label="Удалить строку">×</button>
      </td>
    `;

    const symbolInput = row.querySelector(".symbol-input");
    const probabilityInput = row.querySelector(".probability-input");
    const deleteButton = row.querySelector(".icon-button");

    symbolInput.addEventListener("input", () => {
      state.symbols[index].symbol = symbolInput.value;
      updateProbabilityStatus();
      clearResult();
    });

    probabilityInput.addEventListener("input", () => {
      state.symbols[index].probability = probabilityInput.value;
      updateProbabilityStatus();
      clearResult();
    });

    deleteButton.addEventListener("click", () => {
      state.symbols.splice(index, 1);
      renderSymbolsTable();
      updateProbabilityStatus();
      clearResult();
    });

    elements.symbolsTableBody.appendChild(row);
  });

  updateProbabilityStatus();
}

function updateProbabilityStatus() {
  const sum = calculateLocalProbabilitySum();
  const isValid = Math.abs(sum - 1) <= 1e-9;
  const percentage = Math.max(0, Math.min(sum, 1)) * 100;

  elements.sumStatusText.textContent = `Сумма вероятностей: ${formatNumber(sum, 6)}${
    isValid ? " · распределение корректно" : " · требуется сумма 1"
  }`;
  elements.sumStatusValue.textContent = `${formatNumber(sum * 100, 1)}%`;
  elements.sumFill.style.width = `${percentage}%`;

  elements.sumStatus.classList.toggle("success", isValid);
  elements.sumStatus.classList.toggle("warning", !isValid);
}

function calculateLocalProbabilitySum() {
  return state.symbols.reduce((sum, item) => {
    const value = Number.parseFloat(String(item.probability).replace(",", "."));
    return Number.isFinite(value) ? sum + value : sum;
  }, 0);
}

function collectSymbols() {
  return state.symbols.map((item) => ({
    symbol: String(item.symbol ?? "").trim(),
    probability: item.probability,
  }));
}

async function postJson(path, payload) {
  const response = await fetch(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  const data = await response.json();

  if (!data.ok) {
    throw new Error(data.error || "Запрос завершился с ошибкой.");
  }

  return data.data;
}

async function buildCode() {
  setBusy(true);
  hideMessage();

  try {
    const data = await postJson("/api/build", { symbols: collectSymbols() });
    state.lastResult = data;
    renderResult(data);
    clearCodecState();
    showMessage("Код Хаффмана успешно построен.", "success");
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    setBusy(false);
  }
}

async function normalizeSymbols() {
  setBusy(true);
  hideMessage();

  try {
    const data = await postJson("/api/normalize", { symbols: collectSymbols() });
    state.symbols = data.symbols.map((item) => ({
      symbol: item.symbol,
      probability: item.probability,
    }));
    renderSymbolsTable();
    clearResult();
    showMessage("Значения нормализованы до суммы 1.", "success");
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    setBusy(false);
  }
}

async function encodeMessage() {
  hideCodecMessage();

  if (!state.lastResult) {
    showCodecMessage("Сначала постройте код Хаффмана для текущего алфавита.", "warning");
    return;
  }

  const message = elements.sourceMessageInput.value;

  if (message.length === 0) {
    showCodecMessage("Введите исходное сообщение для кодирования.", "warning");
    return;
  }

  const missingSymbol = findFirstMissingSymbol(message, state.lastResult.codes);
  if (missingSymbol !== null) {
    showCodecMessage(`Символ ${missingSymbol} отсутствует в алфавите`, "error");
    return;
  }

  setCodecBusy(true);

  try {
    const data = await postJson("/api/encode", {
      message,
      codes: state.lastResult.codes,
    });

    state.lastSourceMessage = message;
    state.lastEncodedMessage = data.encoded;
    state.lastDecodedMessage = "";

    elements.encodedOutput.textContent = data.encoded || "—";
    elements.encodedInput.value = data.encoded;
    elements.decodedOutput.textContent = "—";

    renderComparison();
    showCodecMessage("Сообщение успешно закодировано.", "success");
  } catch (error) {
    showCodecMessage(toUserFriendlyCodecError(error.message), "error");
  } finally {
    setCodecBusy(false);
  }
}

async function decodeMessage() {
  hideCodecMessage();

  if (!state.lastResult) {
    showCodecMessage("Сначала постройте код Хаффмана для текущего алфавита.", "warning");
    return;
  }

  const encoded = elements.encodedInput.value.trim();

  if (encoded.length === 0) {
    showCodecMessage("Введите бинарную строку для декодирования.", "warning");
    return;
  }

  if (/[^01]/.test(encoded)) {
    showCodecMessage("Бинарная строка должна содержать только символы 0 и 1.", "error");
    return;
  }

  setCodecBusy(true);

  try {
    const data = await postJson("/api/decode", {
      encoded,
      tree: state.lastResult.tree,
    });

    state.lastEncodedMessage = encoded;
    state.lastDecodedMessage = data.decoded;

    if (!state.lastSourceMessage && elements.sourceMessageInput.value) {
      state.lastSourceMessage = elements.sourceMessageInput.value;
    }

    elements.decodedOutput.textContent = data.decoded || "—";
    renderComparison();
    showCodecMessage("Сообщение успешно восстановлено.", "success");
  } catch (error) {
    showCodecMessage(toUserFriendlyCodecError(error.message), "error");
  } finally {
    setCodecBusy(false);
  }
}

function findFirstMissingSymbol(message, codes) {
  for (const symbol of message) {
    if (!Object.prototype.hasOwnProperty.call(codes, symbol)) {
      return symbol;
    }
  }

  return null;
}

function toUserFriendlyCodecError(message) {
  const unknownSymbolMatch = message.match(/Symbol '(.+)' is not present in the alphabet\./);
  if (unknownSymbolMatch) {
    return `Символ ${unknownSymbolMatch[1]} отсутствует в алфавите`;
  }

  if (message.includes("Encoded string must contain only 0 and 1")) {
    return "Бинарная строка должна содержать только символы 0 и 1.";
  }

  if (message.includes("ends in the middle")) {
    return "Бинарная строка обрывается внутри кодового слова и не может быть полностью декодирована.";
  }

  if (message.includes("cannot be decoded")) {
    return "Бинарная строка не соответствует текущему дереву Хаффмана.";
  }

  return message;
}

function renderResult(data) {
  const rows = data.symbols.map((item) => {
    const symbol = item.symbol;
    const probability = Number(item.probability);
    const code = data.codes[symbol];
    const length = code.length;
    const contribution = probability * length;

    return {
      symbol,
      probability,
      code,
      length,
      contribution,
    };
  });

  const minLength = Math.min(...rows.map((row) => row.length));
  const maxLength = Math.max(...rows.map((row) => row.length));

  elements.resultTableBody.innerHTML = "";

  rows.forEach((row) => {
    const tableRow = document.createElement("tr");
    const isShortest = row.length === minLength;

    tableRow.innerHTML = `
      <td><span class="symbol-pill">${escapeHtml(row.symbol)}</span></td>
      <td>${formatNumber(row.probability, 6)}</td>
      <td><code class="code-pill ${isShortest ? "code-pill-short" : ""}">${row.code}</code></td>
      <td>${row.length}</td>
      <td>${formatNumber(row.contribution, 6)}</td>
    `;

    elements.resultTableBody.appendChild(tableRow);
  });

  renderMetrics(data.metrics);
  renderTree(data.tree);
  renderSteps(data.steps);

  elements.emptyState.classList.add("hidden");
  elements.resultContent.classList.remove("hidden");
  elements.resultBadge.textContent = "Расчет выполнен";
  elements.resultBadge.classList.remove("muted");

  elements.symbolsCountSummary.textContent = String(rows.length);
  elements.shortestCodeSummary.textContent = `${minLength} бит`;
  elements.longestCodeSummary.textContent = `${maxLength} бит`;
}

function renderMetrics(metrics) {
  elements.entropyMetric.textContent = formatNumber(metrics.entropy, 6);
  elements.averageLengthMetric.textContent = formatNumber(metrics.average_length, 6);
  elements.redundancyMetric.textContent = formatNumber(metrics.redundancy, 6);
  elements.efficiencyMetric.textContent = `${formatNumber(metrics.efficiency * 100, 2)}%`;
  elements.prefixMetric.textContent = metrics.is_prefix_free ? "Да" : "Нет";
  elements.kraftMetric.textContent = formatNumber(metrics.kraft_sum, 6);
}

function renderTree(tree) {
  elements.treeSvg.innerHTML = "";

  if (!tree) {
    clearTree();
    return;
  }

  const layout = buildTreeLayout(tree);
  elements.treeSvg.setAttribute("viewBox", `0 0 ${layout.width} ${layout.height}`);
  elements.treeSvg.setAttribute("width", String(layout.width));
  elements.treeSvg.setAttribute("height", String(layout.height));

  layout.edges.forEach((edge) => drawTreeEdge(edge));
  layout.edges.forEach((edge) => drawEdgeLabel(edge));
  layout.nodes.forEach((node) => drawTreeNode(node));

  elements.treeEmptyState.classList.add("hidden");
  elements.treeViewport.classList.remove("hidden");
}

function buildTreeLayout(tree) {
  const leafGap = 150;
  const levelGap = 120;
  const marginX = 90;
  const marginY = 42;
  let leafIndex = 0;
  let maxDepth = 0;
  const nodes = [];
  const edges = [];

  function walk(node, depth, parent = null, bit = null) {
    maxDepth = Math.max(maxDepth, depth);

    const layoutNode = {
      source: node,
      depth,
      x: 0,
      y: marginY + depth * levelGap,
      isLeaf: node.is_leaf === true,
    };

    const left = node.left;
    const right = node.right;

    if (layoutNode.isLeaf || (!left && !right)) {
      layoutNode.x = marginX + leafIndex * leafGap;
      leafIndex += 1;
    } else {
      const leftLayout = walk(left, depth + 1, layoutNode, "0");
      const rightLayout = walk(right, depth + 1, layoutNode, "1");
      layoutNode.x = (leftLayout.x + rightLayout.x) / 2;
    }

    nodes.push(layoutNode);

    if (parent) {
      edges.push({
        from: parent,
        to: layoutNode,
        bit,
      });
    }

    return layoutNode;
  }

  walk(tree, 0);

  const leafCount = Math.max(leafIndex, 1);
  const width = Math.max(520, marginX * 2 + Math.max(leafCount - 1, 0) * leafGap);
  const height = marginY * 2 + maxDepth * levelGap + 86;

  return { nodes, edges, width, height };
}

function drawTreeEdge(edge) {
  const line = document.createElementNS(SVG_NS, "line");
  line.setAttribute("x1", edge.from.x);
  line.setAttribute("y1", edge.from.y + 28);
  line.setAttribute("x2", edge.to.x);
  line.setAttribute("y2", edge.to.y - 28);
  line.setAttribute("class", "tree-edge");
  elements.treeSvg.appendChild(line);
}

function drawEdgeLabel(edge) {
  const label = document.createElementNS(SVG_NS, "text");
  const x = (edge.from.x + edge.to.x) / 2;
  const y = (edge.from.y + edge.to.y) / 2 - 8;

  label.setAttribute("x", x);
  label.setAttribute("y", y);
  label.setAttribute("class", "tree-edge-label");
  label.textContent = edge.bit;
  elements.treeSvg.appendChild(label);
}

function drawTreeNode(layoutNode) {
  const group = document.createElementNS(SVG_NS, "g");
  const width = layoutNode.isLeaf ? 108 : 118;
  const height = 58;
  const x = layoutNode.x - width / 2;
  const y = layoutNode.y - height / 2;

  const rect = document.createElementNS(SVG_NS, "rect");
  rect.setAttribute("x", x);
  rect.setAttribute("y", y);
  rect.setAttribute("width", width);
  rect.setAttribute("height", height);
  rect.setAttribute("rx", "18");
  rect.setAttribute("class", layoutNode.isLeaf ? "tree-node tree-node-leaf" : "tree-node tree-node-internal");
  group.appendChild(rect);

  const title = document.createElementNS(SVG_NS, "text");
  title.setAttribute("x", layoutNode.x);
  title.setAttribute("y", layoutNode.y - 6);
  title.setAttribute("class", "tree-node-title");
  title.textContent = layoutNode.isLeaf ? String(layoutNode.source.symbol) : "узел";
  group.appendChild(title);

  const probability = document.createElementNS(SVG_NS, "text");
  probability.setAttribute("x", layoutNode.x);
  probability.setAttribute("y", layoutNode.y + 16);
  probability.setAttribute("class", "tree-node-probability");
  probability.textContent = formatNumber(layoutNode.source.probability, 6);
  group.appendChild(probability);

  elements.treeSvg.appendChild(group);
}

function renderSteps(steps) {
  elements.stepsList.innerHTML = "";

  if (!Array.isArray(steps) || steps.length === 0) {
    elements.stepsEmptyState.classList.remove("hidden");
    elements.stepsList.classList.add("hidden");

    if (state.lastResult && state.lastResult.symbols.length === 1) {
      const item = document.createElement("li");
      item.className = "step-item";
      item.textContent = "Алфавит содержит один символ, поэтому объединение узлов не требуется.";
      elements.stepsList.appendChild(item);
      elements.stepsEmptyState.classList.add("hidden");
      elements.stepsList.classList.remove("hidden");
    }

    return;
  }

  steps.forEach((step) => {
    const item = document.createElement("li");
    item.className = "step-item";
    item.textContent = `Шаг ${step.step}: объединяем ${formatStepNode(step.left)} и ${formatStepNode(step.right)} → новый узел ${formatNumber(step.combined_probability, 6)}`;
    elements.stepsList.appendChild(item);
  });

  elements.stepsEmptyState.classList.add("hidden");
  elements.stepsList.classList.remove("hidden");
}

function formatStepNode(node) {
  const label = node?.label ?? node?.symbol ?? "узел";
  const probability = formatNumber(node?.probability, 6);
  return `${label}(${probability})`;
}

function clearResult() {
  state.lastResult = null;
  elements.resultTableBody.innerHTML = "";
  elements.emptyState.classList.remove("hidden");
  elements.resultContent.classList.add("hidden");
  elements.resultBadge.textContent = "Ожидает расчета";
  elements.resultBadge.classList.add("muted");
  elements.entropyMetric.textContent = "—";
  elements.averageLengthMetric.textContent = "—";
  elements.redundancyMetric.textContent = "—";
  elements.efficiencyMetric.textContent = "—";
  elements.prefixMetric.textContent = "—";
  elements.kraftMetric.textContent = "—";
  elements.symbolsCountSummary.textContent = "—";
  elements.shortestCodeSummary.textContent = "—";
  elements.longestCodeSummary.textContent = "—";
  clearTree();
  clearSteps();
  clearCodecState();
}

function clearTree() {
  elements.treeSvg.innerHTML = "";
  elements.treeViewport.classList.add("hidden");
  elements.treeEmptyState.classList.remove("hidden");
}

function clearSteps() {
  elements.stepsList.innerHTML = "";
  elements.stepsList.classList.add("hidden");
  elements.stepsEmptyState.classList.remove("hidden");
}

function clearCodecState() {
  state.lastSourceMessage = "";
  state.lastEncodedMessage = "";
  state.lastDecodedMessage = "";
  elements.encodedOutput.textContent = "—";
  elements.encodedInput.value = "";
  elements.decodedOutput.textContent = "—";
  hideCodecMessage();
  elements.comparisonPanel.classList.add("hidden");
  elements.comparisonSource.textContent = "—";
  elements.comparisonEncoded.textContent = "—";
  elements.comparisonDecoded.textContent = "—";
  elements.comparisonStatus.textContent = "—";
  elements.comparisonStatus.className = "comparison-status";
}

function renderComparison() {
  const source = state.lastSourceMessage || elements.sourceMessageInput.value || "—";
  const encoded = state.lastEncodedMessage || elements.encodedInput.value || "—";
  const decoded = state.lastDecodedMessage || "—";
  const hasDecodedMessage = state.lastDecodedMessage !== "";
  const isMatch = hasDecodedMessage && state.lastSourceMessage !== "" && state.lastDecodedMessage === state.lastSourceMessage;

  elements.comparisonSource.textContent = source;
  elements.comparisonEncoded.textContent = encoded;
  elements.comparisonDecoded.textContent = decoded;

  elements.comparisonStatus.className = "comparison-status";

  if (!hasDecodedMessage) {
    elements.comparisonStatus.textContent = "Ожидает декодирования";
    elements.comparisonStatus.classList.add("pending");
  } else if (isMatch) {
    elements.comparisonStatus.textContent = "Совпадает с исходным сообщением";
    elements.comparisonStatus.classList.add("match");
  } else if (state.lastSourceMessage === "") {
    elements.comparisonStatus.textContent = "Сообщение декодировано";
    elements.comparisonStatus.classList.add("match");
  } else {
    elements.comparisonStatus.textContent = "Не совпадает с исходным сообщением";
    elements.comparisonStatus.classList.add("mismatch");
  }

  elements.comparisonPanel.classList.remove("hidden");
}

function addSymbolRow() {
  const nextCode = 65 + state.symbols.length;
  const suggestedSymbol = nextCode <= 90 ? String.fromCharCode(nextCode) : `S${state.symbols.length + 1}`;

  state.symbols.push({
    symbol: suggestedSymbol,
    probability: 0.1,
  });

  renderSymbolsTable();
  clearResult();
}

function loadSelectedPreset() {
  const presetName = elements.presetSelect.value;
  state.symbols = cloneData(presets[presetName]);
  renderSymbolsTable();
  clearResult();
  showMessage("Пример загружен.", "success");
}

function clearSymbols() {
  state.symbols = [];
  renderSymbolsTable();
  clearResult();
  showMessage("Таблица очищена.", "success");
}

function setBusy(isBusy) {
  elements.buildButton.disabled = isBusy;
  elements.normalizeButton.disabled = isBusy;
  elements.addSymbolButton.disabled = isBusy;
  elements.clearButton.disabled = isBusy;
  elements.loadPresetButton.disabled = isBusy;

  elements.buildButton.textContent = isBusy ? "Расчет..." : "Построить код";
}

function setCodecBusy(isBusy) {
  elements.encodeButton.disabled = isBusy;
  elements.decodeButton.disabled = isBusy;
  elements.encodeButton.textContent = isBusy ? "Обработка..." : "Закодировать";
  elements.decodeButton.textContent = isBusy ? "Обработка..." : "Декодировать";
}

function showMessage(text, type) {
  elements.messageBox.textContent = text;
  elements.messageBox.className = `message-box ${type}`;
}

function hideMessage() {
  elements.messageBox.className = "message-box hidden";
  elements.messageBox.textContent = "";
}

function showCodecMessage(text, type) {
  elements.codecMessageBox.textContent = text;
  elements.codecMessageBox.className = `message-box ${type}`;
}

function hideCodecMessage() {
  elements.codecMessageBox.className = "message-box hidden";
  elements.codecMessageBox.textContent = "";
}

function formatNumber(value, digits = 6) {
  const numericValue = Number(value);

  if (!Number.isFinite(numericValue)) {
    return "—";
  }

  return numericValue.toFixed(digits).replace(/\.?0+$/, "");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function cloneData(value) {
  return JSON.parse(JSON.stringify(value));
}

function attachEventHandlers() {
  elements.addSymbolButton.addEventListener("click", addSymbolRow);
  elements.normalizeButton.addEventListener("click", normalizeSymbols);
  elements.buildButton.addEventListener("click", buildCode);
  elements.clearButton.addEventListener("click", clearSymbols);
  elements.loadPresetButton.addEventListener("click", loadSelectedPreset);
  elements.encodeButton.addEventListener("click", encodeMessage);
  elements.decodeButton.addEventListener("click", decodeMessage);

  elements.sourceMessageInput.addEventListener("input", () => {
    state.lastSourceMessage = "";
    state.lastDecodedMessage = "";
    elements.decodedOutput.textContent = "—";
    hideCodecMessage();
  });

  elements.encodedInput.addEventListener("input", () => {
    state.lastEncodedMessage = "";
    state.lastDecodedMessage = "";
    elements.decodedOutput.textContent = "—";
    hideCodecMessage();
  });
}

attachEventHandlers();
renderSymbolsTable();
clearResult();
