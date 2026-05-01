const statBubbles = Array.from(document.querySelectorAll(".mg-stat-bubble"));
const allRevealBoxes = Array.from(document.querySelectorAll(".reveal-box"));
const statRevealBoxes = allRevealBoxes.filter((box) => box.closest(".mg-stat-bubbles"));
const revealBoxes = allRevealBoxes.filter((box) => !box.closest(".mg-stat-bubbles"));
const statsBubbleField = document.querySelector(".stats-bubble-field");
const pointerQuery = window.matchMedia("(pointer: fine)");
const spreadsheetChart = document.getElementById("spreadsheetChart");
const chartTooltip = document.getElementById("chartTooltip");
const metricButtons = Array.from(document.querySelectorAll(".metric-button"));
const activeMetricLabel = document.getElementById("activeMetricLabel");
const yAxis = document.getElementById("yAxis");
const yAxisTitle = document.getElementById("yAxisTitle");

const spreadsheetRows = [
  {
    ageRange: "19 and under",
    reports: 1978,
    victims: 1730,
    victimized: 87.5,
    dollarLoss: 2368433,
    avgLoss: 1369,
  },
  {
    ageRange: "20 - 29",
    reports: 9569,
    victims: 7510,
    victimized: 78.5,
    dollarLoss: 14052225,
    avgLoss: 1871,
  },
  {
    ageRange: "30 - 39",
    reports: 12578,
    victims: 9832,
    victimized: 78.2,
    dollarLoss: 30500840,
    avgLoss: 3102,
  },
  {
    ageRange: "40 - 49",
    reports: 10679,
    victims: 7759,
    victimized: 72.7,
    dollarLoss: 62080599,
    avgLoss: 8001,
  },
  {
    ageRange: "50 - 59",
    reports: 9291,
    victims: 5860,
    victimized: 63.1,
    dollarLoss: 91196944,
    avgLoss: 15563,
  },
  {
    ageRange: "60 and above",
    reports: 19424,
    victims: 10419,
    victimized: 53.6,
    dollarLoss: 137935844,
    avgLoss: 13239,
  },
  {
    ageRange: "Business & Deceased",
    reports: 43,
    victims: 35,
    victimized: 81.4,
    dollarLoss: 641092,
    avgLoss: null,
  },
];

const metrics = {
  avgLoss: {
    label: "Average loss",
    axisLabel: "Dollars ($)",
    tooltipLabel: "Average dollar loss",
    format: (value) => (value == null ? "Not specified" : formatCurrency(value)),
    tickFormat: formatCompactCurrency,
  },
  dollarLoss: {
    label: "Dollar loss",
    axisLabel: "Dollars ($)",
    tooltipLabel: "Total dollar loss",
    format: formatCurrency,
    tickFormat: formatCompactCurrency,
  },
  reports: {
    label: "Reports",
    axisLabel: "Reports",
    tooltipLabel: "Number of reports",
    format: formatNumber,
    tickFormat: formatCompactNumber,
  },
  victims: {
    label: "Victims",
    axisLabel: "Victims",
    tooltipLabel: "Number of victims",
    format: formatNumber,
    tickFormat: formatCompactNumber,
  },
  victimized: {
    label: "Victimized %",
    axisLabel: "Percent",
    tooltipLabel: "Percent victimized",
    format: (value) => `${value.toFixed(1)}%`,
    tickFormat: (value) => `${value.toFixed(0)}%`,
  },
};

let lastPointer = null;
let animationFrame = null;
let visibleBubbleCount = 0;
let bubblesHavePopped = false;

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

function formatNumber(value) {
  return new Intl.NumberFormat("en-US").format(value);
}

function formatCurrency(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

function formatCompactNumber(value) {
  return new Intl.NumberFormat("en-US", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(value);
}

function formatCompactCurrency(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(value);
}

function getAxisTicks(maxValue) {
  return [1, 0.8, 0.6, 0.4, 0.2, 0].map((ratio) => maxValue * ratio);
}

function setBubbleGlow(bubble, strength) {
  const glow = clamp(strength, 0, 1);
  bubble.style.setProperty("--glow-size", `${Math.round(glow * 44)}px`);
}

function updateBubbleGlow() {
  animationFrame = null;

  if (!lastPointer || !pointerQuery.matches) {
    statBubbles.forEach((bubble) => setBubbleGlow(bubble, 0));
    return;
  }

  statBubbles.forEach((bubble) => {
    const rect = bubble.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;
    const distance = Math.hypot(lastPointer.x - centerX, lastPointer.y - centerY);
    const range = Math.max(rect.width * 1.15, 260);
    const strength = clamp(1 - distance / range, 0, 1);

    setBubbleGlow(bubble, strength);
  });
}

function requestGlowUpdate() {
  if (!animationFrame) {
    animationFrame = window.requestAnimationFrame(updateBubbleGlow);
  }
}

if (statBubbles.length) {
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
          visibleBubbleCount += 1;

          if (visibleBubbleCount === statBubbles.length && !bubblesHavePopped) {
            bubblesHavePopped = true;
            window.setTimeout(() => {
              statsBubbleField?.classList.add("bubbles-popped");
            }, 650);
          }
        }
      });
    },
    {
      rootMargin: "0px 0px -12% 0px",
      threshold: 0.18,
    },
  );

  statBubbles.forEach((bubble, index) => {
    bubble.style.transitionDelay = `${Math.min(index * 80, 320)}ms`;
    observer.observe(bubble);
  });

  window.addEventListener("pointermove", (event) => {
    lastPointer = { x: event.clientX, y: event.clientY };
    requestGlowUpdate();
  });

  window.addEventListener("scroll", requestGlowUpdate, { passive: true });
  window.addEventListener("resize", requestGlowUpdate);
  document.addEventListener("pointerleave", () => {
    lastPointer = null;
    requestGlowUpdate();
  });
}

