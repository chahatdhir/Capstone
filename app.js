

document.addEventListener("DOMContentLoaded", () => {
  console.log("Page fully loaded — safe to run JS");
});


async function logMeal() {
  const payload = {
    meal_type: document.getElementById("mealType").value,
    food_name: document.getElementById("foodName").value,
    serving_size: document.getElementById("servingSize").value,
    preparation: document.getElementById("preparation").value || null,
  };

  const res = await fetch("/log_meal", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const data = await res.json();
  document.getElementById("mealLogResult").textContent = JSON.stringify(
    data,
    null,
    2
  );
}

async function getRecentMeals() {
  const res = await fetch("/recent_meals");
  const data = await res.json();
  document.getElementById("recentMeals").textContent = JSON.stringify(
    data,
    null,
    2
  );
}



async function uploadCSV() {
  const fileInput = document.getElementById("csvFile");
  const file = fileInput.files[0];

  if (!file) {
    alert("Please select a file first.");
    return;
  }

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/upload_glucose_csv", {
      method: "POST",
      body: formData,
    });

    const data = await res.json();
    document.getElementById("uploadResult").textContent = JSON.stringify(
      data,
      null,
      2
    );
  } catch (error) {
    console.error("Upload failed:", error);
    document.getElementById("uploadResult").textContent =
      "Upload Error: Check console.";
  }
}



async function detectSpikes() {
  const res = await fetch("/detect_spikes");
  const data = await res.json();
  document.getElementById("spikes").textContent = JSON.stringify(data, null, 2);
}

function loadGraph() {
  document.getElementById("glucoseGraph").src =
    "/glucose_spike_graph?ts=" + new Date().getTime();
}



let nutritionChart, giChart;

async function analyzeMeal() {
  const mealName = document.getElementById("foodName").value;
  if (!mealName) return;

  const res = await fetch(`/meal_nutrition/${mealName}`);
  const data = await res.json();

  if (nutritionChart) nutritionChart.destroy();

  nutritionChart = new Chart(document.getElementById("nutritionChart"), {
    type: "pie",
    data: {
      labels: ["Carbs", "Protein", "Fat", "Fiber"],
      datasets: [
        {
          data: [
            data.nutrition.carbs,
            data.nutrition.protein,
            data.nutrition.fat,
            data.nutrition.fiber,
          ],
        },
      ],
    },
  });

  if (giChart) giChart.destroy();

  giChart = new Chart(document.getElementById("giChart"), {
    type: "bar",
    data: {
      labels: ["GI"],
      datasets: [
        {
          label: data.gi_category,
          data: [data.gi],
        },
      ],
    },
    options: {
      scales: {
        y: {
          beginAtZero: true,
          max: 100,
        },
      },
    },
  });
}



function toggleGoalFields() {
  const goal = document.getElementById("uGoal").value;

  document.getElementById("weight-fields").style.display =
    goal === "Weight Management" ? "block" : "none";

  document.getElementById("nutrition-fields").style.display =
    goal === "Nutrition Management" ? "block" : "none";

  document.getElementById("diabetes-fields").style.display =
    goal === "Diabetes Management" ? "block" : "none";
}

function checkSeverity() {
  const severity = document.getElementById("uSeverity").value;
  const warning = document.getElementById("severe-warning");
  warning.style.display = severity.includes("Severe") ? "block" : "none";
}



function initializeInterface() {
  console.log("Initialize clicked");  

  const name = document.getElementById("uName").value || "Operator";
  const height = document.getElementById("uHeight").value;
  const weight = document.getElementById("uWeight").value;
  const goal = document.getElementById("uGoal").value;
  const targetWeight =
    document.getElementById("uTargetWeight").value || "--";
  const focus =
    document.getElementById("uFocus")?.value || "Not selected";
  const diet = document.getElementById("uDiet").value;

  if (!weight || !height) {
    alert("Please enter Height and Weight.");
    return;
  }

  setTimeout(() => {

    document.getElementById("display-name").textContent =
      name.toUpperCase();

    document.getElementById("display-goal-main").textContent =
      "GOAL: " + goal.toUpperCase();

    document.getElementById("display-physique").textContent =
      `${weight}kg / ${targetWeight}kg`;

    document.getElementById("display-focus").textContent =
      `${focus} / ${diet}`;

    document.getElementById("display-medical").textContent =
      diet.toUpperCase();

  }, 150);   

  document.getElementById("setup-overlay").style.display = "none";
  document.getElementById("operator-badge").style.display = "flex";

  const container = document.querySelector(".container");
  container.style.display = "block";
  container.style.pointerEvents = "auto";
  container.style.opacity = "1";
}