if (statRevealBoxes.length) {
  const statRevealObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-revealed");
          const revealDelay = Number.parseInt(entry.target.dataset.revealDelay || "0", 10);
          window.setTimeout(() => {
            entry.target.style.transitionDelay = "0ms";
          }, revealDelay + 620);
          statRevealObserver.unobserve(entry.target);
        }
      });
    },
    {
      threshold: 0.04,
      rootMargin: "0px 0px 16% 0px",
    },
  );

  statRevealBoxes.forEach((box, index) => {
    const revealDelay = Math.min(index * 90, 540);
    box.dataset.revealDelay = String(revealDelay);
    box.style.transitionDelay = `${revealDelay}ms`;
    statRevealObserver.observe(box);
  });
}

if (revealBoxes.length) {
  const revealObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-revealed");
          return;
        }

        if (entry.boundingClientRect.top > window.innerHeight) {
          entry.target.classList.remove("is-revealed");
        }
      });
    },
    {
      threshold: 0.18,
      rootMargin: "0px 0px -8% 0px",
    },
  );

  revealBoxes.forEach((box, index) => {
    box.style.transitionDelay = `${Math.min(index * 45, 220)}ms`;
    revealObserver.observe(box);
  });
}

function hideChartTooltip() {
  if (chartTooltip) {
    chartTooltip.classList.add("hidden");
  }
}

function showChartTooltip(event, row, metricKey) {
  if (!chartTooltip) return;

  const metric = metrics[metricKey];
  chartTooltip.innerHTML = `<strong>${metric.format(row[metricKey])}</strong>${row.ageRange} - ${metric.tooltipLabel}`;
  chartTooltip.classList.remove("hidden");
  chartTooltip.style.left = `${event.clientX + 14}px`;
  chartTooltip.style.top = `${event.clientY + 14}px`;
}

function renderSpreadsheetChart(metricKey = "avgLoss") {
  if (!spreadsheetChart) return;

  const metric = metrics[metricKey];
  const values = spreadsheetRows
    .map((row) => row[metricKey])
    .filter((value) => typeof value === "number");
  const maxValue = Math.max(...values);

  spreadsheetChart.innerHTML = "";
  if (activeMetricLabel) {
    activeMetricLabel.textContent = metric.label;
  }
  if (yAxisTitle) {
    yAxisTitle.textContent = metric.axisLabel;
  }
  if (yAxis) {
    yAxis.innerHTML = "";
    getAxisTicks(maxValue).forEach((tickValue) => {
      const tick = document.createElement("span");
      tick.className = "y-axis-tick";
      tick.textContent = metric.tickFormat(tickValue);
      yAxis.appendChild(tick);
    });
  }

  spreadsheetRows.forEach((row) => {
    const value = row[metricKey];
    const hasValue = typeof value === "number";
    const height = hasValue ? Math.max((value / maxValue) * 100, 4) : 0;
    const chartColumn = document.createElement("div");
    chartColumn.className = `spreadsheet-column${hasValue ? "" : " no-value"}`;

    const track = document.createElement("div");
    track.className = "spreadsheet-track";

    const fill = document.createElement("span");
    fill.className = "spreadsheet-fill";
    fill.style.height = `${height}%`;

    const valueLabel = document.createElement("strong");
    valueLabel.className = "spreadsheet-value";
    valueLabel.textContent = metric.format(value);

    const hitbox = document.createElement("button");
    hitbox.className = "spreadsheet-hitbox";
    hitbox.type = "button";
    hitbox.setAttribute("aria-label", `${row.ageRange}: ${metric.tooltipLabel} ${metric.format(value)}`);
    hitbox.addEventListener("pointermove", (event) => showChartTooltip(event, row, metricKey));
    hitbox.addEventListener("pointerleave", hideChartTooltip);
    hitbox.addEventListener("focus", (event) => {
      const rect = event.currentTarget.getBoundingClientRect();
      showChartTooltip(
        { clientX: rect.left + rect.width / 2, clientY: rect.top + 24 },
        row,
        metricKey,
      );
    });
    hitbox.addEventListener("blur", hideChartTooltip);

    track.append(fill, valueLabel, hitbox);

    const label = document.createElement("span");
    label.className = "spreadsheet-label";
    label.textContent = row.ageRange;

    chartColumn.append(track, label);
    spreadsheetChart.appendChild(chartColumn);
  });
}

if (spreadsheetChart && metricButtons.length) {
  renderSpreadsheetChart();

  metricButtons.forEach((button) => {
    button.addEventListener("click", () => {
      metricButtons.forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      hideChartTooltip();
      renderSpreadsheetChart(button.dataset.metric);
    });
  });
}
